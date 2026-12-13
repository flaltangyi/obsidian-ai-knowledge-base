#!/bin/bash
# YiLite free preview. No shell profile edits, no system Python, no sudo.
set -euo pipefail
umask 077
# Only fixed status messages are shared with an installing assistant.
exec 3>&1
exec 2>/dev/null
phase=preflight
trap 'echo "SETUP=failed stage=$phase" >&3' ERR
cd "$(dirname "$0")"
/usr/bin/shasum -a 256 -c SHA256SUMS.txt >/dev/null
base="$PWD"
[ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = arm64 ] && [ "$(/usr/bin/sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || { echo '需要 Apple 芯片的 macOS 14+ 原生终端，已停止。' >&3; exit 2; }
[ "$(id -u)" != 0 ] || { echo '请用普通账户安装，无需 sudo。' >&3; exit 2; }
root="$HOME/YiLite13"
marker=yi-lite-free-1.3
if [ -L "$root" ] || [ -e "$root" ]; then
  [ -d "$root" ] && [ ! -L "$root" ] && [ ! -L "$root/.owner" ] && [ -f "$root/.owner" ] && [ "$(cat "$root/.owner")" = "$marker" ] || { echo 'YiLite13 目录不属于本安装程序，已停止，未覆盖。' >&3; exit 2; }
else
  mkdir -m 700 "$root"
  printf '%s\n' "$marker" > "$root/.owner"
fi
cd "$root"
for item in uv.whl uv py bin cache env downloads lite.py server.py shared.py approve.py privacy.py config.json Vault data Workspace '确认保存.command'; do
  if [ -L "$item" ]; then echo "不接受链接 $item" >&3; exit 2; fi
done
phase=runtime
echo '[1/4] 正在准备独立的 Python 环境，首次下载可能较慢。'
sha=ad07db18d9b73584fdd080232756121175c8444f09a1c2198c5652f5ff28a796
check() { [ "$( /usr/bin/shasum -a 256 "$1" | cut -d' ' -f1 )" = "$sha" ]; }
scratch="$(mktemp -d "$root/.start.XXXXXXXX")"
cleanup() { /bin/rm -f "$scratch/uv" "$scratch/uv.whl"; /bin/rmdir "$scratch" || true; }
trap cleanup EXIT
if [ ! -f uv.whl ]; then
  /usr/bin/curl -q --proto '=https' --proto-redir '=https' -fsSL --connect-timeout 20 --max-time 420 --retry 1 -o "$scratch/uv.whl" 'https://files.pythonhosted.org/packages/11/e6/4aa347863e6dfd61e834e529ea8b0d16e357cc798ced8af406cc13cb1f35/uv-0.13.15-py3-none-macosx_11_0_arm64.whl'
  check "$scratch/uv.whl" || { echo 'uv 下载校验失败，停止。' >&3; exit 3; }
  mv -n "$scratch/uv.whl" uv.whl
fi
check uv.whl || { echo 'uv 文件校验失败，停止。' >&3; exit 3; }
/usr/bin/unzip -p uv.whl uv-0.13.15.data/scripts/uv > "$scratch/uv"
chmod 700 "$scratch/uv"
export UV_NO_CONFIG=1 UV_NO_PROJECT=1 UV_PYTHON_INSTALL_DIR="$root/py" UV_PYTHON_BIN_DIR="$root/bin" UV_CACHE_DIR="$root/cache"
export UV_CONCURRENT_DOWNLOADS=6 UV_HTTP_TIMEOUT=240 UV_HTTP_RETRIES=2 UV_LINK_MODE=copy
unset UV_INDEX UV_INDEX_URL UV_EXTRA_INDEX_URL UV_FIND_LINKS UV_INSECURE_HOST UV_DEFAULT_INDEX UV_NATIVE_TLS UV_PYTHON_INSTALL_MIRROR UV_PYTHON_DOWNLOADS_JSON_URL PYTHONPATH PYTHONHOME VIRTUAL_ENV
"$scratch/uv" python install 3.12.16 --no-bin --no-registry >/dev/null
if [ -d env ] && { [ ! -x env/bin/python ] || [ ! -f env/pyvenv.cfg ]; }; then
  [ ! -e env.interrupted ] && [ ! -L env.interrupted ] || { echo '保留了上一次的未完成环境，停止。' >&3; exit 2; }
  mv -n env env.interrupted
fi
if [ ! -e env ]; then "$scratch/uv" venv --python 3.12.16 --managed-python env >/dev/null; fi
phase=dependencies
echo '[2/4] 正在安装 OpenViking 与锁定版本的依赖。'
"$scratch/uv" pip install --python "$root/env/bin/python" --only-binary :all: --require-hashes --default-index https://pypi.org/simple -r "$base/kit/mac.lock" >/dev/null
phase=workspace
"$root/env/bin/python" -I -B -X utf8 "$base/kit/install.py" "$@"
