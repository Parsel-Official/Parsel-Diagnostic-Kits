#!/usr/bin/env python3
"""Apply the Parsel source and branding migration from the repository root."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
TEXT_SUFFIXES = {
    ".py", ".toml", ".md", ".yml", ".yaml", ".json", ".sh", ".ini", ".cfg",
    ".txt", ".html", ".css", ".js", ".ts", ".tsx", ".jsx", ".sql", ".env",
    ".example",
}
TEXT_NAMES = {"Dockerfile", "Makefile", ".env"}
SELF = Path(__file__).resolve()
REPLACEMENTS = (
    ("Barekat Diagnostic Kits", "Parsel Diagnostic Kits"),
    ("Barekat Diagnostic Kit", "Parsel Diagnostic Kit"),
    ("barekat-Diagnostic-Kits", "Parsel-Diagnostic-Kits"),
    ("barekat_diagnostics", "parsel_diagnostics"),
    ("barekat-diagnostics", "parsel-diagnostics"),
    ("Barekat", "Parsel"),
    ("BAREKAT", "PARSEL"),
    ("barekat", "parsel"),
)

# Preserve local service identities so existing Docker volumes and credentials
# continue to work after the branding/package migration.
PRESERVE = {
    ".env.example": (
        ("postgresql://parsel:parsel@localhost:5432/parsel_diagnostics",
         "postgresql://barekat:barekat@localhost:5432/barekat_diagnostics"),
        ("SECRET_KEY=dev-secret-change-me-parsel-diagnostics",
         "SECRET_KEY=dev-secret-change-me-barekat-diagnostics"),
        ("S3_ACCESS_KEY=parsel", "S3_ACCESS_KEY=barekat"),
        ("S3_SECRET_KEY=parselsecret", "S3_SECRET_KEY=barekatsecret"),
        ("S3_BUCKET=parsel-diagnostics", "S3_BUCKET=barekat-diagnostics"),
    ),
    "docker-compose.yml": (
        ("POSTGRES_USER: parsel", "POSTGRES_USER: barekat"),
        ("POSTGRES_PASSWORD: parsel", "POSTGRES_PASSWORD: barekat"),
        ("POSTGRES_DB: parsel_diagnostics", "POSTGRES_DB: barekat_diagnostics"),
        ("pg_isready -U parsel -d parsel_diagnostics",
         "pg_isready -U barekat -d barekat_diagnostics"),
        ("MINIO_ROOT_USER: parsel", "MINIO_ROOT_USER: barekat"),
        ("MINIO_ROOT_PASSWORD: parselsecret", "MINIO_ROOT_PASSWORD: barekatsecret"),
    ),
    "alembic.ini": (
        ("postgresql://parsel:parsel@localhost:5432/parsel_diagnostics",
         "postgresql://barekat:barekat@localhost:5432/barekat_diagnostics"),
    ),
    "config.py": (
        ("dev-secret-change-me-parsel-diagnostics", "dev-secret-change-me-barekat-diagnostics"),
        ("postgresql://parsel:parsel@localhost:5432/parsel_diagnostics",
         "postgresql://barekat:barekat@localhost:5432/barekat_diagnostics"),
        ('s3_access_key: str = "parsel"', 's3_access_key: str = "barekat"'),
        ('s3_secret_key: str = "parselsecret"', 's3_secret_key: str = "barekatsecret"'),
        ('s3_bucket: str = "parsel-diagnostics"', 's3_bucket: str = "barekat-diagnostics"'),
    ),
}


def ignored(path: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts)


def renamed_name(name: str) -> str:
    for old, new in REPLACEMENTS:
        name = name.replace(old, new)
    return name


def main() -> None:
    candidates = [
        p for p in ROOT.rglob("*")
        if p.is_file()
        and p.resolve() != SELF
        and not ignored(p)
        and (p.suffix.lower() in TEXT_SUFFIXES or p.name in TEXT_NAMES)
    ]
    changed_files = 0
    for path in candidates:
        # GitHub App tokens may not be allowed to push workflow-file changes.
        # Keep Actions definitions untouched; update ordinary project files only.
        if path.relative_to(ROOT).as_posix().startswith(".github/workflows/"):
            continue
        try:
            original = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        updated = original
        for old, new in REPLACEMENTS:
            updated = updated.replace(old, new)
        preserve_rules = PRESERVE.get(path.name, ())
        if path.name == "config.py":
            preserve_rules = PRESERVE["config.py"]
        for new, old in preserve_rules:
            updated = updated.replace(new, old)
        if updated != original:
            path.write_text(updated, encoding="utf-8", newline="")
            changed_files += 1

    renamed_paths = 0
    for path in sorted(candidates, key=lambda p: len(p.parts), reverse=True):
        if not path.exists():
            continue
        name = renamed_name(path.name)
        if name != path.name:
            target = path.with_name(name)
            if target.exists():
                raise FileExistsError(f"Refusing to overwrite: {target}")
            path.rename(target)
            renamed_paths += 1

    directories = [p for p in ROOT.rglob("*") if p.is_dir() and not ignored(p)]
    for path in sorted(directories, key=lambda p: len(p.parts), reverse=True):
        if not path.exists():
            continue
        name = renamed_name(path.name)
        if name != path.name:
            target = path.with_name(name)
            if target.exists():
                raise FileExistsError(f"Refusing to overwrite directory: {target}")
            path.rename(target)
            renamed_paths += 1

    print(f"Updated text files: {changed_files}")
    print(f"Renamed paths: {renamed_paths}")


if __name__ == "__main__":
    main()
