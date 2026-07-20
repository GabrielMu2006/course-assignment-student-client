"""Client-side validation for submission uploads."""

from __future__ import annotations

import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any


MAX_FILE_SIZE = 20 * 1024 * 1024
ALLOWED_ASSIGNMENT_EXTENSIONS = {".txt", ".py", ".ipynb", ".pdf", ".zip"}


class SubmissionValidationError(ValueError):
    pass


@dataclass(frozen=True)
class UploadPart:
    filename: str
    content: bytes
    content_type: str


def upload_to_part(upload: Any, *, default_content_type: str) -> UploadPart:
    raw_name = getattr(upload, "name", "upload")
    filename = Path(str(raw_name)).name or "upload"
    content_type = getattr(upload, "type", None) or mimetypes.guess_type(filename)[0] or default_content_type
    if hasattr(upload, "getvalue"):
        content = upload.getvalue()
    else:
        original_position = upload.tell() if hasattr(upload, "tell") else None
        content = upload.read()
        if original_position is not None and hasattr(upload, "seek"):
            upload.seek(original_position)
    if isinstance(content, str):
        content = content.encode("utf-8")
    return UploadPart(filename=filename, content=bytes(content), content_type=content_type)


def validate_submission(text: str | None, file: Any = None, llm_chat_log: Any = None) -> tuple[UploadPart | None, UploadPart | None]:
    normalized_text = (text or "").strip()
    if not normalized_text and file is None:
        if llm_chat_log is not None:
            raise SubmissionValidationError("AI 聊天记录不能单独作为作业提交。")
        raise SubmissionValidationError("请填写作业文本或选择一个作业文件。")

    assignment_part = upload_to_part(file, default_content_type="application/octet-stream") if file is not None else None
    chat_part = upload_to_part(llm_chat_log, default_content_type="text/markdown") if llm_chat_log is not None else None

    if assignment_part:
        extension = Path(assignment_part.filename).suffix.lower()
        if extension not in ALLOWED_ASSIGNMENT_EXTENSIONS:
            allowed = "、".join(sorted(ALLOWED_ASSIGNMENT_EXTENSIONS))
            raise SubmissionValidationError(f"作业文件类型不允许。可用类型：{allowed}。")
        if len(assignment_part.content) > MAX_FILE_SIZE:
            raise SubmissionValidationError("作业文件超过 20 MB。")

    if chat_part:
        if Path(chat_part.filename).suffix.lower() != ".md":
            raise SubmissionValidationError("AI 聊天记录必须是 .md 文件。")
        if len(chat_part.content) > MAX_FILE_SIZE:
            raise SubmissionValidationError("AI 聊天记录超过 20 MB。")

    return assignment_part, chat_part
