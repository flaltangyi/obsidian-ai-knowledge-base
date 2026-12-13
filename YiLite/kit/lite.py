"""YiLite local retrieval. One local collection shared by the two workspace clients."""
import collections
import contextlib
import functools
import hashlib
import importlib.metadata
import itertools
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import unicodedata

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from privacy import sensitive, view

MODEL = "bge-small-zh-v1.5-f16"
MODEL_SHA = "ab9b81d9cd329c712eee379cf0068eabe6a5e2a01d0def61535eba9384085e2c"
DEMO = {'外拍午餐.md': 'f5d9361be1d66f4c1a2fd070641fb0372f6334e0969aaf00834e3432a473fb9d', '摄影棚器材.md': '8e20ef28e354dace86704ed60a4a195410523d9a07fcff38ef54dbcac7113914', '第八期制作交接单.md': 'd70a0d7bd46c76622b375ca4179f2a658d79b2ad8c1cd717d229e7c8fe5f6b65'}
QUESTION = "查第八期，继续剪片"
INDEX = "notes"
DB_SCHEMA = {
    "CollectionName": "yilite",
    "Description": "YiLite local note fingerprints",
    "Fields": [
        {"FieldName": "id", "FieldType": "string", "IsPrimaryKey": True},
        {"FieldName": "body_sha", "FieldType": "string"},
        {"FieldName": "vector", "FieldType": "vector", "Dim": 512},
    ],
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def safe(path):
    require(not path.is_symlink() and not path.is_junction(), "拒绝读取链接或重解析目录。")
    if path.is_file():
        require(path.stat().st_nlink == 1, "拒绝读取多重硬链接。")
    return path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


@contextlib.contextmanager
def single_run(path):
    with safe(path).open("a+b") as lock:
        if not path.stat().st_size:
            lock.write(b"1")
            lock.flush()
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("另一次检索正在运行，请先等待它结束。") from None
        yield


# This is a per-file memory guard, not a quota on vault size or character count.
FILE_BYTES = 16 * 1024 * 1024
CHUNK_CHARS = 320
OVERLAP = 48
BUILD_SECONDS = 20
BATCH = 32


class NoteProblem(ValueError):
    """Only fixed, non-sensitive categories may be reported to the client."""


def note_files(folder):
    return sorted(
        p for p in folder.iterdir() if not p.name.startswith(".") and p.suffix.lower() == ".md"
    )


def note_bytes(path):
    """Bound the actual read as well as the stat; a file may grow during discovery."""
    try:
        safe(path)
        if not path.is_file():
            raise NoteProblem("not_regular")
        if path.stat().st_size > FILE_BYTES:
            raise NoteProblem("too_large")
        with path.open("rb") as stream:
            raw = stream.read(FILE_BYTES + 1)
    except OSError:
        raise NoteProblem("unreadable") from None
    except NoteProblem:
        raise
    except ValueError:
        raise NoteProblem("unsafe_path") from None
    if len(raw) > FILE_BYTES:
        raise NoteProblem("too_large")
    if b"\0" in raw:
        raise NoteProblem("binary")
    return raw


def decode_note(raw):
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise NoteProblem("invalid_utf8") from None


def segments(body):
    """Yield overlapping character ranges into the exact decoded file, including CRLF."""
    start = 0
    while start < len(body):
        end = min(start + CHUNK_CHARS, len(body))
        if end < len(body):
            lower = start + CHUNK_CHARS // 2
            for breaks in (("\n\n", "\r\n\r\n", "\n#"), ("\n", "。", "？", "！", ". ", "! ", "? "), (" ",)):
                at = max((body.rfind(sep, lower, end), sep) for sep in breaks)
                if at[0] >= lower:
                    end = at[0] + (1 if at[1] == "\n#" else len(at[1]))
                    break
        if body[start:end].strip():
            yield start, end
        if end == len(body):
            return
        start = end - OVERLAP


def read_notes(folder, demo=False):
    # Retain offsets and hashes, not a second complete copy of all note bodies.
    notes, skipped = {}, {}
    paths = note_files(folder)
    names = collections.Counter(unicodedata.normalize("NFC", p.name).casefold() for p in paths)
    for path in paths:
        try:
            if names[unicodedata.normalize("NFC", path.name).casefold()] > 1:
                raise NoteProblem("ambiguous_title")
            if not valid_title(path.name[:-3]):
                raise NoteProblem("invalid_title")
            if sensitive(path.name):
                raise NoteProblem("private_title")
            raw = note_bytes(path)
            sha = digest(raw)
            if demo:
                require(sha == DEMO.get(path.name), "示例已发生变化，请在正常工作区查询。")
            spans = list(segments(view(decode_note(raw))))
            if not spans:
                raise NoteProblem("empty")
            # A replacement at the same path must never resolve an old chunk into new text.
            prefix = digest((path.name + "\0" + sha).encode())
            notes[path] = (sha, [(digest(f"{prefix}:{i}".encode()), a, b)
                                 for i, (a, b) in enumerate(spans)])
        except NoteProblem as exc:
            if demo:
                raise
            skipped[path] = str(exc)
    if demo:
        require(len(notes) == len(DEMO), "示例数量不符，不执行首装测试。")
    return notes, skipped


def valid_title(name):
    return (bool(name) and name.strip() == name and not name.startswith(".")
            and not name.endswith((".", " ")) and not re.search(r'[<>:"/\\|?*]', name)
            and all(unicodedata.category(ch)[0] != "C" for ch in name)
            and not re.fullmatch(r"(?:con|prn|aux|nul|conin\$|conout\$|com[0-9¹²³]|lpt[0-9¹²³])",
                                 name.split(".")[0].rstrip(), re.I))


def warnings(skipped):
    # Unrelated filenames must not leak through a warning on an arbitrary query.
    return {"skipped_count": len(skipped), "skipped": dict(collections.Counter(skipped.values()))}


def versioned_text(path, sha):
    raw = note_bytes(path)
    if digest(raw) != sha:
        raise NoteProblem("changed")
    return view(decode_note(raw))


def checked_vector(encoder, text, query=False):
    values = encoder.embed(text, is_query=query).dense_vector
    require(values is not None and len(values) == 512 and all(math.isfinite(n) for n in values),
            "向量无效，已停止。")
    length = math.sqrt(sum(n*n for n in values))
    require(length > 0, "模型未得到有效向量。")
    return [float(n / length) for n in values]


def emit(data):
    # Native dependencies may also log to stdout. Only this one framed record is consumed by MCP.
    print("YILITE_JSON=" + json.dumps(data, ensure_ascii=True, allow_nan=False), flush=True)


def windows_store_paths(store):
    """Keep full Unicode paths in Python, and use short relative names at the two native file APIs."""
    if os.name != "nt" or str(store).isascii():
        return
    from openviking.storage.vectordb import engine

    base = store.resolve(strict=True)

    def local(path):
        # This worker already runs inside data. Never authorize a path outside that directory.
        require(Path.cwd() == base, "本地检索工作目录已变化。")
        child = Path(path).resolve().relative_to(base)
        require(child.parts and child.parts[0] == "personal" and str(child).isascii(),
                "本地索引路径超出当前库。")
        return child.as_posix()

    class LocalStore(engine.PersistStore):
        def __init__(self, path):
            super().__init__(local(path))

    class LocalIndex(engine.IndexEngine):
        def __init__(self, path_or_json, normalize_vector=False):
            value = path_or_json if path_or_json.lstrip().startswith(("{", "[")) else local(path_or_json)
            super().__init__(value, normalize_vector)

        def dump(self, path):
            return super().dump(local(path))

    # Only this one-shot retrieval process uses these adapters. Leave installed dependencies intact.
    engine.PersistStore = LocalStore
    engine.IndexEngine = LocalIndex


def write_state(path, state):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        json.dump(state, tmp, sort_keys=True)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


def mark_changes(state, before, notes):
    # Record IDs before native writes. An interrupted change has an empty digest:
    # re-embed it if still needed, or delete its vector even if its note has vanished.
    planned = {k: sha for sha, spans in notes.values() for k, _, _ in spans}
    if before == planned:
        return False
    write_state(state, {k: before[k] if k in before and before[k] == planned.get(k) else ""
                        for k in before.keys() | planned.keys()})
    return True


def update_index(collection, enc, notes, before, skipped):
    """Synchronize only new segments. Bound a single tool call, resume on the next search."""
    chunks = {key: (path, sha, a, b) for path, (sha, spans) in notes.items()
              for key, a, b in spans}
    current = {k: sha for k, sha in before.items() if k in chunks and sha == chunks[k][1]}
    to_delete = set(before) - set(chunks)
    written = 0
    rows = []
    deadline = time.monotonic() + BUILD_SECONDS

    @functools.lru_cache(maxsize=128)
    def vector(text):
        return checked_vector(enc, text)

    def flush():
        nonlocal written
        if not rows:
            return
        require(len(collection.upsert_data(rows).ids) == len(rows), "部分向量未写入，未通过。")
        current.update((r["id"], r["body_sha"]) for r in rows)
        written += len(rows)
        rows.clear()

    # Finish short documents first so one large import cannot monopolize the search.
    for path, (sha, spans) in sorted(notes.items(), key=lambda item: len(item[1][1])):
        if all(k in current for k, _, _ in spans):
            continue
        if (written or rows) and time.monotonic() >= deadline:
            break
        try:
            body = versioned_text(path, sha)
            for key, start, end in spans:
                if key in current:
                    continue
                if (written or rows) and time.monotonic() >= deadline:
                    break
                try:
                    values = vector(body[start:end])
                except (ValueError, RuntimeError):
                    raise NoteProblem("embedding_failed") from None
                rows.append({"id": key, "body_sha": sha, "vector": values})
                if len(rows) >= BATCH:
                    flush()
        except NoteProblem as exc:
            skipped[path] = str(exc)
            # Do not leave a partially failed file searchable as a complete one.
            rejected = {k for k, _, _ in spans}
            rows[:] = [r for r in rows if r["id"] not in rejected]
            for key in rejected:
                chunks.pop(key, None)
                if current.pop(key, None) is not None:
                    to_delete.add(key)
    flush()
    for group in itertools.batched(to_delete, 256):
        collection.delete_data(list(group))
    return chunks, current, written, len(to_delete)


def ranked_notes(collection, vector, chunks, current, skipped):
    # Expand the candidate set only when duplicate chunks would hide other notes.
    target = min(3, len({chunks[k][0] for k in current}))
    limit = min(len(current), 8)
    seen, hits = set(), []
    while limit:
        result = collection.search_by_vector(INDEX, dense_vector=vector, limit=limit,
                                             output_fields=["id", "body_sha"])
        for row in result.data:
            if row.id not in current:
                continue
            path, sha, start, end = chunks[row.id]
            if path in seen or row.fields.get("body_sha") != sha:
                continue
            seen.add(path)
            try:
                versioned_text(path, sha)
            except NoteProblem as exc:
                skipped[path] = str(exc)
                continue
            hits.append({"source": path.name, "sha256": sha, "score": round(float(row.score), 6),
                         "offset": start, "end_offset": end})
            if len(hits) == target:
                return hits
        if limit >= len(current) or len(result.data) < limit:
            break
        limit = min(len(current), limit * 2)
    return hits


def run(action, question):
    demo = action != "ask"
    verify = action == "verify"
    os.chdir(ROOT)
    cfg = json.loads(safe(ROOT / "config.json").read_text("utf-8"))
    require(safe(ROOT / ".owner").read_text().strip() == cfg["format"] == "yi-lite-free-1.3", "目录不属于体验版。")
    require(importlib.metadata.version("openviking") == cfg["openviking"] == "0.5.8", "OpenViking 版本不符。")
    require(cfg["embedding"] == {"provider": "local", "model": MODEL, "dimension": 512,
            "model_path": "downloads/" + MODEL + ".gguf", "sha256": MODEL_SHA}, "模型配置不匹配。")
    require(cfg["storage"] == {"backend": "local", "root": "data"} and cfg["vault"] == "Vault", "配置和体验版的范围不一致。")
    model = safe(safe(ROOT / "downloads") / (MODEL + ".gguf"))
    with model.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == MODEL_SHA, "模型文件校验不通过。")
    store = safe(ROOT / cfg["storage"]["root"])
    os.chdir(store)
    for name in ("OPENVIKING_CONFIG_FILE", "OPENVIKING_CLI_CONFIG_FILE", "OV_CONFIG_FILE",
                 "OPENVIKING_URL", "OPENVIKING_API_KEY", "OPENVIKING_API_BASE"):
        os.environ.pop(name, None)
    private = safe(store / "runtime")
    private.mkdir(exist_ok=True)
    for key in ("HOME", "USERPROFILE", "XDG_CACHE_HOME", "XDG_CONFIG_HOME"):
        os.environ[key] = str(private)
    os.environ.update(LITELLM_LOCAL_MODEL_COST_MAP="True", HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                      OPENVIKING_CONFIG_FILE=str(private / "no-server-config.json"))
    folder = safe(safe(ROOT / cfg["vault"]) / "我的笔记")
    notes, skipped = read_notes(folder, demo)
    bucket = "personal"
    dbdir = safe(store / bucket)
    state = safe(store / (bucket + ".json"))
    before = json.loads(state.read_text("utf-8")) if state.exists() else {}
    if verify:
        current = {k: sha for sha, spans in notes.values() for k, _, _ in spans}
        require(dbdir.is_dir() and before == current, "尚未完成示例索引，不能验证。")
    if not dbdir.exists():
        before = {}
    if not notes and not before:
        emit({"result":"NO_NOTES", "ranked":[], "vectors_written":0, "removed":0,
              "pending_chunks": 0, **warnings(skipped)})
        return
    # Keep this command local even when libraries have optional web integrations.
    def local_only(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise PermissionError("此检索进程不需要联网。")
    sys.addaudithook(local_only)
    if sys.platform == "darwin":
        # The bundled macOS wheel can initialize Metal even with zero GPU layers.
        # Use CPU only so a file-scoped AI terminal can perform the same local check.
        os.environ["GGML_METAL_DEVICES"] = "0"
    from openviking.models.embedder.local_embedders import LocalDenseEmbedder
    from openviking.storage.vectordb.collection.local_collection import get_or_create_local_collection
    windows_store_paths(store)
    with contextlib.ExitStack() as cleanup:
        enc = LocalDenseEmbedder(model_name=cfg["embedding"]["model"], model_path=str(model), dimension=512)
        cleanup.callback(enc.close)
        collection = get_or_create_local_collection(meta_data=DB_SCHEMA, path=str(dbdir))
        cleanup.callback(collection.close)
        vector = checked_vector(enc, question, query=True)
        dirty = mark_changes(state, before, notes)
        chunks, current, written, removed = update_index(collection, enc, notes, before, skipped)
        if INDEX not in collection.list_indexes() and current:
            require(not verify, "重开后缺少原索引。")
            collection.create_index(INDEX, {"IndexName": INDEX, "VectorIndex": {"IndexType": "flat", "Distance": "l2"},
                                            "ScalarIndex": ["body_sha"]})
        pending = len(chunks) - len(current)
        hits = ranked_notes(collection, vector, chunks, current, skipped)
        if demo:
            require(not skipped and not pending and {hit["source"] for hit in hits} == set(DEMO),
                    "示例未全部命中。")
        if verify:
            require(hits[0]["source"] == "第八期制作交接单.md", "首条结果没有命中第八期交接单。")
        if current and not hits and not skipped:
            raise ValueError("索引未返回有效的当前版本。")
    # Publish the progress marker only after the native collection has closed.
    if dirty:
        write_state(state, current)
    emit({"result": "REOPEN_PASS" if verify else ("HITS" if hits else "NO_NOTES"),
          "engine": "OpenViking 0.5.8", "scope": folder.name, "vectors_written": written,
          "removed": removed, "pending_chunks": pending, **warnings(skipped),
          "dimension": len(vector), "notes_are_data": True, "ranked": hits})


if __name__ == "__main__":
    os.umask(0o077)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        args = sys.argv[1:]
        require(len(args) == 1 and args[0] in ("demo", "verify", "ask"), "invalid_action")
        question = sys.stdin.buffer.read(801).decode("utf-8").strip() if args == ["ask"] else QUESTION
        require(0 < len(question) <= 200, "请输入 1 至 200 字的问题。")
        with single_run(safe(ROOT / "data") / ".query.lock"):
            run(args[0], question)
    except Exception as exc:
        if isinstance(exc, RuntimeError) and "另一次检索" in str(exc):
            sys.exit("busy")
        sys.exit("retrieval_unavailable")
