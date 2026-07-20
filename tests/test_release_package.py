from __future__ import annotations

from zipfile import ZipFile

from scripts.build_release import PROJECT_ROOT, build_release


def test_release_archive_contains_public_files_and_excludes_secrets(tmp_path):
    archive_path = build_release(PROJECT_ROOT, tmp_path)

    assert archive_path.exists()
    assert archive_path.with_suffix(".zip.sha256").exists()
    with ZipFile(archive_path) as archive:
        names = archive.namelist()

    assert any(name.endswith("/README.md") for name in names)
    assert any(name.endswith("/.env.example") for name in names)
    assert any(name.endswith("/requirements.txt") for name in names)
    assert not any(name.endswith("/.env") for name in names)
    assert not any("/.venv/" in name for name in names)
    assert not any("/__pycache__/" in name for name in names)
