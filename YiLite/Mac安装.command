#!/bin/bash
# Optional user-started entry for a local assistant without installation permissions.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
echo '正在核对文件清单。任何一项失败都会停止。'
/usr/bin/shasum -a 256 -c SHA256SUMS.txt
/bin/bash ./install-mac.sh
echo '完成。请把上方的 Workspace 和 Vault 路径告诉安装助手。'
