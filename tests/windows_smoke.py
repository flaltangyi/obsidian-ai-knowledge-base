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
import subprocess
import sys
import tomllib


OWNER = "yi-lite-free-1.3"
ROOT_NAME = "YiLite13"
EPISODE = "第八期制作交接单"
SEEDS = {
    "外拍午餐.md": "f5d9361be1d66f4c1a2fd070641fb0372f6334e0969aaf00834e3432a473fb9d",
    "摄影棚器材.md": "8e20ef28e354dace86704ed60a4a195410523d9a07fcff38ef54dbcac7113914",
    EPISODE + ".md": "d70a0d7bd46c76622b375ca4179f2a658d79b2ad8c1cd717d229e7c8fe5f6b65",
}
TOOLS = {"search_notes": True, "read_note": True, "propose_save": False, "save_status": True}
TOOL_ARGUMENTS = {
    "search_notes": {"query"},
    "read_note": {"title", "expected_sha256", "offset"},
    "propose_save": {"title", "body", "expected_sha256"},
    "save_status": {"request_id"},
}
EPISODE_QUERY = "查第八期，继续剪片"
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
    for filename in ("shared.py", "lite.py", "privacy.py", "config.json"):
        plain(root / filename)
    plain(root / "downloads", directory=True)
    workspace = plain(root / "Workspace", directory=True)
    generic = plain(workspace / ".mcp.json")
    plain(workspace / ("yilite.cmd" if sys.platform == "win32" else "yilite"))
    codex = plain(plain(workspace / ".codex", directory=True) / "config.toml")
    antigravity = plain(plain(workspace / ".agents", directory=True) / "mcp_config.json")
    generic_servers = json.loads(generic.read_text("utf-8"))["mcpServers"]
    codex_servers = tomllib.loads(codex.read_text("utf-8"))["mcp_servers"]
    antigravity_servers = json.loads(antigravity.read_text("utf-8"))["mcpServers"]
    plain(root / "server.py")
    program = ("import os,runpy,sys; os.dup2(os.open(os.devnull,os.O_WRONLY),2); "
               "runpy.run_path(os.path.join(os.path.dirname(sys.prefix),'server.py'),run_name='__main__')")
    expected = {"command": str(python), "args": ["-I", "-B", "-X", "utf8", "-c", program]}
    for configs in (generic_servers, codex_servers, antigravity_servers):
        check(set(configs) == {"yilite"}, "workspace_configs")
        launch = configs["yilite"].copy()
        check(launch.pop("type", "stdio") == "stdio" and launch == expected, "workspace_configs")
    generic_entry = {key: generic_servers["yilite"][key] for key in expected}
    return root, notes, originals, workspace, generic_entry


@asynccontextmanager
async def connect(entry, workspace):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    params = StdioServerParameters(**entry, cwd=str(workspace), encoding="utf-8", encoding_error_handler="strict")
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
                check({tool.name: set(tool.inputSchema["properties"]) for tool in listing.tools}
                      == TOOL_ARGUMENTS, "tool_arguments")
                yield client


def cli_once(workspace, tool, arguments, *, expect_ok=True, private_values=()):
    windows = sys.platform == "win32"
    if windows:
        shell = Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"
        argv = [str(shell), "/d", "/s", "/c", r".\yilite.cmd"]
    else:
        argv = ["./yilite"]
    allowed = {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATH", "PATHEXT", "LOCALAPPDATA",
               "HOME", "LANG", "LC_ALL", "TEMP", "TMP", "TMPDIR", "PROCESSOR_ARCHITECTURE"}
    environment = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    request = json.dumps({"tool": tool, "arguments": arguments}, ensure_ascii=False) + "\n"
    process = subprocess.run(argv, cwd=workspace, input=request.encode("utf-8"), capture_output=True,
                             env=environment, timeout=115)
    output = process.stdout.decode("utf-8")
    lines = output.split("\n")
    check(len(lines) == 2 and lines[0] and not lines[1], "cli_single_json_line")
    response = json.loads(lines[0])
    check(isinstance(response, dict) and response.get("ok") is expect_ok, "cli_result")
    check(process.returncode == 0, "cli_protocol_exit")
    if private_values:
        require_private(response, private_values)
        require_private(process.stderr.decode("utf-8", "replace"), private_values)
    return response


async def cli(workspace, tool, *, expect_ok=True, private_values=(), **arguments):
    return await asyncio.to_thread(cli_once, workspace, tool, arguments, expect_ok=expect_ok,
                                   private_values=private_values)


def require_private(payload, private_values):
    forbidden = [form.casefold() for value in private_values
                 for form in (value, json.dumps(value, ensure_ascii=False)[1:-1])]
    remaining = [payload]
    while remaining:
        value = remaining.pop()
        if isinstance(value, dict):
            remaining.extend(value)
            remaining.extend(value.values())
        elif isinstance(value, (list, tuple)):
            remaining.extend(value)
        elif isinstance(value, str):
            text = value.casefold()
            check(all(term not in text for term in forbidden), "sensitive_response_leak")


def without_session(payload):
    return {name: value for name, value in payload.items() if name != "session"}


async def call(client, name, session=None, *, private_values=(), **arguments):
    result = await client.call_tool(name, arguments)
    if private_values:
        require_private(result.model_dump(mode="json"), private_values)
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


async def search(client, query, stage, session=None, *, private_values=()):
    total_writes = 0
    for turn in range(6):
        result = await call(client, "search_notes", session, query=query, private_values=private_values)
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
    result, writes = await search(client, EPISODE_QUERY, "episode_search", session)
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


async def propose_and_confirm(client, session, shared, notes, expected_notes, expected_version, body, *, workspace=None):
    version = sha256(body.encode("utf-8"))
    arguments = {"title": SYNTHETIC_TITLE, "body": body, "expected_sha256": expected_version}
    if workspace is None:
        proposal = await call(client, "propose_save", session, **arguments)
    else:
        proposal = await cli(workspace, "propose_save", **arguments)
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


async def verify_cli_seed(workspace, client, session):
    recalled = await cli(workspace, "search_notes", query=EPISODE_QUERY)
    version = SEEDS[EPISODE + ".md"]
    check(recalled["result"] == "HITS" and recalled["pending_chunks"] == 0
          and recalled["matches"][0]["title"] == EPISODE
          and recalled["matches"][0]["sha256"] == version, "cli_seed_search")
    args = {"title": EPISODE, "expected_sha256": version, "offset": 0}
    standalone = await cli(workspace, "read_note", **args)
    reference = await call(client, "read_note", session, **args)
    check(without_session(standalone) == without_session(reference), "cli_seed_version")
    blocked = await cli(workspace, "decide", expect_ok=False)
    check(blocked.get("error") == "unknown_tool", "cli_tool_allowlist")


def privacy_fixture(notes, expected_notes):
    mail = "smoke-mail" + "@" + "example.invalid"
    posix_home = "/" + "/".join(("Users", "SyntheticSmokeAccount", "scratch"))
    windows_home = "\\".join(("C:", "Users", "SyntheticSmokeAccount", "scratch"))
    phone = "+1-" + "202-" + "555-" + "0146"
    credential = "fixture_" + "8Zd42K1x17" + "CJm03PR8e"
    values = (mail, posix_home, windows_home, phone, credential)
    title = "虚构的陨石显微镜记录"
    public_line = "陨石显微镜的十字标尺用橙色校准片对齐。"
    trailing_line = "校准片存放在虚构样本柜的第二格。"
    sensitive_lines = [
        f"联系邮箱：{mail}",
        f"临时目录 {posix_home}",
        f"临时目录 {windows_home}",
        f"联系电话：{phone}",
        f"API_KEY: {credential}",
        "联调位置 /" + "sandbox-demo/item/result",
        "AWS_" + "SECRET_ACCESS_KEY=" + credential,
        "access_token:",
        credential,
        "ValueError: " + credential,
    ]
    body = "\n".join((public_line, *sensitive_lines, trailing_line, ""))
    masked = "\n".join((public_line, *("[已脱敏]" for _ in sensitive_lines), trailing_line, ""))
    hidden_title = f"虚构名单 {mail}"
    hidden_body = "鸢尾纸飞机竞赛的检录桌在蓝色展架旁边。\n"
    for name, text in ((title, body), (hidden_title, hidden_body)):
        filename = name + ".md"
        raw = text.encode("utf-8")
        with (notes / filename).open("xb") as stream:
            stream.write(raw)
        expected_notes[filename] = sha256(raw)
    return title, body, masked, hidden_title, values


async def verify_privacy(workspace, client, session, root, notes, expected_notes):
    title, body, masked, hidden_title, values = privacy_fixture(notes, expected_notes)
    version = expected_notes[title + ".md"]
    hidden_version = expected_notes[hidden_title + ".md"]
    query = "陨石显微镜的十字标尺用什么颜色的校准片？"
    result, _ = await search(client, query, "privacy_search", session, private_values=values)
    check(result["skipped_count"] == 3
          and result["skipped"] == {"invalid_utf8": 1, "too_large": 1, "private_title": 1}
          and any(hit.get("title") == title and hit.get("sha256") == version
                  for hit in result["matches"]), "sanitized_note_search")
    hidden_result, _ = await search(client, "鸢尾纸飞机竞赛的检录桌在哪？", "hidden_title_search",
                                    session, private_values=values)
    check(all(hit.get("sha256") != hidden_version for hit in hidden_result["matches"]), "private_title_not_indexed")
    standalone = await cli(workspace, "search_notes", query=query, private_values=values)
    check(any(hit.get("title") == title and hit.get("sha256") == version
              for hit in standalone["matches"]), "cli_sanitized_note_search")
    indexed = json.loads(plain(root / "data" / "personal.json").read_text("utf-8"))
    check(len(indexed) == 1003 and version in indexed.values() and hidden_version not in indexed.values(),
          "private_title_not_in_index")

    args = {"title": title, "expected_sha256": version, "offset": 0}
    redacted = await call(client, "read_note", session, private_values=values, **args)
    cli_redacted = await cli(workspace, "read_note", private_values=values, **args)
    check(redacted.get("ok") is True and redacted.get("redacted") is True
          and redacted.get("sha256") == version and redacted.get("body") == masked
          and redacted.get("next_offset") is None, "whole_sensitive_lines_masked")
    check(without_session(cli_redacted) == without_session(redacted), "cli_sanitized_note_read")
    check(sha256(masked.encode("utf-8")) != version, "original_version_retained")
    args = {"title": hidden_title, "expected_sha256": hidden_version, "offset": 0}
    denied = await call(client, "read_note", session, private_values=values, **args)
    cli_denied = await cli(workspace, "read_note", expect_ok=False, private_values=values, **args)
    check(denied.get("ok") is False and denied.get("error") == "private_title"
          and without_session(cli_denied) == without_session(denied), "private_title_read_denied")

    changes = plain(plain(root / "data", directory=True) / "changes", directory=True)
    receipts_before = {entry.name for entry in changes.iterdir()}
    masked_edit = await call(client, "propose_save", session, title=title, body=masked,
                             expected_sha256=version, private_values=values)
    alternate_edit = await cli(workspace, "propose_save", expect_ok=False, title=title,
                               body="虚构的替代正文。\n", expected_sha256=version, private_values=values)
    check(masked_edit.get("ok") is False and masked_edit.get("error") == "redacted_source"
          and alternate_edit.get("error") == "redacted_source", "redacted_source_save_denied")
    sensitive_edit = await cli(workspace, "propose_save", expect_ok=False, title=title, body=body,
                               expected_sha256=version, private_values=values)
    check(sensitive_edit.get("error") == "private_input", "private_input_denied")
    check({entry.name for entry in changes.iterdir()} == receipts_before, "no_rejected_write_receipts")
    check_fixture(notes, expected_notes)
    print("PRIVACY_SMOKE private_titles=1 redacted_notes=1 sensitive_lines=10", flush=True)


async def verify(root, notes, originals, workspace, entry):
    lite, shared = installed_modules(root)
    async with connect(entry, workspace) as client:
        first_session = await search_episode(client, originals)
        await verify_cli_seed(workspace, client, first_session)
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

    async with connect(entry, workspace) as client:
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
            client, session, shared, notes, expected_notes, old_version, SHORT_BODY, workspace=workspace)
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
        cli_receipt = await cli(workspace, "save_status", request_id=new_receipt["request_id"])
        check(without_session(cli_receipt) == {"ok": True, **new_receipt, "current_matches": True},
              "cli_same_save_receipt")
        await search_episode(client, originals, session=session, skipped=2)
        await verify_privacy(workspace, client, session, root, notes, expected_notes)


async def main():
    root, notes, originals, workspace, entry = preflight()
    async with asyncio.timeout(900):
        await verify(root, notes, originals, workspace, entry)
    print("YILITE_GENERIC_PRIVACY=passed")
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
