"""One-shot stdio smoke test for a pristine, isolated YiLite installation."""

import asyncio
from contextlib import asynccontextmanager
from datetime import timedelta
import hashlib
import json
import logging
import os
from pathlib import Path
import stat
import sys
import tomllib


OWNER = "yi-lite-free-1.2"
ROOT_NAME = "YiLite12"
EPISODE = "第八期制作交接单"
SEEDS = {
    "外拍午餐.md": "f5d9361be1d66f4c1a2fd070641fb0372f6334e0969aaf00834e3432a473fb9d",
    "摄影棚器材.md": "8e20ef28e354dace86704ed60a4a195410523d9a07fcff38ef54dbcac7113914",
    EPISODE + ".md": "2e88550b3021eafc4cde9a90ce5f2ba11c7d9f0906d5c735e5385f6083c7a424",
}
TOOLS = {"search_notes": True, "read_note": True, "propose_save": False, "save_status": True}
SYNTHETIC_TITLE = "虚构的综合记录"
SHORT_BODY = "这篇虚构记录已经缩短。只记下周三整理织物样册和纸质收据。\n"
TAIL_HEADING = "深海热液区的盲虾摄影标定"
TAIL_MARKER = "盐度校验码 6142"
TAIL_QUERY = f"{TAIL_HEADING}使用什么校验码？"
LAST_TITLE = "黑曜石天文台彗星记录"
LAST_BODY = "虚构笔记。黑曜石天文台在北台开放彗星观测，预约暗号为「银弧」。\n"
BAD_UTF8 = "无效编码夹具.md"
OVERSIZE = "稀疏超限夹具.md"
OVERSIZE_BYTES = 16 * 1024 * 1024 + 1


class SmokeFailure(Exception):
    """Only static stage names are safe to print in a public CI log."""


def check(condition, stage):
    if not condition:
        raise SmokeFailure(stage)


def plain(path, *, directory=False):
    info = path.lstat()
    expected_type = stat.S_ISDIR if directory else stat.S_ISREG
    check(
        expected_type(info.st_mode)
        and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        and (directory or info.st_nlink == 1),
        "plain_paths",
    )
    return path


def below(base, path):
    current = base
    for part in path.relative_to(base).parts:
        current = plain(current / part, directory=True)
    return current


def seed_snapshot(notes, expected):
    check({entry.name for entry in notes.iterdir()} == expected.keys(), "note_set")
    originals = {}
    for name, digest in expected.items():
        raw = plain(notes / name).read_bytes()
        check(sha256(raw) == digest, "note_bytes")
        originals[name] = raw
    return originals


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def check_data_tree(data):
    for entry in data.iterdir():
        if stat.S_ISDIR(entry.lstat().st_mode):
            check_data_tree(plain(entry, directory=True))
        else:
            plain(entry)


def isolated_root():
    check(sys.version_info[:2] == (3, 12) and len(sys.argv) == 2, "installed_python")
    root = Path(sys.argv[1])
    if sys.platform == "win32":
        check(os.environ.get("GITHUB_ACTIONS") == "true", "windows_ci_only")
        sandbox = Path(os.environ["RUNNER_TEMP"])
        home = Path(os.environ["LOCALAPPDATA"])
        check(" " in str(root) and any("\u4e00" <= char <= "\u9fff" for char in str(root)),
              "windows_unicode_space_path")
    else:
        check(sys.platform == "darwin", "supported_test_platform")
        sandbox = Path("/private/tmp")
        home = Path(os.environ["HOME"])
    check(all(path.is_absolute() and ".." not in path.parts for path in (sandbox, home, root))
          and home.is_relative_to(sandbox) and (sys.platform == "win32" or home != sandbox)
          and root == home / ROOT_NAME, "isolated_test_root")
    return below(Path(root.anchor), root)


def preflight():
    root = isolated_root()
    check(plain(root / ".owner").read_text("utf-8").strip() == OWNER, "root_owner")
    env = plain(root / "env", directory=True)
    if sys.platform == "win32":
        python = plain(plain(env / "Scripts", directory=True) / "python.exe")
    else:
        python = plain(env / "bin", directory=True) / "python"
        target = python.resolve(strict=True)
        check(target.is_relative_to(root / "py"), "isolated_mac_python_target")
        below(root, target.parent)
        plain(target)
    check(Path(sys.executable) == python and Path(sys.prefix) == env, "installed_python")
    data = plain(root / "data", directory=True)
    check_data_tree(data)
    changes = data / "changes"
    if changes.exists():
        check(not any(changes.iterdir()), "fresh_receipts")
    notes = plain(plain(root / "Vault", directory=True) / "我的笔记", directory=True)
    originals = seed_snapshot(notes, SEEDS)
    for filename in ("shared.py", "lite.py", "config.json"):
        plain(root / filename)
    plain(root / "downloads", directory=True)
    workspace = plain(root / "Workspace", directory=True)
    codex = plain(plain(workspace / ".codex", directory=True) / "config.toml")
    antigravity = plain(plain(workspace / ".agents", directory=True) / "mcp_config.json")
    codex_servers = tomllib.loads(codex.read_text("utf-8"))["mcp_servers"]
    antigravity_servers = json.loads(antigravity.read_text("utf-8"))["mcpServers"]
    expected = {
        "yilite": {
            "command": str(python),
            "args": ["-I", "-B", "-X", "utf8", str(plain(root / "server.py"))],
        }
    }
    check(codex_servers == antigravity_servers == expected, "workspace_configs")
    return root, notes, originals, (codex_servers["yilite"], antigravity_servers["yilite"])


@asynccontextmanager
async def connect(entry):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(**entry, encoding="utf-8", encoding_error_handler="strict")
    with open(os.devnull, "w", encoding="utf-8") as quiet:
        async with stdio_client(params, errlog=quiet) as pipes:
            async with ClientSession(*pipes, read_timeout_seconds=timedelta(seconds=115)) as client:
                await client.initialize()
                listing = await client.list_tools()
                actual = {
                    tool.name: tool.annotations.readOnlyHint if tool.annotations else None
                    for tool in listing.tools
                }
                check(len(listing.tools) == len(TOOLS) and actual == TOOLS and not listing.nextCursor,
                      "tool_surface")
                yield client


async def call(client, name, session=None, **arguments):
    result = await client.call_tool(name, arguments)
    check(not result.isError, name + "_transport")
    payload = result.structuredContent
    if payload is None:
        check(len(result.content) == 1 and result.content[0].type == "text", name + "_result")
        payload = json.loads(result.content[0].text)
    check(isinstance(payload, dict) and isinstance(payload.get("session"), str)
          and bool(payload["session"]), name + "_session")
    if session is not None:
        check(payload["session"] == session, name + "_session")
    return payload


async def read_page(client, session, title, version, offset):
    page = await call(client, "read_note", session, title=title, expected_sha256=version, offset=offset)
    check(page.get("ok") is True and page.get("title") == title
          and page.get("source") == title + ".md" and page.get("sha256") == version
          and page.get("offset") == offset and "next_offset" in page
          and isinstance(page.get("body"), str) and page.get("notes_are_data") is True,
          "versioned_readback")
    return page


async def read_short(client, session, title, version, raw):
    page = await read_page(client, session, title, version, 0)
    check(page["next_offset"] is None and page["body"] == raw.decode("utf-8-sig"), "short_note_readback")


async def search(client, query, stage, session=None):
    total_writes = 0
    for turn in range(6):
        result = await call(client, "search_notes", session, query=query)
        session = result["session"]
        if result.get("ok") is not True:
            error = result.get("error")
            label = error if error in {"busy", "operation_failed", "retrieval_unavailable",
                                       "note_limits_exceeded", "missing_retrieval_receipt"} else "tool_error"
            raise SmokeFailure(f"{stage}_{label}")
        pending = result.get("pending_chunks")
        written = result.get("vectors_written")
        check(type(pending) is int and pending >= 0 and type(written) is int and written >= 0,
              stage + "_index_counters")
        total_writes += written
        if pending == 0:
            break
    else:
        raise SmokeFailure(f"{stage}_pending_after_{turn + 1}_calls_{pending}")
    skipped = result.get("skipped_count")
    matches = result.get("matches")
    check(result.get("result") == "HITS" and result.get("dimension") == 512
          and result.get("notes_are_data") is True
          and type(skipped) is int and skipped >= 0
          and isinstance(matches, list) and 0 < len(matches) <= 3, stage + "_result")
    titles = [match.get("title") for match in matches]
    check(all(isinstance(title, str) for title in titles) and len(set(titles)) == len(titles),
          stage + "_distinct_notes")
    return result, total_writes


async def search_episode(client, originals, *, session=None, skipped=0):
    result, writes = await search(client, "查第八期，继续剪片", "episode_search", session)
    check(result["skipped_count"] >= skipped and writes == 0, "episode_index_state")
    hit = result["matches"][0]
    name = EPISODE + ".md"
    check(hit.get("title") == EPISODE and hit.get("source") == name
          and hit.get("sha256") == SEEDS[name], "episode_rank_and_version")
    session = result["session"]
    await read_short(client, session, EPISODE, SEEDS[name], originals[name])
    return session


def installed_modules(root):
    sys.path.insert(0, str(root))
    try:
        import lite
        import shared
    finally:
        sys.path.pop(0)
    check(Path(lite.__file__) == root / "lite.py" and Path(shared.__file__) == root / "shared.py",
          "installed_fixture_code")
    return lite, shared


def populate_search_fixture(notes):
    tallies = dict(SEEDS)
    lines = (
        "舞台红幕布背面加了棉质衬里，场务用木制夹子固定褶边。",
        "木工桌上有手刨和六角扳手，细松木板用于抽屉的分隔。",
        "平底锅先预热，随后用香菇和菠菜做两份炒饭。",
        "布艺样本按棉布、亚麻和毛呢分盒，浅色材料单独收纳。",
    )
    # There are already three pinned seed originals.
    # Reuse some synthetic wording, but index and version each file independently.
    for number in range(997):
        name = f"虚构短文 {number:03}.md"
        raw = f"# 工作记录 {number % 100:03}\n\n{lines[number % len(lines)]}\n".encode("utf-8")
        with (notes / name).open("xb") as stream:
            stream.write(raw)
        tallies[name] = sha256(raw)
    last_name = LAST_TITLE + ".md"
    last_raw = LAST_BODY.encode("utf-8")
    with (notes / last_name).open("xb") as stream:
        stream.write(last_raw)
    tallies[last_name] = sha256(last_raw)
    check(len(tallies) == 1001 and max(tallies) == last_name, "fixture_1001_valid_notes")
    with (notes / BAD_UTF8).open("xb") as stream:
        stream.write(b"\xff\xfe\xff\xfa\n")
    with (notes / OVERSIZE).open("xb") as stream:
        stream.truncate(OVERSIZE_BYTES)
    return tallies


def check_fixture(notes, expected):
    check({entry.name for entry in notes.iterdir()} == expected.keys() | {BAD_UTF8, OVERSIZE},
          "synthetic_vault_scope")
    for name, digest in expected.items():
        path = plain(notes / name)
        check(path.stat().st_size <= 128 * 1024 and sha256(path.read_bytes()) == digest,
              "synthetic_vault_version")
    bad = plain(notes / BAD_UTF8)
    check(bad.stat().st_size == 5 and bad.read_bytes() == b"\xff\xfe\xff\xfa\n"
          and plain(notes / OVERSIZE).stat().st_size == OVERSIZE_BYTES, "skipped_fixtures_intact")


def long_body():
    sections = [
        f"## 布料仓库第 {number:03} 项\n\n"
        "麻布按经纬密度分格，桌布记录锁边颜色和纽扣型号。"
        "包装纸贴在木架外侧，上层放羊毛样片，地面托盘留给黄麻卷。"
        "登记员逐盒填写编号，字迹模糊时换一张纸质签条。\n\n"
        for number in range(280)
    ]
    filler = "".join(sections)
    tail = (
        f"## {TAIL_HEADING}\n\n"
        f"{TAIL_HEADING}采用{TAIL_MARKER}，确认镜头的海水密封读数。"
        "甲板记录员将盲虾标尺放在热液裂口外沿，以免盖住标定尺。\n"
        f"摄影任务再次核对{TAIL_HEADING}，登记字段为{TAIL_MARKER}。\n"
    )
    check(len(filler) > 20000 and TAIL_HEADING not in filler and TAIL_MARKER not in filler,
          "long_fixture_tail")
    return filler + tail


async def verify_full_pagination(client, session, version, body):
    offset = 0
    pages = []
    while True:
        page = await read_page(client, session, SYNTHETIC_TITLE, version, offset)
        piece = page["body"]
        check(bool(piece) and offset + len(piece) <= len(body), "pagination_page_bounds")
        pages.append(piece)
        following = page["next_offset"]
        if following is None:
            break
        check(type(following) is int and following == offset + len(piece) < len(body), "pagination_progress")
        offset = following
    check(len(pages) > 1 and "".join(pages) == body, "whole_note_pagination")


async def require_receipt(client, session, receipt, *, current_matches):
    actual = await call(client, "save_status", session, request_id=receipt["request_id"])
    expected = {"ok": True, "session": session, **receipt}
    if current_matches is not None:
        expected["current_matches"] = current_matches
    check(actual == expected, "save_receipt")


async def propose_and_confirm(client, session, shared, notes, expected_notes, expected_version, body):
    version = sha256(body.encode("utf-8"))
    proposal = await call(client, "propose_save", session, title=SYNTHETIC_TITLE,
                          body=body, expected_sha256=expected_version)
    receipt = {k: v for k, v in proposal.items() if k not in {"ok", "session"}}
    check(
        proposal.get("ok") is True and isinstance(receipt.get("created_utc"), str)
        and receipt
        == {
            "request_id": shared.binding(SYNTHETIC_TITLE, expected_version, version),
            "title": SYNTHETIC_TITLE,
            "expected_sha256": expected_version,
            "sha256": version,
            "status": "PENDING",
            "created_utc": receipt.get("created_utc"),
        },
        "synthetic_pending_binding",
    )
    await require_receipt(client, session, receipt, current_matches=None)
    probe = await call(client, "read_note", session, title=SYNTHETIC_TITLE, expected_sha256=version)
    expected_error = "not_found" if expected_version == "NEW" else "version_conflict"
    check(probe.get("ok") is False and probe.get("error") == expected_error, "pending_version_invisible")
    check_fixture(notes, expected_notes)
    pending = shared.pending()
    check(pending == [{**receipt, "body": body}], "single_synthetic_proposal")
    # Exact proposal and exact disposable note set checked above.
    saved = shared.decide(pending[0], approved=True)
    check(saved["status"] == "SAVED" and saved["request_id"] == receipt["request_id"]
          and saved["sha256"] == version, "synthetic_confirmation")
    expected_notes[SYNTHETIC_TITLE + ".md"] = version
    check_fixture(notes, expected_notes)
    await require_receipt(client, session, saved, current_matches=True)
    return version, saved


async def require_tail(client, session, result, version, body):
    check(result["skipped_count"] == 2 and result["skipped"] == {"invalid_utf8": 1, "too_large": 1},
          "bad_files_skipped")
    check(BAD_UTF8 not in str(result) and OVERSIZE not in str(result), "private_skip_report")
    hit = next((match for match in result["matches"] if match.get("title") == SYNTHETIC_TITLE), None)
    check(hit is not None and hit.get("source") == SYNTHETIC_TITLE + ".md"
          and hit.get("sha256") == version, "long_note_top_three")
    offset = hit.get("offset")
    check(type(offset) is int and len(body) * 3 // 4 < offset < len(body), "late_chunk_offset")
    page = await read_page(client, session, SYNTHETIC_TITLE, version, offset)
    check(TAIL_MARKER in page["body"] and page["body"] == body[offset:offset + len(page["body"])],
          "late_chunk_marker")


async def search_last_seed(client, session, expected_notes):
    result, writes = await search(client, f"{LAST_TITLE}的预约暗号", "note_1001_search", session)
    version = expected_notes[LAST_TITLE + ".md"]
    check(result["skipped_count"] >= 2 and writes == 0
          and any(hit.get("title") == LAST_TITLE and hit.get("sha256") == version
                  for hit in result["matches"]), "note_1001_visible")
    await read_short(client, session, LAST_TITLE, version, LAST_BODY.encode("utf-8"))


async def verify(root, notes, originals, entries):
    lite, shared = installed_modules(root)
    async with connect(entries[0]) as client:
        first_session = await search_episode(client, originals)
        expected_notes = populate_search_fixture(notes)
        body = long_body()
        old_version, old_receipt = await propose_and_confirm(
            client, first_session, shared, notes, expected_notes, "NEW", body)
        recalled, writes = await search(client, TAIL_QUERY, "long_search", first_session)
        check(writes > 998, "long_index_writes")
        print(f"CHUNK_TEST valid_notes={len(expected_notes)} chars={len(body)} "
              f"new_vectors={writes} skipped={recalled['skipped_count']}", flush=True)
        await require_tail(client, first_session, recalled, old_version, body)
        position = next(m["offset"] for m in recalled["matches"] if m["title"] == SYNTHETIC_TITLE)
        print(f"TAIL_POSITION={position}", flush=True)
        await verify_full_pagination(client, first_session, old_version, body)
        await search_last_seed(client, first_session, expected_notes)
        wrong = await call(client, "read_note", first_session, title=SYNTHETIC_TITLE, expected_sha256="0" * 64)
        check(wrong.get("ok") is False and wrong.get("error") == "version_conflict", "wrong_version_rejected")

    async with connect(entries[1]) as client:
        reopened, writes = await search(client, TAIL_QUERY, "reopen_search")
        session = reopened["session"]
        check(session != first_session and writes == 0, "reopen_zero_writes")
        await require_tail(client, session, reopened, old_version, body)
        await require_receipt(client, session, old_receipt, current_matches=True)
        await search_episode(client, originals, session=session, skipped=2)

        # Simulate a stop after native writes but before final progress publication.
        # Only mutate the isolated test ledger; deleting the old body must remove its rows.
        with shared.guard():
            ledger = root / "data/personal.json"
            snapshot = json.loads(plain(ledger).read_text("utf-8"))
            known = {k: v for k, v in snapshot.items() if v != old_version}
            check(len(known) == 1001 and len(snapshot) > 1002, "chunk_ledger")
            fresh, ignored = lite.read_notes(notes)
            check(len(ignored) == 2 and lite.mark_changes(ledger, known, fresh), "interrupted_batch")
        new_version, new_receipt = await propose_and_confirm(
            client, session, shared, notes, expected_notes, old_version, SHORT_BODY)
        after_edit, _ = await search(client, TAIL_QUERY, "shortened_search", session)
        check(after_edit["skipped_count"] >= 2
              and all(hit.get("sha256") != old_version for hit in after_edit["matches"]),
              "old_version_removed")
        check(all(hit.get("sha256") == new_version for hit in after_edit["matches"]
                  if hit.get("title") == SYNTHETIC_TITLE), "shortened_hit_version")
        check(len(json.loads(plain(ledger).read_text("utf-8"))) == 1002, "shortened_ledger")
        print("REOPEN_ZERO_WRITES_AND_INTERRUPTED_REPLACEMENT=passed", flush=True)
        await read_short(client, session, SYNTHETIC_TITLE, new_version, SHORT_BODY.encode("utf-8"))
        await require_receipt(client, session, old_receipt, current_matches=False)
        await require_receipt(client, session, new_receipt, current_matches=True)
        await search_episode(client, originals, session=session, skipped=2)


async def main():
    root, notes, originals, entries = preflight()
    async with asyncio.timeout(900):
        await verify(root, notes, originals, entries)
    print("YILITE_LONG_SMOKE=passed")
    if sys.platform == "win32":
        print("WINDOWS_SMOKE=passed")


def failure_stage(exc):
    if isinstance(exc, SmokeFailure):
        return str(exc)
    if isinstance(exc, ExceptionGroup):
        return ",".join(failure_stage(item) for item in exc.exceptions)
    return type(exc).__name__


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    try:
        asyncio.run(main())
    except Exception as exc:
        # Tracebacks and exception messages may contain paths or raw child output.
        marker = "WINDOWS_SMOKE" if sys.platform == "win32" else "YILITE_LONG_SMOKE"
        sys.exit(f"{marker}=failed stage={failure_stage(exc)}")
