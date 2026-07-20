from __future__ import annotations

import os
import stat

import pytest

from config import AppConfig, ConfigError, update_env_secret


def _write_env(path, *, secret="local-student-secret", extra=""):
    path.write_text(
        "\n".join(
            [
                "API_BASE_URL=https://example.test/api/v1",
                "STUDENT_ID=00123",
                f"STUDENT_SECRET={secret}",
                "REQUEST_TIMEOUT_SECONDS=20",
                "ENABLE_SECRET_CHANGE=false",
                extra,
            ]
        ),
        encoding="utf-8",
    )


def test_loads_complete_configuration(tmp_path):
    env_path = tmp_path / ".env"
    _write_env(env_path)

    config = AppConfig.from_env(env_path)

    assert config.api_base_url == "https://example.test/api/v1"
    assert config.student_id == "00123"
    assert config.student_secret == "local-student-secret"
    assert config.request_timeout_seconds == 20
    assert config.enable_secret_change is False
    assert "local-student-secret" not in repr(config.fingerprint)


def test_missing_env_is_actionable(tmp_path):
    with pytest.raises(ConfigError, match="未找到配置文件"):
        AppConfig.from_env(tmp_path / ".env")


def test_rejects_remote_http_url(tmp_path):
    env_path = tmp_path / ".env"
    _write_env(env_path)
    env_path.write_text(env_path.read_text().replace("https://", "http://"), encoding="utf-8")

    with pytest.raises(ConfigError, match="HTTPS"):
        AppConfig.from_env(env_path)


def test_update_secret_is_atomic_and_preserves_other_values(tmp_path):
    env_path = tmp_path / ".env"
    _write_env(env_path, extra="CUSTOM_VALUE=keep-me")
    os.chmod(env_path, 0o600)

    update_env_secret(env_path, 'new-very-long-"secret"')
    updated = env_path.read_text(encoding="utf-8")

    assert 'STUDENT_SECRET="new-very-long-\\"secret\\""' in updated
    assert "CUSTOM_VALUE=keep-me" in updated
    assert stat.S_IMODE(env_path.stat().st_mode) == 0o600
    assert AppConfig.from_env(env_path).student_secret == 'new-very-long-"secret"'
