"""Profile, session controls, and optional official secret change."""

from __future__ import annotations

import streamlit as st

from api_client import ApiError, CourseApiClient
from config import AppConfig, update_env_secret
from utils.display import SHANGHAI
from views.common import page_header, show_api_error


def render(client: CourseApiClient, config: AppConfig) -> None:
    page_header("账户与连接", "查看当前身份并管理本机登录会话")
    profile = client.get_profile()

    identity, connection = st.columns(2)
    with identity:
        with st.container(border=True):
            st.subheader(profile.get("name", "学生"))
            st.write(f"学号：`{profile.get('student_id', config.student_id)}`")
            st.write("学生密钥：已在本机配置")
            extra = profile.get("extra") or {}
            if extra:
                st.caption("扩展信息")
                st.json(extra, expanded=False)
    with connection:
        with st.container(border=True):
            st.subheader("API 连接")
            st.code(config.api_base_url, language=None)
            if client.token_expires_at:
                expiry = client.token_expires_at.astimezone(SHANGHAI).strftime("%Y-%m-%d %H:%M")
                st.write(f"Token 有效至：{expiry}")
            else:
                st.write("Token 状态：未登录")

    action_one, action_two = st.columns(2)
    if action_one.button("重新认证", use_container_width=True):
        try:
            client.clear_auth()
            client.login()
        except ApiError as error:
            show_api_error(error)
        else:
            st.session_state["flash_success"] = "已使用本地配置重新认证。"
            st.rerun()
    if action_two.button("退出登录", use_container_width=True):
        client.clear_auth()
        st.session_state["logged_out"] = True
        st.rerun()

    if config.enable_secret_change:
        st.divider()
        _secret_change(client, config)


def _secret_change(client: CourseApiClient, config: AppConfig) -> None:
    if st.session_state.get("secret_change_unsupported"):
        st.info("当前课程服务器不支持修改学生密钥，请联系管理员重置。")
        return

    st.subheader("修改学生密钥")
    st.caption("只有服务器官方接口可用时才会执行；成功后会同步更新本机 .env。")
    with st.form("secret-change-form", clear_on_submit=True):
        new_secret = st.text_input("新密钥", type="password")
        confirmation = st.text_input("再次输入新密钥", type="password")
        submitted = st.form_submit_button("修改密钥", type="primary")
    if not submitted:
        return
    if len(new_secret) < 16:
        st.warning("新密钥至少需要 16 个字符。")
        return
    if new_secret != confirmation:
        st.warning("两次输入的新密钥不一致。")
        return
    if new_secret == config.student_secret:
        st.warning("新密钥不能与当前密钥相同。")
        return

    try:
        client.change_secret(config.student_secret, new_secret)
    except ApiError as error:
        if error.status_code in {404, 405, 501}:
            st.session_state["secret_change_unsupported"] = True
            st.warning("服务器没有提供修改密钥接口，该功能已在当前会话中隐藏。")
            return
        show_api_error(error)
        return

    try:
        update_env_secret(config.env_path, new_secret)
    except (OSError, ValueError):
        # Best-effort rollback keeps the server and the unchanged local .env aligned.
        try:
            client.change_secret(new_secret, config.student_secret)
        except ApiError:
            st.error("服务器密钥已修改，但本机 .env 更新失败。请立即联系管理员并手动更新配置。")
        else:
            st.error("无法更新本机 .env，服务器密钥已自动恢复为原值。")
        return

    client.clear_auth()
    st.session_state.pop("api_client", None)
    st.session_state.pop("client_fingerprint", None)
    st.session_state["logged_out"] = False
    st.session_state["flash_success"] = "密钥修改成功，本机配置已更新并将重新登录。"
    st.rerun()
