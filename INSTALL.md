# 安装 YiLite

[首页](README.md) · [复制安装提示词](Windows.md) · [接入助手](docs/connect-an-agent.md) · [常见问题](docs/faq.md)

先确认电脑符合条件，再选一种安装方式。安装包同时包含 Windows 和 Mac 入口，不需要安装两次。

| 需要检查 | Windows | Mac |
| --- | --- | --- |
| 系统 | Windows 10 2004 及以上或 Windows 11 | macOS 14 及以上 |
| 处理器 | Intel 或 AMD，x64 | Apple 芯片，原生 arm64 |
| 账户 | 普通用户，使用系统自带的 64 位命令环境 | 普通用户，无需管理员权限 |
| 安装位置 | 在资源管理器地址栏输入 `%LOCALAPPDATA%\YiLite13` | 在访达个人主目录中打开 `YiLite13` |

建议预留 5 GB。首次安装需要从 GitHub、PyPI、Hugging Face 等来源下载依赖和中文模型。可以复用已安装的 Obsidian。AI 助手和账号由你自己准备。

## 方式一 · 复制一段话给助手

打开[安装提示词](Windows.md)，复制整个代码框，发送给能联网、操作本机文件和运行程序的助手。看到系统授权、登录或工作区信任提示时，由你自己核对。完成后直接跳到「第一次使用」。

## 方式二 · 自己安装

1. 下载 [YiLite 1.3.0 完整包](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/download/v1.3.0/YiLite-1.3.0-Windows-x64-Mac-arm64.zip)。在 Release 页面手动选择文件时，选以 `YiLite-1.3.0` 开头的 ZIP。`Source code` 是给开发者查看的源码快照。
2. 对照[发布校验值](https://github.com/flaltangyi/obsidian-ai-knowledge-base/releases/download/v1.3.0/SHA256SUMS.txt)。下方命令只显示摘要，在下载文件所在目录运行对应的一条即可。若校验值不一致，请停止。
3. **完整解压**，进入 `YiLite` 文件夹。Windows 双击 `Windows安装.cmd`，Mac 双击 `Mac安装.command`。需要图文导航时，先打开 `从这里开始.html`。
4. 等待安装程序完成。若 Windows 弹出官方 Obsidian 安装向导，选择仅为当前用户安装。若签名、目录或系统安全检查失败，保留原文件，查看[常见问题](docs/faq.md)。

<details>
<summary>查看 ZIP 的 SHA-256 校验命令</summary>

**Windows PowerShell**

```powershell
(Get-FileHash -Algorithm SHA256 -LiteralPath '.\YiLite-1.3.0-Windows-x64-Mac-arm64.zip').Hash
```

**Mac 终端**

```sh
shasum -a 256 YiLite-1.3.0-Windows-x64-Mac-arm64.zip | cut -d ' ' -f 1
```

v1.3.0 完整包的 SHA-256 如下，字母大小写不影响比较。

```text
9f5a0e2b6062895843c5874b0559d159e0f48e0f34a4521cd50960fd68d20b46
```

</details>

## 第一次使用

| 打开位置 | 你会看到什么 |
| --- | --- |
| Obsidian → 打开本地仓库 → 新安装目录里的 `Vault` | 在「我的笔记」里可以看到《第八期制作交接单》等虚构笔记 |
| AI 助手 → 打开新安装目录里的 `Workspace` | 在支持的客户端中启用 `yilite` 工具，或按[助手接入指南](docs/connect-an-agent.md)选择命令行 |
| AI 助手的新对话 | 试用下面的提问，核对它能查到文件并区分已完成与待讨论的事项 |

```text
请用 yilite 查询「查第八期，继续剪片」。按命中的版本读取笔记，只说文件名、已完成事项和下一步，不保存，不输出路径、配置或日志。
```

**预期结果**　来源为《第八期制作交接单》。开场前 12 秒的粗剪和片头字幕样式已完成，正片的段落顺序还待讨论。可以换另一个助手，在同一个工作区再问「第八期还有什么没定？」。

## 已经装过旧版

v1.3.0 使用独立的 `YiLite13` 目录。旧版目录保留，资料不会自动合并。先用虚构笔记跑通，再把你自己筛选过的可共享 Markdown 结果放在新库的 `Vault/我的笔记` 这一层。请保留私人原件，不要把原有工作区、配置、索引或整套旧库复制进来。

日常使用时直接打开已安装的工作区。停用、移除和手动保存见[完整使用说明](YiLite/使用说明.md)。
