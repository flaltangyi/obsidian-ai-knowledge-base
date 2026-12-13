# 复制给 AI 助手安装 YiLite · Windows 与 macOS

[返回项目首页](README.md) · [我想手动安装](INSTALL.md) · [我已经安装，接入其他助手](docs/connect-an-agent.md)

使用能联网、能操作本机文件和终端的助手。点击下方代码框右上角的复制按钮，整段发送给它。只需要运行一次安装。

```text
请帮我安装免费的 YiLite 1.3.0。先在本机判断是否支持。Windows 10（2004 或更新）和 Windows 11 需要 Intel 或 AMD 的 x64 系统，Mac 需要 Apple 芯片和 macOS 14 或更新版本。请用普通账户，预留约 5 GB 空间。

请把官方体验包下载到新建的临时目录。
https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/download/v1.3.0/YiLite-1.3.0-Windows-x64-Mac-arm64.zip
压缩包 SHA-256 应为 9f5a0e2b6062895843c5874b0559d159e0f48e0f34a4521cd50960fd68d20b46

先核验哈希，再安全解压，按 UTF-8 核对 YiLite 里的 SHA256SUMS.txt、使用说明和本机对应的脚本。校验不符或系统拦截就停止。仅允许脚本从固定来源下载依赖、中文检索模型和缺失的官方 Obsidian，保持签名校验。Windows 在 YiLite 文件夹用普通 64 位 PowerShell 运行 .\install-windows.cmd，Mac 运行 /bin/bash ./install-mac.sh。只选一个入口。没有执行权限就指导我完整解压后双击对应的安装入口。

使用独立的 YiLite13，不读取或合并旧库，不动全局设置，不扫描本机资料。引导我用 Obsidian 打开 Vault，用当前 Agent 打开 Workspace。优先使用本地 MCP stdio，按当前客户端支持的方式在本机导入 Workspace/.mcp.json 中的服务配置。没有 MCP 但可以运行本机程序时，用 Workspace 内的 ./yilite 或 .\yilite.cmd，通过标准输入传一行 UTF-8 JSON。不要把任何笔记或密钥拼到命令行。两种方式只选一种。

只用虚构示例查询「查第八期，继续剪片」，按命中版本读结果。只报告安装、接入、检索的通过或失败类别，以及虚构示例的进度结论和必要的下一步。不要输出私人文件、完整原文、实际路径、设备信息、账号、配置、日志或凭据。登录、信任、授权和确认保存都由我本人操作。
```

## 看到什么才算安装成功

在新工作区问「查第八期，继续剪片」。助手应能引用《第八期制作交接单》，回答开场粗剪和字幕样式已完成，正片顺序还待讨论。能打开 Obsidian 仅表示笔记应用已经就绪，还要确认助手能查到示例。

[连接助手](docs/connect-an-agent.md) · [手动安装并核对结果](INSTALL.md) · [遇到问题](docs/faq.md) · [隐私说明](docs/privacy.md)
