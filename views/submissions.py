"""Submission history and protected file downloads."""

from __future__ import annotations

import streamlit as st

from api_client import ApiError, CourseApiClient, DownloadedFile
from utils.display import format_datetime
from views.common import page_header, show_api_error


def render(client: CourseApiClient) -> None:
    page_header("提交记录", "每次提交都会保留为独立版本，你可以下载自己的文件")
    assignments = client.list_assignments()
    if not assignments:
        st.info("目前没有可查询的作业。")
        return

    assignment_by_id = {int(item["id"]): item for item in assignments}
    selected_id = st.selectbox(
        "选择作业",
        options=list(assignment_by_id),
        format_func=lambda item_id: assignment_by_id[item_id].get("title", f"作业 {item_id}"),
        key="history-assignment",
    )
    history = client.list_submissions(selected_id)
    if not history:
        st.info("你还没有提交过这项作业。")
        return

    st.caption(f"共 {len(history)} 个提交版本，最新版本排在最前。")
    for submission in history:
        _submission_card(client, submission)


def _submission_card(client: CourseApiClient, submission: dict) -> None:
    submission_id = int(submission["id"])
    version = submission.get("version", "—")
    late_text = "迟交" if submission.get("is_late") else "按时提交"
    with st.container(border=True):
        title, timing = st.columns([1, 2])
        title.markdown(f"### 版本 v{version}")
        timing.caption(f"{format_datetime(submission.get('submitted_at'))} · {late_text}")

        text = submission.get("text")
        if text:
            with st.expander("查看提交文本"):
                st.code(text, language=None, wrap_lines=True)

        file_info = submission.get("file")
        chat_info = submission.get("LLM_chat_log")
        if not file_info and not chat_info:
            st.caption("该版本没有上传文件。")
            return

        file_column, chat_column = st.columns(2)
        if file_info:
            with file_column:
                st.markdown("**作业文件**")
                st.caption(file_info.get("original_name", "未命名文件"))
                _download_control(
                    client,
                    submission_id,
                    kind="file",
                    label="准备作业文件",
                )
        if chat_info:
            with chat_column:
                st.markdown("**AI 聊天记录**")
                st.caption(chat_info.get("original_name", "LLM_chat_log.md"))
                _download_control(
                    client,
                    submission_id,
                    kind="chat",
                    label="准备聊天记录",
                )


def _download_control(
    client: CourseApiClient,
    submission_id: int,
    *,
    kind: str,
    label: str,
) -> None:
    cache_key = f"download-{kind}-{submission_id}"
    cached = st.session_state.get(cache_key)
    if isinstance(cached, DownloadedFile):
        st.download_button(
            "下载",
            data=cached.content,
            file_name=cached.filename,
            mime=cached.content_type,
            key=f"save-{cache_key}",
            use_container_width=True,
        )
        return
    if st.button(label, key=f"prepare-{cache_key}", use_container_width=True):
        try:
            downloaded = (
                client.download_submission_file(submission_id)
                if kind == "file"
                else client.download_llm_chat_log(submission_id)
            )
        except ApiError as error:
            show_api_error(error)
            return
        st.session_state[cache_key] = downloaded
        st.rerun()
