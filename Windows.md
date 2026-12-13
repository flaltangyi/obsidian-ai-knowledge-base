# 复制一段话，让电脑上的 Agent 安装 YiLite

适用于 Windows 和 Apple 芯片 Mac。使用能联网、能操作本机文件和终端的助手，复制下面整段给它。

```text
请帮我安装免费的 YiLite 1.3.0。先在本机判断是否支持。Windows 10（2004 或更新）和 Windows 11 需要 Intel 或 AMD 的 x64 系统，Mac 需要 Apple 芯片和 macOS 14 或更新版本。请用普通账户，预留约 5 GB 空间。

请把官方体验包下载到新建的临时目录。
https://github.com/flaltangyi/yilite/releases/download/v1.3.0/YiLite-1.3.0-Windows-x64-Mac-arm64.zip
压缩包 SHA-256 应为 9f5a0e2b6062895843c5874b0559d159e0f48e0f34a4521cd50960fd68d20b46

先核验哈希，再安全解压，按 UTF-8 核对 YiLite 里的 SHA256SUMS.txt、使用说明和本机对应的脚本。校验不符或系统拦截就停止。仅允许脚本从固定来源下载依赖、中文检索模型和缺失的官方 Obsidian，保持签名校验。Windows 在 YiLite 文件夹用普通 64 位 PowerShell 运行 .\install-windows.cmd，Mac 运行 /bin/bash ./install-mac.sh。只选一个入口。没有执行权限就指导我完整解压后双击对应的安装入口。

使用独立的 YiLite13，不读取或合并旧库，不动全局设置，不扫描本机资料。引导我用 Obsidian 打开 Vault，用当前 Agent 打开 Workspace。优先使用本地 MCP stdio，按当前客户端支持的方式在本机导入 Workspace/.mcp.json 中的服务配置。没有 MCP 但可以运行本机程序时，用 Workspace 内的 ./yilite 或 .\yilite.cmd，通过标准输入传一行 UTF-8 JSON。不要把任何笔记或密钥拼到命令行。两种方式只选一种。

只用虚构示例查询「查第八期，继续剪片」，按命中版本读结果。只报告安装、接入、检索的通过或失败类别，以及虚构示例的进度结论和必要的下一步。不要输出私人文件、完整原文、实际路径、设备信息、账号、配置、日志或凭据。登录、信任、授权和确认保存都由我本人操作。
```

## 也可以手动安装

[下载完整包](https://github.com/flaltangyi/yilite/releases/download/v1.3.0/YiLite-1.3.0-Windows-x64-Mac-arm64.zip)，全部解压，打开 YiLite 文件夹里的「从这里开始.html」。Windows 用户可双击「Windows安装.cmd」，Mac 用户可双击「Mac安装.command」。已经由助手安装的用户无需再运行。

## 接入你正在用的助手

- **支持本地 MCP stdio**　优先打开新 Workspace。如果助手需要手动添加服务，在本机按客户端要求导入 `Workspace/.mcp.json` 中的 `mcpServers.yilite`，或把其中的 `command`、`args` 填到本机的对应字段。只启用一份配置。不要把配置内容粘贴到聊天或公开问题区。
- **能运行本地程序**　在 Workspace 里用 Windows 的 `.\yilite.cmd` 或 Mac 的 `./yilite`。给程序的标准输入传一行 UTF-8 JSON，读取标准输出的一行 JSON。查询示例见下。
- **仅能网页聊天**　若助手没有本机访问能力，可以指导你安装，无法直接查询本机资料。

```json
{"tool":"search_notes","arguments":{"query":"查第八期，继续剪片"}}
```

只把允许助手看到的结果放入新库。请先用虚构示例体验。使用在线助手时，输入的问题及工具结果可能发送给它的模型服务。内置规则无法判断所有姓名、业务细节和其他隐私。

[使用说明与四个工具](YiLite/使用说明.md) · [校验清单](YiLite/SHA256SUMS.txt) · [跨入口自动验证](https://github.com/flaltangyi/yilite/actions/runs/49110009834)
