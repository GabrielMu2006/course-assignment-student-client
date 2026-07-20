#!/bin/bash
set -euo pipefail

CLIENT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$CLIENT_DIR"

PYTHON_BIN=""
VENV_READY="false"
if [ -x ".venv/bin/python" ] && .venv/bin/python -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
  PYTHON_BIN=".venv/bin/python"
  VENV_READY="true"
else
  for candidate in python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
      PYTHON_BIN="$candidate"
      break
    fi
  done
fi

if [ -z "$PYTHON_BIN" ]; then
  echo "未找到 Python 3.11 或更高版本。请先安装新版 Python。"
  read -r -p "按回车键关闭…"
  exit 1
fi

if [ ! -f ".env" ]; then
  echo "未找到 .env。请复制 .env.example 为 .env，并填写自己的学号和学生密钥。"
  read -r -p "按回车键关闭…"
  exit 1
fi

chmod 600 .env 2>/dev/null || true

if [ "$VENV_READY" != "true" ]; then
  echo "正在创建本地 Python 环境…"
  "$PYTHON_BIN" -m venv .venv
fi

echo "正在检查依赖…"
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt

echo "正在启动课程作业中心…"
exec .venv/bin/python -m streamlit run app.py
