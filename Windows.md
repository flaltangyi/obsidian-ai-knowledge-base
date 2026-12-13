# 让 AI 在 Windows 或 Mac 上安装

在电脑上打开一个能联网、能操作本机文件和终端的 AI 助手。点下方代码框右上角的复制按钮，把整段发给它。

只有网页聊天或手机时，请在电脑上[下载 ZIP](https://github.com/flaltangyi/yilite/releases/download/v1.2.0/YiLite-1.2.0-Windows-x64-Mac-arm64.zip) 并完整解压。打开 YiLite 文件夹里的「从这里开始.html」，按页面提示双击本机系统的安装入口。两种安装方式选一种即可。

```text
请在这台电脑上安装「毅直有办法 · 知识库 Lite 1.2.0」。先核对系统和可用空间，支持 Windows 10（2004 或更新）或 11 的 Intel / AMD 64 位电脑，以及 macOS 14 或更新版本的 Apple 芯片 Mac。建议预留 5 GB。用普通账户操作。

请从作者的公开仓库下载完整包到新的临时文件夹。
https://github.com/flaltangyi/yilite/releases/download/v1.2.0/YiLite-1.2.0-Windows-x64-Mac-arm64.zip
ZIP 的 SHA-256 应为 3494db30c2720f0443e2ce2acfea42b6b8e327fc9b93754d8f7c2eefdf03fb61

校验后安全解压，按 UTF-8 读取 YiLite 里的 SHA256SUMS.txt，核对每个文件，再检查使用说明和本平台脚本。允许按脚本的固定来源下载 Python、依赖、中文模型和缺失的官方 Obsidian。Windows 用普通 64 位 PowerShell 在 YiLite 里运行 .\install-windows.cmd。Mac 在该文件夹运行 /bin/bash ./install-mac.sh。只运行匹配本机的一个入口。全程保留签名检查和系统保护。遇到校验、权限、目录冲突或下载错误就停下说明。若你没有本机操作权限，给我下载链接，指导我完整解压后双击相应系统的安装入口。

只安装到独立的 YiLite12，保留旧库和已有应用，不读取旧笔记或密钥，不覆盖全局配置。需要登录、信任、系统授权和确认保存时交给我本人。按真实输出说明安装、示例检索重开与 Obsidian 验证结果。告诉我 Workspace 和 Vault 的准确位置，带我用 Codex 和支持本地工作区的 Antigravity 打开同一 Workspace，用 Obsidian 打开 Vault。工具接通后用 yilite 查询「查第八期，继续剪片」，按返回的版本和位置读原文，说明已完成事项、下一步和来源。未实测的环节请明确告诉我。
```

首次安装需要访问 GitHub、PyPI 和 Hugging Face。Lite 免费，AI 客户端和账号由你自行准备。下载与安装优先使用普通账户，遇到系统阻拦请先核对来源。

**从旧版升级**　新旧版本各有独立的笔记文件夹。备份后，可以把选定的 Markdown 文件复制到新仓库的「我的笔记」这一层。遇到同名笔记请先将副本改名。

[使用说明](YiLite/使用说明.md) · [文件校验清单](YiLite/SHA256SUMS.txt) · [两端验收说明](README.md#本次验收)
