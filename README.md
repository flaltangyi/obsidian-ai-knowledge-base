# 毅直有办法 · 知识库 Lite

昨天让一个 AI 剪片，今天换另一个 AI，能接着做吗？这个免费的单机体验版用第八期视频的制作交接单，带你试一次。

**[Windows 体验包 · 直接下载](https://github.com/flaltangyi/yilite/releases/download/v1.1.1/YiLite-1.1.1-Windows-x64-Mac-arm64.zip)　|　[复制一段提示词，让电脑 AI 安装](Windows.md)**

面向 Windows 10（2004 或更新）和 Windows 11 x64，也保留 Apple 芯片 Mac 入口。首次安装需联网，建议预留 5 GB。选择上面两种方式中的一种即可。

## 手动下载后的三步

1. 右键 ZIP 选择「全部解压」，打开解压后的 **YiLite** 文件夹。
2. 双击 **从这里开始.html**。可以让电脑 AI 打开整个 YiLite 文件夹，按页面里的提示词安装。也可以用普通账户双击 **Windows安装.cmd**。两个入口选一个即可。
3. 按安装结果，让 Codex 和支持本地工作区配置的 Antigravity 打开同一个 **Workspace**，让 Obsidian 打开 **Vault**。首次信任目录、登录和系统确认请本人操作。

先问「查第八期，继续剪片」。再让第一个 AI 提议保存一条虚构的周末计划，自己确认后，换另一个 AI 的新对话问「我的周末计划是什么」。别把答案贴过去。

## 文件在哪里

| 用途 | Windows 路径 |
| --- | --- |
| 两个 AI 的工作区 | `%LOCALAPPDATA%\YiLite11\Workspace` |
| Obsidian 仓库 | `%LOCALAPPDATA%\YiLite11\Vault` |
| 核对 AI 的保存提议 | `%LOCALAPPDATA%\YiLite11\确认保存.cmd` |

## 体验范围

- 单机、一个专用仓库、最多 100 篇短笔记，每篇最多 350 字。Obsidian 保留 Markdown 正文，OpenViking 在本机生成检索向量。AI 可检索、读原文、提出保存申请、查回执。本人确认后写入。
- 只生成工作区内的 MCP 配置。没有远程服务、自动采集聊天或跨设备同步。只用虚构或允许提供给所选 AI 的资料。在线 AI 能看到搜索词、候选标题和读到的正文。
- 自备电脑 AI 助手及账号。本项目不收费，所用 AI 客户端及服务按各自方案计算。首次安装会下载固定版本的 Python、依赖、中文模型及缺失的 Obsidian。请勿把凭据、笔记或原始日志发到公开问题区。

[完整使用说明](YiLite/使用说明.md) · [Windows 自动检查](https://github.com/flaltangyi/yilite/actions/workflows/windows.yml) · [校验清单](YiLite/SHA256SUMS.txt)

## 实测范围

[Windows x64 自动验收](https://github.com/flaltangyi/yilite/actions/runs/49100474828) 在 GitHub 托管的 Windows Server 2025 普通账户环境完成，使用带中文和空格的路径，核对官方 Obsidian 安装包与已签名程序，运行本地模型检索、重开索引，并用两个独立 MCP 会话检查了第八期原文、暂存、模拟确认和当前版本回读。

Windows 10/11 的安装向导、桌面客户端首次授权和实际 AI 对话还需要体验者验证。Mac 端此前已用 Codex CLI 与 Antigravity CLI 在同一台电脑完成第八期跨 AI 接续。
