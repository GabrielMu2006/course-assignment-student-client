from __future__ import annotations

from datetime import datetime, timedelta, timezone
from io import BytesIO

import pytest
import requests
import responses

from api_client import ApiError, CourseApiClient
from config import AppConfig


BASE_URL = "https://example.test/api/v1"


def make_config(*, secret_change=False):
    return AppConfig(
        api_base_url=BASE_URL,
        student_id="00123",
        student_secret="private-student-secret",
        enable_secret_change=secret_change,
    )


def authenticated_client(*, secret_change=False):
    client = CourseApiClient(make_config(secret_change=secret_change))
    client.access_token = "memory-token"
    client.token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    client.user = {"role": "student", "identifier": "00123", "name": "测试学生"}
    return client


def upload(name, content, content_type):
    value = BytesIO(content)
    value.name = name
    value.type = content_type
    return value


@responses.activate
def test_login_uses_student_id_and_secret_but_stores_token_in_memory():
    responses.post(
        f"{BASE_URL}/auth/login",
        json={
            "access_token": "issued-token",
            "token_type": "bearer",
            "expires_in": 3600,
            "user": {"role": "student", "identifier": "00123", "name": "测试学生"},
        },
    )
    client = CourseApiClient(make_config())

    client.login()

    assert client.access_token == "issued-token"
    assert client.is_authenticated
    assert responses.calls[0].request.body == b'{"identifier": "00123", "secret": "private-student-secret"}'


@responses.activate
def test_authenticated_requests_include_bearer_token():
    responses.get(f"{BASE_URL}/students/me", json={"student_id": "00123", "name": "测试学生"})
    client = authenticated_client()

    profile = client.get_profile()

    assert profile["student_id"] == "00123"
    assert responses.calls[0].request.headers["Authorization"] == "Bearer memory-token"


@responses.activate
def test_401_reauthenticates_only_once_then_retries_original_request():
    client = authenticated_client()
    responses.get(
        f"{BASE_URL}/students/me",
        status=401,
        json={"error": {"code": "TOKEN_EXPIRED", "message": "expired", "details": None}},
    )
    responses.post(
        f"{BASE_URL}/auth/login",
        json={
            "access_token": "fresh-token",
            "expires_in": 3600,
            "user": {"role": "student", "identifier": "00123", "name": "测试学生"},
        },
    )
    responses.get(f"{BASE_URL}/students/me", json={"student_id": "00123", "name": "测试学生"})

    profile = client.get_profile()

    assert profile["student_id"] == "00123"
    assert len(responses.calls) == 3
    assert responses.calls[2].request.headers["Authorization"] == "Bearer fresh-token"


@responses.activate
def test_submission_uses_exact_llm_chat_log_multipart_name():
    client = authenticated_client()
    responses.post(
        f"{BASE_URL}/assignments/7/submissions",
        status=201,
        json={"id": 9, "version": 2, "submitted_at": "2026-07-20T12:00:00+08:00"},
    )

    client.submit_assignment(
        7,
        "answer",
        upload("homework.py", b"print('ok')", "text/x-python"),
        upload("LLM_chat_log.md", b"# Chat", "text/markdown"),
    )

    body = responses.calls[0].request.body
    assert b'name="file"' in body
    assert b'name="LLM_chat_log"' in body
    assert b"LLM_chat_log.md" in body


@responses.activate
def test_download_sanitizes_server_filename():
    client = authenticated_client()
    responses.get(
        f"{BASE_URL}/submissions/4/file",
        body=b"content",
        headers={
            "Content-Type": "text/plain; charset=utf-8",
            "Content-Disposition": 'attachment; filename="../../answer.txt"',
        },
    )

    downloaded = client.download_submission_file(4)

    assert downloaded.filename == "answer.txt"
    assert downloaded.content == b"content"
    assert downloaded.content_type == "text/plain"


@responses.activate
def test_structured_server_error_becomes_api_error():
    client = authenticated_client()
    responses.get(
        f"{BASE_URL}/grades",
        status=403,
        json={"error": {"code": "FORBIDDEN", "message": "无权访问", "details": None}},
    )

    with pytest.raises(ApiError) as captured:
        client.list_grades()

    assert captured.value.status_code == 403
    assert captured.value.code == "FORBIDDEN"
    assert str(captured.value) == "无权访问"


@responses.activate
def test_timeout_has_safe_message_without_secret():
    responses.post(f"{BASE_URL}/auth/login", body=requests.Timeout("socket timed out"))
    client = CourseApiClient(make_config())

    with pytest.raises(ApiError) as captured:
        client.login()

    assert captured.value.code == "NETWORK_TIMEOUT"
    assert "private-student-secret" not in str(captured.value)


def test_secret_change_is_disabled_by_default():
    client = authenticated_client(secret_change=False)

    with pytest.raises(ApiError, match="未启用"):
        client.change_secret("old-secret", "new-very-long-secret")


@responses.activate
def test_secret_change_calls_official_endpoint_only_when_enabled():
    client = authenticated_client(secret_change=True)
    responses.put(f"{BASE_URL}/auth/secret", status=204)

    client.change_secret("private-student-secret", "new-very-long-secret")

    assert len(responses.calls) == 1
    assert responses.calls[0].request.body == b'{"current_secret": "private-student-secret", "new_secret": "new-very-long-secret"}'


@responses.activate
def test_unavailable_gateway_gets_friendly_message():
    client = authenticated_client()
    responses.get(f"{BASE_URL}/assignments", status=530, body="tunnel unavailable")

    with pytest.raises(ApiError) as captured:
        client.list_assignments()

    assert captured.value.status_code == 530
    assert "暂时不可用" in captured.value.message
