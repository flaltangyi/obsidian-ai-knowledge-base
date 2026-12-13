# 版本记录

[首页](README.md) · [安装指南](INSTALL.md) · [GitHub Releases](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases)

新用户建议使用 **v1.3.0**。Windows x64 和 Apple 芯片 Mac 共用一个完整安装包。仓库更名和文档整理未改变已发布的安装包，已安装用户无需重装。

## [v1.3.0](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/tag/v1.3.0) · 通用助手接入与结果脱敏

- 支持通过本地 MCP stdio 或 JSON 命令行使用同一组工具，保留原有客户端适配。
- 增加敏感标题过滤、正文屏蔽和保存保护。独立安装到 `YiLite13`，保留旧库。
- 用合成资料验证两个入口的检索、按版本读取和保存回执。隐私用例覆盖 1 个敏感标题、10 行敏感内容和禁止覆盖脱敏原件。

[安装提示词](Windows.md) · [验证记录](https://github.com/flaltangyi/obsidian-ai-knowledge-base/actions/runs/49110531322) · [校验值](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/download/v1.3.0/SHA256SUMS.txt)

## [v1.2.0](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/tag/v1.2.0) · 长文分段与异常文件隔离

- 取消 100 篇笔记和单篇 350 字配额。长文自动分段，按命中位置读取，保留单文件 16 MiB 保护上限。
- 对超大和编码异常文件单独处理。Windows x64 和 Apple 芯片 Mac 使用 1,002 篇有效笔记、26,160 字符长文和两份异常文件验证。

## [v1.1.1](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/tag/v1.1.1) · Windows 免费体验版

- 提供 Windows x64 安装入口，保留 Apple 芯片 Mac 入口。
- 随包提供虚构的第八期项目交接示例，支持用不同助手接续查询、提议保存和核对结果。

## 验证范围

Windows 运行记录来自 Windows Server 2025 x64 的托管环境，使用普通账户，保存确认在自动化测试中模拟。Mac 验证在 Apple 芯片电脑上进行。上述记录不覆盖每个 Windows 10 / 11 桌面向导、每款第三方客户端或真人授权流程。
