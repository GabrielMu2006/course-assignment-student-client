"""Application configuration loaded from the student's local .env file."""

from __future__ import annotations

import os
import re
import stat
import tempfile
import hashlib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv


class ConfigError(ValueError):
    """Raised when the local student configuration is missing or invalid."""


def _parse_bool(value: str, *, name: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off", ""}:
        return False
    raise ConfigError(f"{name} 必须是 true 或 false。")


@dataclass(frozen=True)
class AppConfig:
    api_base_url: str
    student_id: str
    student_secret: str
    request_timeout_seconds: int = 15
    enable_secret_change: bool = False
    env_path: Path = Path(".env")

    @classmethod
    def from_env(cls, env_path: str | Path | None = None) -> "AppConfig":
        resolved_path = Path(env_path or Path(__file__).resolve().parent / ".env").resolve()
        if not resolved_path.exists():
            raise ConfigError(
                f"未找到配置文件：{resolved_path.name}。请复制 .env.example 为 .env 后填写学号和密钥。"
            )

        # override=True is intentional: a changed .env must take effect after a rerun.
        load_dotenv(resolved_path, override=True)
        api_base_url = os.getenv("API_BASE_URL", "").strip().rstrip("/")
        student_id = os.getenv("STUDENT_ID", "").strip()
        student_secret = os.getenv("STUDENT_SECRET", "")
        timeout_raw = os.getenv("REQUEST_TIMEOUT_SECONDS", "15").strip()
        secret_change_raw = os.getenv("ENABLE_SECRET_CHANGE", "false")

        missing = [
            name
            for name, value in (
                ("API_BASE_URL", api_base_url),
                ("STUDENT_ID", student_id),
                ("STUDENT_SECRET", student_secret),
            )
            if not value
        ]
        if missing:
            raise ConfigError(f".env 缺少必填配置：{', '.join(missing)}。")

        parsed_url = urlparse(api_base_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ConfigError("API_BASE_URL 必须是完整的 http:// 或 https:// 地址。")
        if parsed_url.scheme != "https" and parsed_url.hostname not in {"localhost", "127.0.0.1"}:
            raise ConfigError("远程课程 API 必须使用 HTTPS。")
        if any(character.isspace() for character in student_id):
            raise ConfigError("STUDENT_ID 不能包含空白字符。")
        if "\n" in student_secret or "\r" in student_secret:
            raise ConfigError("STUDENT_SECRET 不能包含换行符。")

        try:
            request_timeout = int(timeout_raw)
        except ValueError as exc:
            raise ConfigError("REQUEST_TIMEOUT_SECONDS 必须是整数。") from exc
        if not 1 <= request_timeout <= 300:
            raise ConfigError("REQUEST_TIMEOUT_SECONDS 必须在 1 到 300 之间。")

        return cls(
            api_base_url=api_base_url,
            student_id=student_id,
            student_secret=student_secret,
            request_timeout_seconds=request_timeout,
            enable_secret_change=_parse_bool(secret_change_raw, name="ENABLE_SECRET_CHANGE"),
            env_path=resolved_path,
        )

    @property
    def fingerprint(self) -> tuple[str, str, str, bool, int]:
        """A non-secret identity used to decide whether a client can be reused."""
        return (
            self.api_base_url,
            self.student_id,
            hashlib.sha256(self.student_secret.encode("utf-8")).hexdigest(),
            self.enable_secret_change,
            self.request_timeout_seconds,
        )


def update_env_secret(env_path: Path, new_secret: str) -> None:
    """Atomically replace STUDENT_SECRET while preserving the rest of .env."""
    if not new_secret or "\n" in new_secret or "\r" in new_secret:
        raise ConfigError("新密钥不能为空或包含换行符。")

    original = env_path.read_text(encoding="utf-8")
    escaped = new_secret.replace("\\", "\\\\").replace('"', '\\"')
    replacement = f'STUDENT_SECRET="{escaped}"'
    pattern = re.compile(r"(?m)^\s*(?:export\s+)?STUDENT_SECRET\s*=.*$")
    if pattern.search(original):
        updated = pattern.sub(replacement, original, count=1)
    else:
        separator = "" if not original or original.endswith("\n") else "\n"
        updated = f"{original}{separator}{replacement}\n"

    mode = stat.S_IMODE(env_path.stat().st_mode)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=env_path.parent,
            prefix=f".{env_path.name}.",
            delete=False,
        ) as temporary:
            temporary.write(updated)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary_name = temporary.name
        os.chmod(temporary_name, mode or 0o600)
        os.replace(temporary_name, env_path)
    finally:
        if temporary_name and os.path.exists(temporary_name):
            os.unlink(temporary_name)
