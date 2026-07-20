from __future__ import annotations

from io import BytesIO

import pytest

from utils.validation import MAX_FILE_SIZE, SubmissionValidationError, validate_submission


def upload(name: str, content: bytes, content_type: str = "application/octet-stream"):
    value = BytesIO(content)
    value.name = name
    value.type = content_type
    return value


def test_text_only_submission_is_valid():
    assignment, chat = validate_submission("answer")
    assert assignment is None
    assert chat is None


def test_chat_log_cannot_be_submitted_alone():
    with pytest.raises(SubmissionValidationError, match="不能单独"):
        validate_submission("", llm_chat_log=upload("chat.md", b"hello"))


def test_rejects_unknown_assignment_extension():
    with pytest.raises(SubmissionValidationError, match="类型不允许"):
        validate_submission("", file=upload("program.exe", b"x"))


def test_rejects_non_markdown_chat_log():
    with pytest.raises(SubmissionValidationError, match="必须是 .md"):
        validate_submission("answer", llm_chat_log=upload("chat.txt", b"hello"))


def test_rejects_file_larger_than_twenty_megabytes():
    with pytest.raises(SubmissionValidationError, match="超过 20 MB"):
        validate_submission("", file=upload("large.zip", b"x" * (MAX_FILE_SIZE + 1)))
