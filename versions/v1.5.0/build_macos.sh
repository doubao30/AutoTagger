#!/usr/bin/env bash
# AutoTagger v1.5.0 macOS 通用便携版构建脚本（Intel x86_64 + Apple Silicon arm64）
# 运行环境：macOS 10.15 及以上；需要 Python 3.11 universal2（python.org 官方安装包）
# 用法：bash build_macos.sh
# 只生成便携版 zip（AutoTagger-便携版-v1.5.0-macOS.zip），不生成 DMG 安装版。
set -euo pipefail
cd "$(dirname "$0")"

VERSION="1.5.0"
APP_NAME="AutoTagger"
RELEASE_DIR="release"
PORTABLE_ZIP="${RELEASE_DIR}/AutoTagger-便携版-v${VERSION}-macOS.zip"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "错误：macOS 的 .app 必须在 macOS 上构建，不能在 Windows 或 Linux 上交叉编译。" >&2
  exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-}"
if [[ -z "${PYTHON_BIN}" ]]; then
  for cand in \
    python3.11 \
    /Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11 \
    /usr/local/bin/python3.11 \
    /opt/homebrew/bin/python3.11; do
    if command -v "${cand}" >/dev/null 2>&1; then
      PYTHON_BIN="$(command -v "${cand}")"
      break
    fi
  done
fi
if [[ -z "${PYTHON_BIN}" || ! -x "${PYTHON_BIN}" ]]; then
  echo "错误：没有找到 Python 3.11。" >&2
  echo "请先安装 python.org 的 Python 3.11 macOS universal2 安装包（不要用 Homebrew 的单芯片 Python）：" >&2
  echo "  https://www.python.org/downloads/macos/" >&2
  echo "然后重新执行：PYTHON_BIN=/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11 bash build_macos.sh" >&2
  exit 1
fi

REAL_PY="$("${PYTHON_BIN}" -c 'import sys; print(sys.executable)')"
ARCHS="$(lipo -archs "${REAL_PY}" 2>/dev/null || true)"
echo "Python：${REAL_PY}"
echo "架构：${ARCHS}"
if [[ "${ARCHS}" != *"x86_64"* || "${ARCHS}" != *"arm64"* ]]; then
  echo "错误：${REAL_PY} 不是 universal2（需要同时包含 x86_64 和 arm64）。" >&2
  echo "请使用 python.org 官方 universal2 安装包，而不是 Homebrew 的 Python。" >&2
  exit 1
fi
"${PYTHON_BIN}" -c 'import sys; assert sys.version_info[:2] == (3, 11), f"需要 Python 3.11，当前为 {sys.version}"'

echo "==> 创建独立构建环境 .venv-macos"
"${PYTHON_BIN}" -m venv .venv-macos
# shellcheck disable=SC1091
source .venv-macos/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-macos-build.txt
python -c 'import PySide6; print("PySide6:", PySide6.__version__)'

echo "==> PyInstaller 打包 universal2 .app（最低系统 macOS 10.15）"
export MACOSX_DEPLOYMENT_TARGET="10.15"
python -m PyInstaller --clean --noconfirm AutoTagger-macOS.spec

APP_PATH="dist/${APP_NAME}.app"
EXE_PATH="${APP_PATH}/Contents/MacOS/${APP_NAME}"
if [[ ! -f "${EXE_PATH}" ]]; then
  echo "错误：未找到 ${EXE_PATH}，打包失败。" >&2
  exit 1
fi

BIN_ARCHS="$(lipo -archs "${EXE_PATH}")"
echo "可执行文件架构：${BIN_ARCHS}"
if [[ "${BIN_ARCHS}" != *"x86_64"* || "${BIN_ARCHS}" != *"arm64"* ]]; then
  echo "错误：生成的 AutoTagger 不是 universal2：${BIN_ARCHS}" >&2
  exit 1
fi

echo "==> 代码签名（未配置 CODESIGN_IDENTITY 时使用 ad-hoc 签名）"
if [[ -n "${CODESIGN_IDENTITY:-}" ]]; then
  codesign --force --deep --options runtime --sign "${CODESIGN_IDENTITY}" "${APP_PATH}"
else
  codesign --force --deep --sign - "${APP_PATH}"
fi
codesign --verify --deep --strict --verbose=2 "${APP_PATH}" || true

mkdir -p "${RELEASE_DIR}"
rm -f "${PORTABLE_ZIP}"

echo "==> 生成便携版 ${PORTABLE_ZIP}"
ditto -c -k --sequesterRsrc --keepParent "${APP_PATH}" "${PORTABLE_ZIP}"

echo ""
echo "构建完成（仅便携版）："
ls -lh "${PORTABLE_ZIP}" "${APP_PATH}" | sed 's/^/  /'
echo ""
echo "提示：未使用 Apple Developer ID 签名/公证的包首次打开时，可能需要在 Finder 里右键 AutoTagger.app → 打开。"