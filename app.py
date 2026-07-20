"""Local Streamlit student client for the teaching management API."""

from __future__ import annotations

import streamlit as st

from api_client import ApiError, CourseApiClient
from config import AppConfig, ConfigError
from views import account, assignments, dashboard, grades, submissions
from views.common import show_api_error, show_flash


st.set_page_config(
    page_title="课程作业中心",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root { --course-blue: #3155a5; --course-ink: #17223b; }
      .stApp { background: linear-gradient(180deg, rgba(49,85,165,.055), transparent 220px); }
      [data-testid="stSidebar"] { border-right: 1px solid rgba(49,85,165,.12); }
      [data-testid="stMetric"] {
        background: rgba(255,255,255,.72);
        border: 1px solid rgba(49,85,165,.13);
        border-radius: 14px;
        padding: 14px 16px;
      }
      h1, h2, h3 { color: var(--course-ink); letter-spacing: -.02em; }
      .stButton > button, .stDownloadButton > button { border-radius: 10px; }
    </style>
    """,
    unsafe_allow_html=True,
)


def main() -> None:
    try:
        config = AppConfig.from_env()
    except ConfigError as error:
        _configuration_screen(error)
        return

    client = _client_for(config)
    if st.session_state.get("logged_out"):
        _logged_out_screen(client)
        return

    if not client.is_authenticated:
        try:
            with st.spinner("正在连接课程服务器并验证学生身份…"):
                client.login()
        except ApiError as error:
            _login_error_screen(error)
            return

    user = client.user or {}
    with st.sidebar:
        st.markdown("## 📘 课程作业中心")
        st.caption(f"{user.get('name', '学生')} · {config.student_id}")
        st.divider()
        page = st.radio(
            "导航",
            ["学习概览", "作业中心", "提交记录", "成绩与评语", "账户与连接"],
            label_visibility="collapsed",
        )
        st.divider()
        st.caption("学生密钥来自本机 .env；访问令牌只保存在当前会话。")

    show_flash()
    try:
        if page == "学习概览":
            dashboard.render(client)
        elif page == "作业中心":
            assignments.render(client)
        elif page == "提交记录":
            submissions.render(client)
        elif page == "成绩与评语":
            grades.render(client)
        else:
            account.render(client, config)
    except ApiError as error:
        show_api_error(error)
        if error.status_code == 401:
            client.clear_auth()


def _client_for(config: AppConfig) -> CourseApiClient:
    existing = st.session_state.get("api_client")
    fingerprint = st.session_state.get("client_fingerprint")
    if not isinstance(existing, CourseApiClient) or fingerprint != config.fingerprint:
        existing = CourseApiClient(config)
        st.session_state["api_client"] = existing
        st.session_state["client_fingerprint"] = config.fingerprint
        st.session_state["logged_out"] = False
    return existing


def _configuration_screen(error: ConfigError) -> None:
    st.title("需要完成本机配置")
    st.error(str(error))
    st.markdown(
        """
        1. 在 `student_client` 文件夹中复制 `.env.example`，并将副本命名为 `.env`。
        2. 填写课程 API 地址、自己的学号和学生密钥。
        3. 保存后刷新此页面。

        `.env` 只应保存在自己的电脑上，不要提交到代码仓库或发送给他人。
        """
    )
    if st.button("重新读取配置"):
        st.rerun()


def _login_error_screen(error: ApiError) -> None:
    st.title("暂时无法登录")
    show_api_error(error)
    if st.button("重新尝试"):
        st.rerun()


def _logged_out_screen(client: CourseApiClient) -> None:
    st.title("你已退出本地会话")
    st.write("本机 `.env` 仍然保留学生账号配置。")
    if st.button("使用本地配置重新登录", type="primary"):
        client.clear_auth()
        st.session_state["logged_out"] = False
        st.rerun()


if __name__ == "__main__":
    main()
