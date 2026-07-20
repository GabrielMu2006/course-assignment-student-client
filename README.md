# Course Assignment Student Client / 课程作业学生端

[![Tests](https://github.com/GabrielMu2006/course-assignment-student-client/actions/workflows/tests.yml/badge.svg)](https://github.com/GabrielMu2006/course-assignment-student-client/actions/workflows/tests.yml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.36%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)

[中文](#中文说明) · [English](#english)

---

## 中文说明

这是一个基于 Python 和 Streamlit 的本地学生客户端，对接“教学管理服务 API v1.1”。学生可以在自己的电脑上查看作业、提交文本和文件、附加 Markdown 格式的 AI 聊天记录、查看历史版本，以及查看已发布的成绩与个人统计。

所有学生共用课程 API 地址，每名学生使用自己的学号和学生密钥登录。服务器返回的 Bearer Token 只保存在当前运行内存中，不会写入磁盘。

### 功能

- 从本地 `.env` 自动读取 API 地址、学号和学生密钥；
- Token 过期后最多自动重新登录一次；
- 查看个人进度、作业状态和成绩图表；
- 查看作业 Markdown 说明、截止时间和迟交规则；
- 提交文本、普通作业文件和可选的 `LLM_chat_log.md`；
- 查看全部提交版本并下载自己的文件；
- 查看已发布成绩和教师评语；
- 查看个人资料、重新认证和退出登录；
- 仅在官方 API 明确支持时启用修改学生密钥。

### 系统要求

- Windows 10/11 或较新的 macOS；
- Python 3.11 或更高版本；
- 可以访问课程 API 的网络环境。

### 获取项目

可以从 [Releases](https://github.com/GabrielMu2006/course-assignment-student-client/releases) 下载发布压缩包，也可以克隆仓库：

```bash
git clone https://github.com/GabrielMu2006/course-assignment-student-client.git
cd course-assignment-student-client
```

### 配置个人账号

复制 `.env.example` 为 `.env`，然后填写自己的信息：

```dotenv
API_BASE_URL=https://pysummer.pkuai.cc/api/v1
STUDENT_ID=你的完整学号
STUDENT_SECRET="你的学生密钥"
REQUEST_TIMEOUT_SECONDS=15
ENABLE_SECRET_CHANGE=false
```

建议始终使用双引号包住密钥，以正确保留 `#`、空格等特殊字符。不要把 `.env` 上传到 Git、网盘共享目录或班级群。

macOS/Linux 用户可以进一步限制文件权限：

```bash
chmod 600 .env
```

### Windows 启动流程

1. 从 [python.org](https://www.python.org/downloads/windows/) 安装 Python 3.11 或更高版本。安装时建议勾选 **Add python.exe to PATH**。
2. 解压项目或克隆仓库，然后进入项目目录。
3. 打开 PowerShell，在项目目录中创建个人配置：

```powershell
Copy-Item .env.example .env
notepad .env
```

4. 在记事本中填写 `STUDENT_ID` 和 `STUDENT_SECRET`，保存并关闭。
5. 双击 `start.bat`，或在 PowerShell 中运行：

```powershell
.\start.bat
```

脚本会自动寻找 `py` 或 `python`、创建 `.venv`、安装运行依赖并启动 Streamlit。浏览器通常会自动打开 `http://localhost:8501`。

如果自动脚本无法运行，可以在 PowerShell 中手动执行：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

使用 `python --version` 或 `py -3 --version` 可以检查 Python 版本。关闭应用时，在命令窗口按 `Ctrl+C`。
如果系统没有 `py` 命令，但 `python --version` 显示 3.11 或更高版本，可将手动命令中的 `py -3` 替换为 `python`。

### macOS 启动流程

双击 `start.command`，或运行：

```bash
./start.command
```

脚本会创建本地 `.venv`、安装运行依赖并启动 Streamlit。也可以手动启动：

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

### 作业提交规则

- 作业文本和普通作业文件至少提供一个；
- 普通文件允许 `.txt`、`.py`、`.ipynb`、`.pdf`、`.zip`；
- AI 聊天记录必须是 `.md` 文件，不能单独作为作业提交；
- 每个文件最大 20 MB；
- 每次成功提交都会生成一个新版本，不覆盖旧版本；
- 是否迟交以服务器接收时间为准；
- 客户端不会执行、导入或解压学生上传的文件。

### 修改学生密钥

该功能默认关闭。只有课程服务器确认提供 `PUT /api/v1/auth/secret` 后，才应在 `.env` 中设置：

```dotenv
ENABLE_SECRET_CHANGE=true
```

如果服务器不支持该接口，客户端不会在本地模拟修改。请联系课程管理员重置密钥，然后手动更新 `.env`。

### 常见问题

**HTTP 530 或无法连接服务器**
通常表示课程服务器或公网入口不可用，并不代表学生密钥错误。稍后重试，或联系课程管理员。

**学号或学生密钥无效**
检查 `.env` 中的完整学号、引号和多余空格。密钥被管理员重置后，旧值会立即失效。

**Token 过期**
客户端会使用本地密钥重新登录一次。如果仍然失败，会停止重试并显示错误。

### 开发、测试与打包

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python scripts/build_release.py
```

打包脚本只收集白名单文件，明确排除 `.env`、`.venv`、缓存和本地下载内容，并在 `dist/` 中生成 ZIP 与 SHA-256 校验文件。

---

## English

This is a local Python and Streamlit student client for the Teaching Management Service API v1.1. Students can review assignments, submit text and files, attach AI chat logs in Markdown, browse submission history, and view published grades and personal statistics.

All students share one course API endpoint. Each student signs in with an individual student ID and secret. The Bearer token returned by the server is kept in memory for the current session only and is never written to disk.

### Features

- Loads the API URL, student ID, and student secret from a local `.env` file;
- Re-authenticates at most once when an access token expires;
- Shows personal progress, assignment status, and grade charts;
- Renders Markdown assignment descriptions, deadlines, and late-submission rules;
- Submits text, one assignment file, and an optional `LLM_chat_log.md`;
- Lists every submission version and downloads the student's own files;
- Displays published grades and instructor feedback;
- Shows the student profile and provides re-authentication and logout controls;
- Enables secret changes only when the official API explicitly supports them.

### Requirements

- Windows 10/11 or a recent version of macOS;
- Python 3.11 or newer;
- Network access to the course API.

### Get the project

Download a packaged archive from [Releases](https://github.com/GabrielMu2006/course-assignment-student-client/releases), or clone the repository:

```bash
git clone https://github.com/GabrielMu2006/course-assignment-student-client.git
cd course-assignment-student-client
```

### Configure your account

Copy `.env.example` to `.env`, then enter your own credentials:

```dotenv
API_BASE_URL=https://pysummer.pkuai.cc/api/v1
STUDENT_ID=your-full-student-id
STUDENT_SECRET="your-student-secret"
REQUEST_TIMEOUT_SECONDS=15
ENABLE_SECRET_CHANGE=false
```

Quoting the secret is recommended so characters such as `#` and spaces are preserved correctly. Never commit or share your `.env` file.

On macOS or Linux, restrict access to the file with:

```bash
chmod 600 .env
```

### Run on Windows

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/windows/). Selecting **Add python.exe to PATH** is recommended.
2. Extract the project or clone the repository, then open the project directory.
3. Open PowerShell in that directory and create your personal configuration:

```powershell
Copy-Item .env.example .env
notepad .env
```

4. Enter `STUDENT_ID` and `STUDENT_SECRET` in Notepad, save the file, and close it.
5. Double-click `start.bat`, or run it from PowerShell:

```powershell
.\start.bat
```

The launcher detects either `py` or `python`, creates `.venv`, installs runtime dependencies, and starts Streamlit. Your browser normally opens `http://localhost:8501` automatically.

If the launcher cannot run, use the manual PowerShell commands:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Use `python --version` or `py -3 --version` to check the installed Python version. Press `Ctrl+C` in the command window to stop the application.
If `py` is unavailable but `python --version` reports Python 3.11 or newer, replace `py -3` with `python` in the manual commands.

### Run on macOS

Double-click `start.command` or run:

```bash
./start.command
```

The launcher creates a local `.venv`, installs the runtime dependencies, and starts Streamlit. Manual setup is also supported:

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

### Submission rules

- Provide assignment text, an assignment file, or both;
- Assignment files may use `.txt`, `.py`, `.ipynb`, `.pdf`, or `.zip`;
- The optional AI chat log must be a `.md` file and cannot be submitted on its own;
- Each file is limited to 20 MB;
- Every successful submission creates a new version instead of replacing an older one;
- The server receipt time is authoritative for late submissions;
- The client never executes, imports, or extracts uploaded student files.

### Changing the student secret

This feature is disabled by default. Set the following only after the course server confirms support for `PUT /api/v1/auth/secret`:

```dotenv
ENABLE_SECRET_CHANGE=true
```

The client does not simulate password changes locally. If the endpoint is unavailable, ask the course administrator to reset the secret and then update `.env` manually.

### Troubleshooting

**HTTP 530 or unable to connect**
This normally indicates that the course server or its public gateway is unavailable; it does not mean that the student secret is wrong. Retry later or contact the course administrator.

**Invalid student ID or secret**
Check the complete student ID, quotes, and unintended whitespace in `.env`. An old secret stops working immediately after an administrator resets it.

**Expired token**
The client attempts one new login using the local secret. If that fails, it stops retrying and displays the error.

### Development, tests, and packaging

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python scripts/build_release.py
```

The release builder uses an explicit allowlist. It excludes `.env`, `.venv`, caches, and local downloads, then writes a ZIP archive and SHA-256 checksum to `dist/`.

## Security

- Never commit `.env` or paste a student secret into an issue;
- Do not include complete access tokens in logs or screenshots;
- Report suspected credential exposure to the course administrator and rotate the secret;
- Use the issue tracker only for client bugs that do not contain private student data.
