#!/usr/bin/env python3
"""Apply the Barekat -> Parsel source and branding migration.

Run from the repository root:
    python scripts/rename_project_to_parsel.py

This edits source, configuration, and documentation text only. It does not
rewrite CSV datasets, model binaries, archives, Git metadata, or virtualenvs.
Review the complete diff and run the test suite before committing.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
TEXT_SUFFIXES = {
    ".py", ".toml", ".md", ".yml", ".yaml", ".json", ".sh", ".ini", ".cfg",
    ".txt", ".html", ".css", ".js", ".ts", ".tsx", ".jsx", ".sql", ".env",
}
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
        and (p.suffix.lower() in TEXT_SUFFIXES or p.name == ".env")
    ]
    changed_files = 0
    for path in candidates:
        try:
            original = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        updated = original
        for old, new in REPLACEMENTS:
            updated = updated.replace(old, new)
        if updated != original:
            path.write_text(updated, encoding="utf-8", newline="")
            changed_files += 1

    renamed_paths = 0
    # Rename files only when they are in the explicitly supported text set.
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

    directories = [
        p for p in ROOT.rglob("*")
        if p.is_dir() and not ignored(p)
    ]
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
    print("Review git diff, run tests, then commit and push the migration.")


if __name__ == "__main__":
    main()
