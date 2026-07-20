"""Assignment list, detail, and submission form."""

from __future__ import annotations

import streamlit as st

from api_client import CourseApiClient
from utils.display import (
    assignment_status,
    can_submit,
    deadline_text,
    format_datetime,
    submission_status,
)
from utils.validation import SubmissionValidationError
from views.common import page_header, show_api_error


def render(client: CourseApiClient) -> None:
    page_header("作业中心", "查看要求并提交文本、作业文件与可选的 AI 聊天记录")
    assignments = client.list_assignments()
    if not assignments:
        st.info("目前没有已发布或已关闭的作业。")
        return

    assignment_by_id = {int(item["id"]): item for item in assignments}
    selected_id = st.selectbox(
        "选择作业",
        options=list(assignment_by_id),
        format_func=lambda item_id: _assignment_label(assignment_by_id[item_id]),
    )
    assignment = client.get_assignment(selected_id)

    status_columns = st.columns(4)
    status_columns[0].metric("状态", assignment_status(assignment.get("status")))
    status_columns[1].metric("满分", assignment.get("max_score", "—"))
    status_columns[2].metric("迟交", "允许" if assignment.get("allow_late") else "不允许")
    submission = assignment.get("submission_status") or {}
    status_columns[3].metric(
        "提交情况",
        submission_status(bool(submission.get("submitted")), submission.get("is_late")),
    )

    st.info(deadline_text(assignment.get("deadline")))
    st.subheader(assignment.get("title", f"作业 {selected_id}"))
    description = assignment.get("description") or "暂无作业说明。"
    st.markdown(description)

    if submission.get("submitted"):
        st.caption(
            f"最新版本：v{submission.get('latest_version', '—')} · "
            f"提交时间：{format_datetime(submission.get('submitted_at'))}"
        )

    grade = assignment.get("grade") or assignment.get("grade_status") or {}
    if grade.get("published"):
        with st.container(border=True):
            st.markdown(f"**已发布成绩：{grade.get('score', '—')} / {assignment.get('max_score', '—')}**")
            if grade.get("feedback"):
                st.write(grade["feedback"])

    st.divider()
    st.subheader("提交新版本")
    allowed, reason = can_submit(assignment)
    if not allowed:
        st.warning(reason)

    with st.form(f"submission-form-{selected_id}", clear_on_submit=False):
        text = st.text_area(
            "作业文本",
            height=180,
            placeholder="可以填写说明、答案或代码文本。文本和作业文件至少提供一个。",
            disabled=not allowed,
        )
        file = st.file_uploader(
            "作业文件（可选）",
            type=["txt", "py", "ipynb", "pdf", "zip"],
            disabled=not allowed,
            help="每个文件最大 20 MB。服务器不会执行或解压上传内容。",
        )
        chat_log = st.file_uploader(
            "AI 聊天记录（可选）",
            type=["md"],
            disabled=not allowed,
            help="必须是 Markdown 文件，字段名将按规范发送为 LLM_chat_log。",
        )
        confirmed = st.checkbox(
            "我已确认这是要提交的新版本",
            disabled=not allowed,
        )
        submitted = st.form_submit_button("提交作业", type="primary", disabled=not allowed)

    if submitted:
        if not confirmed:
            st.warning("请先确认本次提交。")
            return
        try:
            result = client.submit_assignment(selected_id, text, file, chat_log)
        except SubmissionValidationError as error:
            st.warning(str(error))
            return
        except Exception as error:
            from api_client import ApiError

            if isinstance(error, ApiError):
                show_api_error(error)
                return
            raise
        st.session_state["flash_success"] = (
            f"提交成功：版本 v{result.get('version', '—')}，"
            f"提交时间 {format_datetime(result.get('submitted_at'))}。"
        )
        st.rerun()


def _assignment_label(assignment: dict) -> str:
    submission = assignment.get("submission_status") or {}
    marker = "已提交" if submission.get("submitted") else "未提交"
    return f"{assignment.get('title', '未命名作业')} · {assignment_status(assignment.get('status'))} · {marker}"
