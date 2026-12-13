# 毅直有办法 · 知识库 Lite

昨天让一个 AI 剪片，今天换另一个 AI，能接着做吗？这个免费的单机体验版用第八期视频的制作交接单，带你试一次。

**Windows 用户请从 [Releases](https://github.com/flaltangyi/yilite/releases) 下载文件名以 YiLite 开头的体验包**。发行包和源码包分开提供。电脑需要 Windows 10（2004 或更新）或 Windows 11 x64。另提供 Apple 芯片 Mac 入口。首次安装需联网，建议预留 5 GB。

## 三步开始

1. 右键 ZIP 选择「全部解压」。在能操作本机文件和终端的 AI 助手里打开整个 **YiLite** 文件夹。
2. 双击 **从这里开始.html**，复制安装提示词发给 AI。也可以复制 [安装提示词](YiLite/复制给AI.txt)。如果助手没有安装权限，在核对后双击 **Windows安装.cmd**，使用普通账户。两种入口选一个即可。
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
