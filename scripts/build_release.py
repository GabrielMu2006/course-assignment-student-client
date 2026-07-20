"""Build a shareable release archive without local credentials or caches."""

from __future__ import annotations

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INCLUDED_ROOT_FILES = {
    ".env.example",
    ".gitattributes",
    ".gitignore",
    "README.md",
    "VERSION",
    "api_client.py",
    "app.py",
    "config.py",
    "requirements-dev.txt",
    "requirements.txt",
    "start.bat",
    "start.command",
}
INCLUDED_DIRECTORIES = {".github", ".streamlit", "scripts", "tests", "utils", "views"}
EXCLUDED_PARTS = {".env", ".git", ".venv", ".pytest_cache", "__pycache__", "dist"}


def release_files(project_root: Path = PROJECT_ROOT) -> list[Path]:
    files: set[Path] = set()
    for name in INCLUDED_ROOT_FILES:
        path = project_root / name
        if not path.is_file():
            raise FileNotFoundError(f"Required release file is missing: {name}")
        files.add(path)

    for directory_name in INCLUDED_DIRECTORIES:
        directory = project_root / directory_name
        if not directory.is_dir():
            raise FileNotFoundError(f"Required release directory is missing: {directory_name}")
        for path in directory.rglob("*"):
            relative = path.relative_to(project_root)
            if not path.is_file() or any(part in EXCLUDED_PARTS for part in relative.parts):
                continue
            if path.suffix in {".pyc", ".pyo"}:
                continue
            files.add(path)

    return sorted(files, key=lambda path: path.relative_to(project_root).as_posix())


def build_release(project_root: Path = PROJECT_ROOT, output_dir: Path | None = None) -> Path:
    version = (project_root / "VERSION").read_text(encoding="utf-8").strip()
    if not version:
        raise ValueError("VERSION cannot be empty")
    package_name = f"course-assignment-student-client-{version}"
    destination = output_dir or project_root / "dist"
    destination.mkdir(parents=True, exist_ok=True)
    archive_path = destination / f"{package_name}.zip"

    files = release_files(project_root)
    with ZipFile(archive_path, mode="w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for source in files:
            relative = source.relative_to(project_root).as_posix()
            if relative == ".env" or relative.startswith((".venv/", ".git/", "dist/")):
                raise RuntimeError(f"Sensitive or local file reached release manifest: {relative}")
            info = ZipInfo(f"{package_name}/{relative}")
            info.compress_type = ZIP_DEFLATED
            info.external_attr = ((0o755 if relative == "start.command" else 0o644) & 0xFFFF) << 16
            archive.writestr(info, source.read_bytes())

    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    checksum_path = archive_path.with_suffix(".zip.sha256")
    checksum_path.write_text(f"{digest}  {archive_path.name}\n", encoding="utf-8")
    return archive_path


def main() -> None:
    archive_path = build_release()
    checksum_path = archive_path.with_suffix(".zip.sha256")
    print(f"Built: {archive_path}")
    print(f"Checksum: {checksum_path}")


if __name__ == "__main__":
    main()
