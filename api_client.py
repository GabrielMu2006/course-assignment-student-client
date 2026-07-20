"""HTTP client for the teaching management service API v1.1."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import requests

from config import AppConfig
from utils.validation import validate_submission


@dataclass
class ApiError(RuntimeError):
    status_code: int
    code: str
    message: str
    details: Any = None

    def __str__(self) -> str:
        return self.message


@dataclass(frozen=True)
class DownloadedFile:
    filename: str
    content: bytes
    content_type: str


class CourseApiClient:
    def __init__(self, config: AppConfig, session: requests.Session | None = None):
        self.config = config
        self.session = session or requests.Session()
        self.access_token: str | None = None
        self.token_expires_at: datetime | None = None
        self.user: dict[str, Any] | None = None

    @property
    def is_authenticated(self) -> bool:
        if not self.access_token or not self.token_expires_at:
            return False
        return datetime.now(timezone.utc) < self.token_expires_at - timedelta(seconds=30)

    def clear_auth(self) -> None:
        self.access_token = None
        self.token_expires_at = None
        self.user = None

    def login(self) -> dict[str, Any]:
        response = self._request(
            "POST",
            "/auth/login",
            authenticated=False,
            retry_auth=False,
            json={"identifier": self.config.student_id, "secret": self.config.student_secret},
        )
        payload = self._json(response, expected_type=dict)
        token = payload.get("access_token")
        if not isinstance(token, str) or not token:
            raise ApiError(0, "INVALID_RESPONSE", "服务器登录响应缺少 access_token。")
        try:
            expires_in = max(1, int(payload.get("expires_in", 86400)))
        except (TypeError, ValueError) as exc:
            raise ApiError(0, "INVALID_RESPONSE", "服务器返回了无效的 Token 有效期。") from exc
        user = payload.get("user")
        if not isinstance(user, dict):
            user = {"role": "student", "identifier": self.config.student_id, "name": self.config.student_id}
        if user.get("role") not in {None, "student"}:
            raise ApiError(403, "FORBIDDEN", "当前凭据不是学生账号，不能进入学生端。")
        self.access_token = token
        self.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        self.user = user
        return payload

    def get_current_user(self) -> dict[str, Any]:
        return self._get_json("/auth/me", dict)

    def change_secret(self, current_secret: str, new_secret: str) -> None:
        if not self.config.enable_secret_change:
            raise ApiError(403, "FEATURE_DISABLED", "当前客户端未启用修改密钥功能。")
        self._request(
            "PUT",
            "/auth/secret",
            json={"current_secret": current_secret, "new_secret": new_secret},
        )

    def get_profile(self) -> dict[str, Any]:
        return self._get_json("/students/me", dict)

    def list_assignments(self) -> list[dict[str, Any]]:
        return self._get_json("/assignments", list)

    def get_assignment(self, assignment_id: int) -> dict[str, Any]:
        return self._get_json(f"/assignments/{assignment_id}", dict)

    def submit_assignment(
        self,
        assignment_id: int,
        text: str | None = None,
        file: Any = None,
        llm_chat_log: Any = None,
    ) -> dict[str, Any]:
        assignment_part, chat_part = validate_submission(text, file, llm_chat_log)
        files: dict[str, tuple[str, bytes, str]] = {}
        if assignment_part:
            files["file"] = (
                assignment_part.filename,
                assignment_part.content,
                assignment_part.content_type,
            )
        if chat_part:
            files["LLM_chat_log"] = (
                chat_part.filename,
                chat_part.content,
                "text/markdown",
            )
        response = self._request(
            "POST",
            f"/assignments/{assignment_id}/submissions",
            data={"text": text or ""},
            files=files,
            timeout=60,
        )
        return self._json(response, expected_type=dict)

    def list_submissions(self, assignment_id: int) -> list[dict[str, Any]]:
        return self._get_json(f"/assignments/{assignment_id}/submissions", list)

    def get_latest_submission(self, assignment_id: int) -> dict[str, Any]:
        return self._get_json(f"/assignments/{assignment_id}/submissions/latest", dict)

    def download_submission_file(self, submission_id: int) -> DownloadedFile:
        return self._download(f"/submissions/{submission_id}/file", f"submission-{submission_id}")

    def download_llm_chat_log(self, submission_id: int) -> DownloadedFile:
        return self._download(
            f"/submissions/{submission_id}/llm-chat-log",
            f"submission-{submission_id}-LLM-chat-log.md",
        )

    def list_grades(self) -> list[dict[str, Any]]:
        return self._get_json("/grades", list)

    def get_student_summary(self) -> dict[str, Any]:
        return self._get_json("/students/me/summary", dict)

    def _get_json(self, path: str, expected_type: type) -> Any:
        response = self._request("GET", path)
        return self._json(response, expected_type=expected_type)

    def _download(self, path: str, fallback_name: str) -> DownloadedFile:
        response = self._request("GET", path)
        filename = _download_filename(response.headers.get("Content-Disposition"), fallback_name)
        return DownloadedFile(
            filename=filename,
            content=response.content,
            content_type=response.headers.get("Content-Type", "application/octet-stream").split(";", 1)[0],
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        authenticated: bool = True,
        retry_auth: bool = True,
        timeout: int | None = None,
        **kwargs: Any,
    ) -> requests.Response:
        if authenticated and not self.is_authenticated:
            self.login()

        headers = dict(kwargs.pop("headers", {}) or {})
        headers.setdefault("Accept", "application/json")
        if authenticated and self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        try:
            response = self.session.request(
                method,
                f"{self.config.api_base_url}{path}",
                headers=headers,
                timeout=timeout or self.config.request_timeout_seconds,
                **kwargs,
            )
        except requests.Timeout as exc:
            raise ApiError(0, "NETWORK_TIMEOUT", "连接课程服务器超时，请稍后重试。") from exc
        except requests.exceptions.SSLError as exc:
            raise ApiError(0, "TLS_ERROR", "无法验证课程服务器的 HTTPS 证书。") from exc
        except requests.ConnectionError as exc:
            raise ApiError(0, "SERVICE_UNAVAILABLE", "无法连接课程服务器，请检查网络或服务器状态。") from exc
        except requests.RequestException as exc:
            raise ApiError(0, "NETWORK_ERROR", "调用课程服务器时发生网络错误。") from exc

        if response.status_code == 401 and authenticated and retry_auth:
            self.clear_auth()
            self.login()
            return self._request(
                method,
                path,
                authenticated=True,
                retry_auth=False,
                timeout=timeout,
                headers=kwargs.pop("headers", None),
                **kwargs,
            )
        if not response.ok:
            raise _api_error_from_response(response)
        return response

    @staticmethod
    def _json(response: requests.Response, *, expected_type: type) -> Any:
        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError(0, "INVALID_RESPONSE", "服务器返回了无法解析的数据。") from exc
        if not isinstance(payload, expected_type):
            raise ApiError(0, "INVALID_RESPONSE", "服务器返回的数据结构与 API 规范不一致。")
        return payload


def _api_error_from_response(response: requests.Response) -> ApiError:
    code = f"HTTP_{response.status_code}"
    message = f"课程服务器返回错误（HTTP {response.status_code}）。"
    details: Any = None
    try:
        payload = response.json()
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        if isinstance(error, dict):
            code = str(error.get("code") or code)
            message = str(error.get("message") or message)
            details = error.get("details")
    except ValueError:
        if response.status_code in {502, 503, 504, 530}:
            message = "课程服务器暂时不可用，请稍后重试。"
    return ApiError(response.status_code, code, message, details)


def _download_filename(content_disposition: str | None, fallback: str) -> str:
    candidate = fallback
    if content_disposition:
        extended = re.search(r"filename\*=UTF-8''([^;]+)", content_disposition, flags=re.IGNORECASE)
        quoted = re.search(r'filename="([^"]+)"', content_disposition, flags=re.IGNORECASE)
        plain = re.search(r"filename=([^;]+)", content_disposition, flags=re.IGNORECASE)
        if extended:
            candidate = unquote(extended.group(1))
        elif quoted:
            candidate = quoted.group(1)
        elif plain:
            candidate = plain.group(1).strip().strip('"')
    candidate = Path(candidate.replace("\\", "/")).name
    candidate = "".join(character for character in candidate if character.isprintable() and character not in "\0/\\")
    return candidate or fallback
