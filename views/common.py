"""Common Streamlit presentation helpers."""

from __future__ import annotations

import streamlit as st

from api_client import ApiError


def page_header(title: str, subtitle: str) -> None:
    st.title(title)
    st.caption(subtitle)


def show_api_error(error: ApiError) -> None:
    if error.code == "INVALID_CREDENTIALS":
        st.error("学号或学生密钥无效。请检查本地 .env，或联系课程管理员重置密钥。")
    elif error.code in {"SERVICE_UNAVAILABLE", "NETWORK_TIMEOUT", "TLS_ERROR", "NETWORK_ERROR"}:
        st.error(error.message)
        st.caption("本地配置和已选择的文件不会因此上传。请检查网络后重试。")
    elif error.code == "INVALID_RESPONSE":
        st.error("课程服务器响应与 API v1.1 规范不一致。")
    else:
        st.error(error.message)
    st.caption(f"错误码：{error.code}")


def show_flash() -> None:
    success = st.session_state.pop("flash_success", None)
    warning = st.session_state.pop("flash_warning", None)
    if success:
        st.success(success)
    if warning:
        st.warning(warning)
