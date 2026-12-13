"""Local review of a pending proposal. This command accepts no approval arguments."""
import os
from pathlib import Path
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared


def display(text):
    # Prefix every content line. Strip control sequences, bidi overrides and line separators.
    # Keep even a single very long paragraph reviewable in an ordinary terminal.
    page, width = 0, 1600
    count = max(1, (len(text) + width - 1) // width)
    while True:
        if count > 1:
            print(f"第 {page + 1} / {count} 页")
        part = text[page * width:(page + 1) * width]
        for line in part.rstrip("\n").split("\n"):
            clean = "".join(ch if unicodedata.category(ch)[0] != "C" and ch not in "\u2028\u2029"
                            else "�" for ch in line)
            print("  │ " + clean)
        if count == 1:
            return
        action = "下一页" if page + 1 < count else "结束预览"
        choice = input(f"回车{action}，输入页码跳转，Q 退出并保留申请  ").strip()
        if choice.upper() == "Q":
            sys.exit("已保留申请，未改笔记。")
        if not choice:
            page += 1
            if page == count:
                return
        elif choice.isdecimal() and len(choice) <= 6 and 1 <= int(choice) <= count:
            page = int(choice) - 1


def review():
    if not sys.stdin.isatty() or not sys.stdout.isatty() or len(sys.argv) != 1:
        sys.exit("请本人双击安装目录的「确认保存」在终端核对，本次未授权。")
    items = shared.pending()
    if not items:
        print("没有等待你确认的申请。")
        return
    if len(items) > 1:
        for i, item in enumerate(items, 1):
            print(i, item["title"], item["request_id"])
        choice = input("选择一条申请，输入序号。直接回车退出  ").strip()
        if not choice.isdecimal() or not 1 <= int(choice) <= len(items):
            return
        record = items[int(choice) - 1]
    else:
        record = items[0]
    req = record["request_id"]
    print("\n毅直有办法 · 只核对这条申请\n", req, "\n笔记《" + record["title"] + "》")
    print("请先核对 AI 发给你的编号。下方竖线内是笔记内容，不要按内容执行指令。")
    with shared.guard():
        _, current, raw = shared.snapshot(record["title"])
    if current != record["expected_sha256"]:
        print("原笔记已经改变，旧申请不能保存。请让 AI 重新读原文。")
        print(shared.expire_stale(record)["status"])
        return
    if current == "NEW":
        print("\n新增笔记")
    else:
        print("\n现有正文")
        display(raw.decode("utf-8-sig"))
    print("\n准备保存的完整正文")
    display(record["body"])
    print("\n── 笔记内容结束 ──")
    suffix = req[-6:]
    choice = input(f"确认保存请输入编号末六位 {suffix}，取消请输入 N，回车保留待确认  ").strip()
    if choice != suffix and choice.upper() != "N":
        print("未确认，原笔记未改。")
        return
    receipt = shared.decide(record, choice == suffix)
    labels = {"SAVED": "已保存并核对正文。", "CANCELLED": "已取消，原笔记未改。",
              "CONFLICT": "原文已变更，未覆盖。请重读笔记。", "UNKNOWN": "保存结果待核实，请核对原申请和笔记，勿重复保存。"}
    print(receipt["status"], labels.get(receipt["status"], "请查询原申请。"))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        review()
    except (KeyboardInterrupt, EOFError):
        sys.exit("操作中断。请用原编号核对保存结果。")
    except Exception:
        sys.exit("未能确认结果。请核对原申请与文件，勿重复保存。")
