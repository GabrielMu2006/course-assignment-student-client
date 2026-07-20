"""Student progress dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from api_client import CourseApiClient
from utils.display import format_datetime, percentage, submission_status
from views.common import page_header


def render(client: CourseApiClient) -> None:
    page_header("学习概览", "你的作业进度和已发布成绩汇总")
    summary = client.get_student_summary()

    first_row = st.columns(4)
    first_row[0].metric("可见作业", summary.get("assignment_count", 0))
    first_row[1].metric("已提交", summary.get("submitted_count", 0))
    first_row[2].metric("按时提交", summary.get("on_time_count", 0))
    first_row[3].metric("迟交", summary.get("late_count", 0))

    second_row = st.columns(4)
    second_row[0].metric("未提交", summary.get("unsubmitted_count", 0))
    second_row[1].metric("已发布成绩", summary.get("graded_count", 0))
    second_row[2].metric(
        "累计得分",
        f"{summary.get('total_score', 0)} / {summary.get('total_max_score', 0)}",
    )
    average = summary.get("average_percentage")
    second_row[3].metric("平均百分比", f"{average:.2f}%" if isinstance(average, (int, float)) else "暂无")

    assignment_count = summary.get("assignment_count", 0) or 0
    submitted_count = summary.get("submitted_count", 0) or 0
    completion = min(1.0, submitted_count / assignment_count) if assignment_count else 0.0
    st.subheader("完成进度")
    st.progress(completion, text=f"已完成 {submitted_count} / {assignment_count} 项作业")

    assignments = summary.get("assignments") or []
    if not assignments:
        st.info("目前没有可见作业。")
        return

    rows = []
    score_rows = []
    for assignment in assignments:
        score = assignment.get("score")
        maximum = assignment.get("max_score")
        published = bool(assignment.get("grade_published"))
        row = {
            "作业": assignment.get("title", f"作业 {assignment.get('assignment_id', '')}"),
            "截止时间": format_datetime(assignment.get("deadline")),
            "提交状态": submission_status(
                bool(assignment.get("submitted")),
                assignment.get("is_late"),
            ),
            "最新提交 ID": assignment.get("latest_submission_id") or "—",
            "成绩": f"{score} / {maximum}" if published and score is not None else "未发布",
        }
        rows.append(row)
        score_percentage = percentage(score, maximum) if published else None
        if score_percentage is not None:
            score_rows.append({"作业": row["作业"], "百分比": score_percentage})

    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("逐项状态")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    with right:
        st.subheader("已发布成绩")
        if score_rows:
            chart = pd.DataFrame(score_rows).set_index("作业")
            st.bar_chart(chart, y="百分比", color="#3867d6")
        else:
            st.info("成绩发布后会在这里生成图表。")
