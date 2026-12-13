# 毅直有办法 · 知识库 Lite 1.2.0

让两个 AI 接着做同一件事。用 Codex 记下剪片进度，再打开 Antigravity，问「第八期还差哪一步？」两个助手都能从同一份 Obsidian 笔记里找答案。

**[复制一段提示词，让 AI 安装](Windows.md)　｜　[直接下载 Windows 和 Mac 体验包](https://github.com/flaltangyi/yilite/releases/download/v1.2.0/YiLite-1.2.0-Windows-x64-Mac-arm64.zip)**

Windows 10（2004 或更新）和 Windows 11 的 Intel / AMD 64 位电脑，或运行 macOS 14 及以上版本的 Apple 芯片 Mac。首次安装需联网，建议预留 5 GB 空间。请用普通账户。

## 这次更新

- 取消笔记总篇数和单篇正文字数配额。长文按段落和句子自动切分，重叠部分保留上下文。只在本机建立分段索引，原 Markdown 文件保持完整。
- 搜索先给出最多 3 篇不同的笔记和命中位置，再按同一版本读原文。大量资料分批索引，尚未完成时会返回剩余段数，继续查询即可接着处理。
- 单文件超过 16 MiB、非 UTF-8、损坏或不安全的链接会单独跳过。助手能看到跳过数量和原因，其他笔记照常可查。16 MiB 是按文件实际字节计算的内存保护线。

## 安装后怎么用

1. 让 Codex 和支持工作区 MCP 的 Antigravity 打开同一个 **Workspace**，用 Obsidian 打开 **Vault**。本人核对首次授权。
2. 试问「查第八期，继续剪片」。让 AI 核对《第八期制作交接单》的原文，分清哪些已经做完。
3. 让一个 AI 提议保存虚构的周末计划。本人双击 **确认保存**，核对后输入申请编号末六位。长文可按页检查。换另一个 AI 的新对话，问「周末在哪集合？」不用把答案贴过去。

| 目录 | Windows | Apple 芯片 Mac |
| --- | --- | --- |
| 安装目录 | `%LOCALAPPDATA%\YiLite12` | `~/YiLite12` |
| AI 工作区 | `Workspace` | `Workspace` |
| Obsidian 仓库 | `Vault` | `Vault` |
| 确认入口 | `确认保存.cmd` | `确认保存.command` |

旧版装在单独的目录。这次安装保留旧库，不自动合并。请先备份，再按需将选定的 UTF-8 Markdown 副本放入新 `Vault/我的笔记` 这一层，避免覆盖同名笔记。

## 体验范围

本机免费使用。Obsidian 保存原文，OpenViking 用本地模型检索。程序只生成工作区级 MCP 配置，不自动收集聊天，不跨电脑同步。AI 客户端及账号需自行准备。在线 AI 会接收查询、匹配信息和它读取的原文，建议先用虚构资料练习。反馈时请隐藏私人笔记、原始日志和密钥。

## 本次验收

[Windows Server 2025 x64 普通账户](https://github.com/flaltangyi/yilite/actions/runs/49102650653) 和 Apple 芯片 Mac 均使用包含中文和空格的独立目录。两端各检索了 1,002 篇有效笔记，在 26,160 字符的长文末段找到校验码，跳过两个异常文件。两个独立的 MCP 会话验证了分页、同版本回读、重开不重复写入和长文缩短后旧段落退出检索。

本轮保存确认使用临时虚构资料和测试程序。Windows 10/11 的图形安装向导、AI 桌面授权和不同用户的真实对话仍待反馈。

[完整使用说明](YiLite/使用说明.md) · [校验清单](YiLite/SHA256SUMS.txt) · [自动验收代码](tests/windows_smoke.py) · [历次发布](https://github.com/flaltangyi/yilite/releases)
