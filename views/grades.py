"""Published grade table and chart."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from api_client import CourseApiClient
from utils.display import format_datetime, percentage
from views.common import page_header


def render(client: CourseApiClient) -> None:
    page_header("成绩与评语", "这里只显示课程管理员已经发布的成绩")
    grades = client.list_grades()
    if not grades:
        st.info("目前还没有已发布成绩。")
        return

    rows = []
    chart_rows = []
    for grade in grades:
        percent = percentage(grade.get("score"), grade.get("max_score"))
        name = grade.get("assignment_title", f"作业 {grade.get('assignment_id', '')}")
        rows.append(
            {
                "作业": name,
                "得分": grade.get("score"),
                "满分": grade.get("max_score"),
                "百分比": f"{percent:.2f}%" if percent is not None else "—",
                "评语": grade.get("feedback") or "—",
                "发布时间": format_datetime(grade.get("published_at")),
            }
        )
        if percent is not None:
            chart_rows.append({"作业": name, "百分比": percent})

    total_score = sum(float(item["score"]) for item in grades if isinstance(item.get("score"), (int, float)))
    total_max = sum(float(item["max_score"]) for item in grades if isinstance(item.get("score"), (int, float)) and isinstance(item.get("max_score"), (int, float)))
    metrics = st.columns(3)
    metrics[0].metric("已发布成绩", len(grades))
    metrics[1].metric("累计得分", f"{total_score:g} / {total_max:g}")
    metrics[2].metric("综合百分比", f"{total_score / total_max * 100:.2f}%" if total_max else "—")

    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    if chart_rows:
        st.subheader("成绩图表")
        st.bar_chart(pd.DataFrame(chart_rows).set_index("作业"), y="百分比", color="#3867d6")
