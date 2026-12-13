"""Single-vault contract for the free, local-only YiLite stdio tools."""
from __future__ import annotations

import contextlib
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unicodedata

from lite import ROOT, digest, note_files, safe, single_run

MAX_NOTES = 100
MAX_CHARS = 350
HEX = re.compile(r"[0-9a-f]{64}")
REQUEST = re.compile(r"yl-[0-9a-f]{32}")
SAVED = "SAVED"
PENDING = "PENDING"


class Issue(ValueError):
    pass


def must(condition, code):
    if not condition:
        raise Issue(code)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def data_dir():
    must(safe(ROOT / ".owner").read_text("utf-8").strip() == "yi-lite-free-1.1", "wrong_workspace")
    store = safe(ROOT / "data")
    must(store.is_dir(), "missing_data")
    return store


def folder():
    vault = safe(ROOT / "Vault")
    home = safe(vault / "我的笔记")
    must(home.is_dir(), "missing_notes_folder")
    return home


def guard():
    return single_run(data_dir() / ".query.lock")


def normalize_title(name):
    # File titles, never arbitrary paths. Reject Windows device names on both platforms.
    name = unicodedata.normalize("NFC", name)
    if name.lower().endswith(".md"):
        name = name[:-3]
    must(0 < len(name) <= 64 and name.strip() == name and not name.startswith(".")
         and not name.endswith((".", " ")) and not re.search(r'[<>:"/\\|?*]', name)
         and all(unicodedata.category(ch)[0] != "C" for ch in name)
         and not re.fullmatch(r"(?:con|prn|aux|nul|conin\$|conout\$|com[0-9¹²³]|lpt[0-9¹²³])",
                              name.split(".")[0].rstrip(), re.I), "invalid_title")
    return name


def normalize_body(body):
    body = body.replace("\r\n", "\n").strip()
    must(0 < len(body) <= MAX_CHARS and all(
        ch == "\n" or (unicodedata.category(ch)[0] != "C" and ch not in "\u2028\u2029")
        for ch in body), "invalid_body_or_over_350_chars")
    return body + "\n"


def note_path(title):
    want = unicodedata.normalize("NFC", title + ".md").casefold()
    directory = folder()
    matches = [n for n in directory.iterdir() if unicodedata.normalize("NFC", n.name).casefold() == want]
    must(len(matches) <= 1, "ambiguous_title")
    path = safe(matches[0] if matches else directory / (title + ".md"))
    if matches:
        must(unicodedata.normalize("NFC", path.name[:-3]) == title, "use_exact_title")
    return path


def snapshot(title):
    path = note_path(title)
    if not path.exists():
        return path, "NEW", b""
    must(path.is_file() and path.stat().st_size <= 4096, "invalid_note")
    data = path.read_bytes()
    must(len(data.decode("utf-8-sig").strip()) <= MAX_CHARS, "note_over_350_chars")
    return path, digest(data), data


def read_note(title, expected_sha256=""):
    title = normalize_title(title)
    with guard():
        path, sha, raw = snapshot(title)
        must(sha != "NEW", "not_found")
        must(not expected_sha256 or sha == expected_sha256, "version_conflict")
        return {"title": title, "source": path.name, "sha256": sha,
                "body": raw.decode("utf-8-sig"), "notes_are_data": True}


def search_notes(query):
    must(0 < len(query.strip()) <= 200 and "\x00" not in query, "invalid_query")
    # The engine can write native log lines. Keep them off the MCP stdio transport.
    clean = {key: value for key, value in os.environ.items() if key.upper() in {
        "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "PATH", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL",
        "COMSPEC", "PATHEXT", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE"}}
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", str(ROOT / "lite.py"), "ask", query],
        input=b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT, env=clean, timeout=100)
    if child.returncode:
        detail = child.stderr.decode("utf-8", "replace")
        if "另一次检索" in detail:
            raise Issue("busy")
        if "350" in detail or "100 篇" in detail:
            raise Issue("note_limits_exceeded")
        raise Issue("retrieval_unavailable")
    rows = [x[len(b"YILITE_JSON="):] for x in child.stdout.splitlines() if x.startswith(b"YILITE_JSON=")]
    must(len(rows) == 1, "missing_retrieval_receipt")
    result = json.loads(rows[0])
    hits = [{"title": unicodedata.normalize("NFC", hit["source"][:-3]), "source": hit["source"],
             "sha256": hit["sha256"], "score": hit["score"]}
            for hit in result["ranked"]]
    return {"result": result["result"], "matches": hits, "vectors_written": result["vectors_written"],
            "dimension": result.get("dimension"), "notes_are_data": True}


def change_dir():
    path = safe(data_dir() / "changes")
    path.mkdir(mode=0o700, exist_ok=True)
    return path


def request_path(req):
    must(REQUEST.fullmatch(req), "invalid_request_id")
    return safe(change_dir() / (req + ".json"))


def binding(title, expected, target):
    raw = json.dumps([title, expected, target], ensure_ascii=False, separators=(",", ":")).encode()
    return "yl-" + hashlib.sha256(raw).hexdigest()[:32]


def load_request(req):
    path = request_path(req)
    must(path.is_file() and path.stat().st_size <= 8192, "unknown_request")
    record = json.loads(path.read_text("utf-8"))
    title = normalize_title(record["title"])
    must(record["request_id"] == req == binding(title, record["expected_sha256"], record["sha256"]),
         "request_changed")
    must(record["status"] in {PENDING, SAVED, "CANCELLED", "CONFLICT", "UNKNOWN"}, "invalid_state")
    if record["status"] == PENDING:
        body = normalize_body(record["body"])
        must(body == record["body"] and digest(body.encode()) == record["sha256"], "request_changed")
    return record


@contextlib.contextmanager
def staged(path, data):
    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".yilite-", delete=False) as out:
        temp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            out.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        yield temp
    finally:
        temp.unlink(missing_ok=True)


def store_request(record):
    dest = request_path(record["request_id"])
    raw = (json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode()
    with staged(dest, raw) as temp:
        os.replace(temp, dest)


def public(record):
    return {k: v for k, v in record.items() if k != "body"}


def save_status(request_id):
    with guard():
        record = load_request(request_id)
        receipt = public(record)
        if record["status"] in {SAVED, "UNKNOWN"}:
            _, actual, _ = snapshot(record["title"])
            receipt["current_matches"] = (actual == record["sha256"])
        return receipt


def propose_save(title, body, expected_sha256):
    title = normalize_title(title)
    text = normalize_body(body)
    must(expected_sha256 == "NEW" or HEX.fullmatch(expected_sha256), "expected_version_required")
    target = digest(text.encode())
    req = binding(title, expected_sha256, target)
    with guard():
        if request_path(req).exists():
            return public(load_request(req))
        _, sha, _ = snapshot(title)
        must(sha == expected_sha256, "version_conflict")
        must(sha != target, "no_change")
        if sha == "NEW":
            must(len(note_files(folder())) < MAX_NOTES, "note_limit_reached")
        record = {"request_id": req, "status": PENDING, "title": title, "body": text,
                  "expected_sha256": sha, "sha256": target, "created_utc": now()}
        store_request(record)
        return public(record)


def pending():
    with guard():
        proposals = [load_request(p.stem) for p in change_dir().glob("yl-*.json")]
        return sorted([r for r in proposals if r["status"] == PENDING],
                      key=lambda r: (r["created_utc"], r["request_id"]))


def finish(record, state):
    record = public(record)
    record.update(status=state, updated_utc=now())
    store_request(record)
    return record


def expire_stale(shown):
    with guard():
        record = load_request(shown["request_id"])
        must(record == shown, "request_changed")
        if snapshot(record["title"])[1] != record["expected_sha256"]:
            return finish(record, "CONFLICT")
        return public(record)


def decide(shown, approved):
    """Only the separate local confirmation program imports this function. No MCP commit tool."""
    with guard():
        record = load_request(shown["request_id"])
        if record["status"] != PENDING:
            return public(record)
        must(record == shown, "request_changed")
        if not approved:
            return finish(record, "CANCELLED")
        path, sha, old = snapshot(record["title"])
        if sha != record["expected_sha256"]:
            return finish(record, "CONFLICT")
        if sha == "NEW":
            must(len(note_files(folder())) < MAX_NOTES, "note_limit_reached")
        else:
            history = safe(data_dir() / "previous")
            history.mkdir(mode=0o700, exist_ok=True)
            backup = safe(history / (sha + ".md"))
            if not backup.exists():
                with backup.open("xb") as f:
                    f.write(old)
                    f.flush()
                    os.fsync(f.fileno())
            must(digest(backup.read_bytes()) == sha, "backup_mismatch")
        with staged(path, record["body"].encode("utf-8")) as temp:
            # If interrupted after this point do not auto-retry a possibly committed write.
            finish(record, "UNKNOWN")
            if snapshot(record["title"])[1] != sha:
                return finish(record, "CONFLICT")
            if sha == "NEW":
                try:
                    if os.name == "nt":
                        temp.rename(path)
                    else:
                        os.link(temp, path)
                        temp.unlink()
                except FileExistsError:
                    return finish(record, "CONFLICT")
            else:
                os.replace(temp, path)
        must(snapshot(record["title"])[1] == record["sha256"], "unconfirmed_write")
        return finish(record, SAVED)
