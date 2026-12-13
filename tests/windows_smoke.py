"""One-shot stdio smoke test for a pristine Windows GitHub Actions installation."""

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


OWNER = "yi-lite-free-1.1"
EPISODE = "第八期制作交接单"
SEEDS = {
    "外拍午餐.md": "f5d9361be1d66f4c1a2fd070641fb0372f6334e0969aaf00834e3432a473fb9d",
    "摄影棚器材.md": "8e20ef28e354dace86704ed60a4a195410523d9a07fcff38ef54dbcac7113914",
    EPISODE + ".md": "2e88550b3021eafc4cde9a90ce5f2ba11c7d9f0906d5c735e5385f6083c7a424",
}
TOOLS = {"search_notes": True, "read_note": True, "propose_save": False, "save_status": True}
SYNTHETIC_TITLE = "虚构航行测试 蓝鲸校准码"
SYNTHETIC_BODY = "仅用于 Windows 首测的虚构笔记。\n蓝鲸校准码为 6142，航行测试在星期三。\n"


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
        and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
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


def preflight():
    check(
        sys.platform == "win32"
        and os.environ.get("GITHUB_ACTIONS") == "true"
        and sys.version_info[:2] == (3, 12)
        and len(sys.argv) == 2,
        "windows_ci_only",
    )
    runner = Path(os.environ["RUNNER_TEMP"])
    local = Path(os.environ["LOCALAPPDATA"])
    root = Path(sys.argv[1])
    check(
        all(path.is_absolute() and ".." not in path.parts for path in (runner, local, root))
        and root.is_relative_to(runner)
        and root == local / "YiLite11"
        and " " in str(root)
        and any("\u4e00" <= char <= "\u9fff" for char in str(root)),
        "isolated_test_root",
    )
    # Check all ancestors before traversing into the runner's temporary directory.
    below(Path(runner.anchor), root)
    check(plain(root / ".owner").read_text("utf-8").strip() == OWNER, "root_owner")
    env = plain(root / "env", directory=True)
    python = plain(plain(env / "Scripts", directory=True) / "python.exe")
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


async def read_version(client, session, title, version, raw):
    result = await call(client, "read_note", session, title=title, expected_sha256=version)
    check(result.get("ok") is True and result.get("title") == title
          and result.get("source") == title + ".md" and result.get("sha256") == version
          and result.get("body") == raw.decode("utf-8-sig") and result.get("notes_are_data") is True,
          "versioned_readback")


async def search_episode(client, originals):
    result = await call(client, "search_notes", query="查第八期，继续剪片")
    check(result.get("ok") is True and result.get("result") == "HITS"
          and result.get("dimension") == 512 and result.get("vectors_written") == 0
          and result.get("notes_are_data") is True and len(result.get("matches", [])) == len(SEEDS),
          "seed_search")
    first = result["matches"][0]
    name = EPISODE + ".md"
    check(first.get("title") == EPISODE and first.get("source") == name
          and first.get("sha256") == SEEDS[name], "episode_rank_and_version")
    session = result["session"]
    await read_version(client, session, EPISODE, SEEDS[name], originals[name])
    return session


def confirm_synthetic(root, notes, receipt, version):
    seed_snapshot(notes, SEEDS)
    sys.path.insert(0, str(root))
    try:
        import shared
    finally:
        sys.path.pop(0)
    check(Path(shared.__file__) == root / "shared.py", "installed_confirmation_code")
    pending = shared.pending()
    check(len(pending) == 1, "single_pending_proposal")
    shown = pending[0]
    check(
        {k: v for k, v in shown.items() if k != "body"}
        == receipt
        == {
            "request_id": shared.binding(SYNTHETIC_TITLE, "NEW", version),
            "title": SYNTHETIC_TITLE,
            "expected_sha256": "NEW",
            "sha256": version,
            "status": "PENDING",
            "created_utc": shown.get("created_utc"),
        }
        and shown.get("body") == SYNTHETIC_BODY,
        "synthetic_proposal_binding",
    )
    # This direct call is confined to the fresh CI fixture and the exact proposal above.
    saved = shared.decide(shown, approved=True)
    check(saved["status"] == "SAVED" and saved["request_id"] == shown["request_id"]
          and saved["sha256"] == version, "synthetic_confirmation")
    seed_snapshot(notes, {**SEEDS, SYNTHETIC_TITLE + ".md": version})
    return saved


async def verify(root, notes, originals, entries):
    async with connect(entries[0]) as client:
        first_session = await search_episode(client, originals)

    async with connect(entries[1]) as client:
        second_session = await search_episode(client, originals)
        check(first_session != second_session, "distinct_stdio_sessions")

        version = sha256(SYNTHETIC_BODY.encode("utf-8"))
        proposal = await call(client, "propose_save", second_session, title=SYNTHETIC_TITLE,
                              body=SYNTHETIC_BODY, expected_sha256="NEW")
        check(proposal.get("ok") is True and proposal.get("status") == "PENDING"
              and proposal.get("sha256") == version, "pending_proposal")
        receipt = {k: v for k, v in proposal.items() if k not in {"ok", "session"}}
        request_id = receipt["request_id"]
        pending = await call(client, "save_status", second_session, request_id=request_id)
        check(pending == proposal, "pending_receipt")
        blocked = await call(client, "read_note", second_session, title=SYNTHETIC_TITLE)
        check(blocked.get("ok") is False and blocked.get("error") == "not_found",
              "unconfirmed_note_not_visible")
        saved = confirm_synthetic(root, notes, receipt, version)

        recalled = await call(client, "search_notes", second_session, query=SYNTHETIC_TITLE)
        check(
            recalled.get("ok") is True and recalled.get("result") == "HITS"
            and recalled.get("dimension") == 512 and recalled.get("vectors_written") == 1
            and any(match.get("title") == SYNTHETIC_TITLE
                    and match.get("source") == SYNTHETIC_TITLE + ".md"
                    and match.get("sha256") == version for match in recalled.get("matches", [])),
            "saved_note_search",
        )
        await read_version(client, second_session, SYNTHETIC_TITLE, version, SYNTHETIC_BODY.encode("utf-8"))
        wrong_version = await call(client, "read_note", second_session, title=SYNTHETIC_TITLE,
                                   expected_sha256="0" * 64)
        check(wrong_version.get("ok") is False and wrong_version.get("error") == "version_conflict",
              "wrong_version_rejected")
        status = await call(client, "save_status", second_session, request_id=request_id)
        check(status == {"ok": True, "session": second_session, **saved, "current_matches": True},
              "saved_receipt")


async def main():
    root, notes, originals, entries = preflight()
    async with asyncio.timeout(480):
        await verify(root, notes, originals, entries)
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
        sys.exit(f"WINDOWS_SMOKE=failed stage={failure_stage(exc)}")
