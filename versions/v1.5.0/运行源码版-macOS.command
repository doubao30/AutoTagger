#!/bin/bash
# macOS 源码直接运行脚本：自动建立独立虚拟环境并启动 AutoTagger
set -e
cd "$(dirname "$0")"

PYTHON_BIN="${PYTHON_BIN:-}"
if [ -z "${PYTHON_BIN}" ]; then
  for cand in \
    python3.11 \
    /Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11 \
    python3; do
    if command -v "${cand}" >/dev/null 2>&1; then
      PYTHON_BIN="$(command -v "${cand}")"
      break
    fi
  done
fi
if [ -z "${PYTHON_BIN}" ]; then
  echo "未找到 Python 3。请安装 python.org 的 Python 3.11 universal2 安装包后再运行："
  echo "  https://www.python.org/ftp/python/3.11.9/python-3.11.9-macos11.pkg"
  echo "按回车键关闭..."
  read -r _
  exit 1
fi

if "${PYTHON_BIN}" -c 'import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 11) else 1)' 2>/dev/null; then
  VENV=".venv-macos"
  REQ="requirements-macos-build.txt"
else
  OS_MAJOR="$(sw_vers -productVersion 2>/dev/null | cut -d. -f1)"
  if [ -n "${OS_MAJOR}" ] && [ "${OS_MAJOR}" -ge 14 ] && "${PYTHON_BIN}" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    VENV=".venv-macos-modern"
    REQ="requirements.txt"
  else
    echo "当前 Python 版本不适合 macOS ${OS_MAJOR:-未知}：请安装 python.org 的 Python 3.11 universal2 安装包，"
    echo "或显式指定 Python 3.11：PYTHON_BIN=/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11"
    echo "安装包地址：https://www.python.org/ftp/python/3.11.9/python-3.11.9-macos11.pkg"
    echo "按回车键关闭..."
    read -r _
    exit 1
  fi
fi

if [ ! -x "${VENV}/bin/python" ]; then
  echo "首次运行：正在创建 ${VENV} 并安装依赖（${REQ}）..."
  "${PYTHON_BIN}" -m venv "${VENV}"
  "${VENV}/bin/python" -m pip install --upgrade pip
  "${VENV}/bin/python" -m pip install -r "${REQ}"
fi

exec "${VENV}/bin/python" app.py "$@"