#!/bin/bash
# Optional user-started entry for a local assistant without installation permissions.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
echo '正在核对文件清单。任何一项失败都会停止。'
/bin/bash ./install-mac.sh
echo '完成。请在本机从 YiLite13 打开 Workspace 和 Vault。不要分享路径、配置或日志。'
