<h1 align="center">YiLite · Obsidian 多 AI 共享知识库</h1>

<p align="center">把项目进度写进一份本地笔记。下次换个 AI 助手，也能接着做。</p>

<p align="center">
  <a href="https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/tag/v1.3.0"><strong>当前推荐版 v1.3.0 · 免费体验</strong></a>
  · Windows x64 · Apple 芯片 Mac
</p>

<p align="center">
  <a href="Windows.md"><strong>复制安装提示词</strong></a> ·
  <a href="https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/download/v1.3.0/YiLite-1.3.0-Windows-x64-Mac-arm64.zip"><strong>下载完整安装包</strong></a> ·
  <a href="INSTALL.md">手动安装</a> ·
  <a href="docs/connect-an-agent.md">接入助手</a> ·
  <a href="CHANGELOG.md">版本记录</a>
</p>

[快速开始](#快速开始) · [功能清单](#功能清单) · [适用范围](#适用范围) · [文档导航](#文档导航) · [验证记录](#验证记录)

## 换个助手，能接上昨天的进度吗？

试着问「第八期剪到哪了？」换个助手，打开同一工作区，再问「接下来做什么？」两个助手都能从安装包里的[虚构交接单](YiLite/kit/seed/我的笔记/第八期制作交接单.md)找到答案。

| 已经做完 | 下一步 | 依据 |
| --- | --- | --- |
| 前 12 秒开场粗剪、片头字幕样式 | 商定正片的段落顺序 | 《第八期制作交接单》 |

你可以在 Obsidian 里直接编辑 Markdown 笔记。YiLite 用 OpenViking 在本机检索，助手按命中的版本读取。换助手时，共享的是你选出的项目结论，聊天记录仍留在各自的客户端。

## 快速开始

1. **选一种安装方式。** 有能下载文件、运行本机程序的助手，就把[整段提示词](Windows.md)复制给它。也可以[下载 ZIP](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/download/v1.3.0/YiLite-1.3.0-Windows-x64-Mac-arm64.zip)，完整解压后打开 `YiLite/从这里开始.html`。
2. **打开两个目录。** 安装后，在 Obsidian 里打开 `YiLite13/Vault`，在 AI 助手里打开 `YiLite13/Workspace`。[选一种接入方式](docs/connect-an-agent.md)。
3. **用示例试一次。** 让助手查「第八期」，说出文件名和待讨论事项。换个助手问「正片顺序定了吗？」答案应是「待讨论」。

> [!IMPORTANT]
> 新库与旧库分开。只把你愿意让助手看到的结果放在 `Vault/我的笔记` 这一层。自动脱敏会漏掉部分私人信息，在线助手也可能把问题和工具结果发给模型服务商。[了解数据范围](docs/privacy.md)

## 功能清单

| 功能 | 使用效果 |
| --- | --- |
| **助手接力** | 多个助手在同一台电脑上共用笔记。可选本地 MCP 或 JSON 命令行。 |
| **Markdown** | 在 Obsidian 中直接编辑笔记，原有笔记库不会自动导入。 |
| **语义检索** | 用中文提问，每次最多返回 3 篇不同的笔记，附来源和命中位置。 |
| **长文分段** | 自动分段，直接定位相关段落，按同一版本继续翻页。 |
| **异常隔离** | 不设总篇数和单篇字数配额。超过 16 MiB 或编码异常的文件单独跳过，其他笔记仍可查。 |
| **确认保存** | 助手提议新建或更新，你在本机核对并确认。换个助手也能用原编号查询结果。 |
| **版本保护** | 读取后原文发生变化，旧申请不能覆盖新版本。 |
| **隐私过滤** | 跳过疑似敏感标题，屏蔽识别到的敏感行后再索引和分页。脱敏内容不能覆盖原件。 |

## 适用范围

| 项目 | 当前支持 |
| --- | --- |
| Windows | Windows 10 2004 及以上或 Windows 11，Intel / AMD x64，普通账户 |
| Mac | Apple 芯片，macOS 14 及以上 |
| AI 助手 | 支持本地 MCP stdio，或能运行本机命令并通过标准输入输出读写 JSON。仅提供网页聊天或远程 URL 的客户端无法直接连接。 |
| 安装条件 | 建议预留 5 GB。首次安装需联网下载依赖和中文模型。检索在本机进行，AI 助手及其账号由你自己准备。 |

本版供单机使用。暂不提供跨设备同步、多人权限管理和远程知识库服务。免费体验包不含第三方 AI 服务费用。

## 文档导航

| 我想做什么 | 从这里看 |
| --- | --- |
| 安装并验证示例 | [复制提示词](Windows.md) · [手动安装](INSTALL.md) |
| 换个助手查笔记、存结果 | [接入指南](docs/connect-an-agent.md) · [完整说明](YiLite/使用说明.md) |
| 了解助手能看到什么 | [隐私与数据范围](docs/privacy.md) |
| 排查安装、检索和保存问题 | [常见问题](docs/faq.md) |
| 查阅新功能和验证范围 | [版本记录](CHANGELOG.md) · [所有发布版本](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases) |
| 反馈问题或贡献改进 | [反馈与贡献指南](CONTRIBUTING.md) |

## 验证记录

[![Windows x64 自动验证](https://github.com/flaltangyi/obsidian-ai-knowledge-base/actions/workflows/windows.yml/badge.svg?branch=main)](https://github.com/flaltangyi/obsidian-ai-knowledge-base/actions/workflows/windows.yml)

v1.3.0 在 Windows x64 托管环境和 Apple 芯片 Mac 上使用合成资料验证。用例包括 1,002 篇有效笔记、26,160 字符长文的尾段检索、两份异常文件隔离、跨入口回读与脱敏。未逐一测试所有第三方助手的界面和授权流程。

[查看验收用例](tests/windows_smoke.py) · [查看 v1.3.0 Windows 运行结果](https://github.com/flaltangyi/obsidian-ai-knowledge-base/actions/runs/49110531322)
