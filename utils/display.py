"""Presentation helpers that do not depend on Streamlit."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo


SHANGHAI = ZoneInfo("Asia/Shanghai")


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=SHANGHAI)
    return parsed.astimezone(SHANGHAI)


def format_datetime(value: str | None, fallback: str = "—") -> str:
    parsed = parse_datetime(value)
    return parsed.strftime("%Y-%m-%d %H:%M") if parsed else fallback


def deadline_text(value: str | None) -> str:
    deadline = parse_datetime(value)
    if not deadline:
        return "截止时间未知"
    seconds = int((deadline - datetime.now(SHANGHAI)).total_seconds())
    formatted = deadline.strftime("%Y-%m-%d %H:%M")
    if seconds <= 0:
        return f"{formatted} · 已截止"
    days, remainder = divmod(seconds, 86400)
    hours = remainder // 3600
    if days:
        return f"{formatted} · 剩余 {days} 天 {hours} 小时"
    minutes = max(1, remainder // 60)
    return f"{formatted} · 剩余 {hours} 小时 {minutes % 60} 分"


def assignment_status(status: str | None) -> str:
    return {"published": "进行中", "closed": "已关闭", "draft": "草稿"}.get(status or "", status or "未知")


def submission_status(submitted: bool, is_late: bool | None = None) -> str:
    if not submitted:
        return "未提交"
    return "迟交" if is_late else "已按时提交"


def percentage(score: Any, maximum: Any) -> float | None:
    try:
        maximum_value = float(maximum)
        if maximum_value <= 0:
            return None
        return round(float(score) / maximum_value * 100, 2)
    except (TypeError, ValueError):
        return None


def can_submit(assignment: dict[str, Any]) -> tuple[bool, str]:
    status = assignment.get("status")
    if status != "published":
        return False, "该作业已关闭，不能继续提交。"
    deadline = parse_datetime(assignment.get("deadline"))
    if deadline and datetime.now(SHANGHAI) > deadline and not assignment.get("allow_late", False):
        return False, "已经超过截止时间，且该作业不允许迟交。"
    return True, ""
