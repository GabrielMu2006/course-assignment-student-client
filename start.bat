@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
  if not errorlevel 1 goto :python_ready
)

py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>nul
if errorlevel 1 (
  echo 未找到 Python 3.11 或更高版本。请先从 python.org 安装新版 Python。
  pause
  exit /b 1
)

:python_ready

if not exist ".env" (
  echo 未找到 .env。请复制 .env.example 为 .env，并填写自己的学号和学生密钥。
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo 正在创建本地 Python 环境…
  py -3 -m venv .venv
  if errorlevel 1 goto :failure
)

echo 正在检查依赖…
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :failure

echo 正在启动课程作业中心…
.venv\Scripts\python.exe -m streamlit run app.py
exit /b %errorlevel%

:failure
echo 启动失败，请根据上方提示检查 Python 和网络连接。
pause
exit /b 1
