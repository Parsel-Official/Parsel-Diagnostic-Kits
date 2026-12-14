#!/usr/bin/env python3
"""Rename the project branding and Python package from Barekat to Parsel.

Run from the repository root:
    python scripts/rename_project_to_parsel.py

The script edits UTF-8 text files and renames matching paths. Binary files,
Git metadata, virtual environments, and this migration script are excluded.
Review the resulting diff before committing.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache"}
SELF = Path(__file__).resolve()

# Longest / most specific forms first.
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


def replace_text(path: Path) -> bool:
    try:
        original = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return False
    updated = original
    for old, new in REPLACEMENTS:
        updated = updated.replace(old, new)
    if updated != original:
        path.write_text(updated, encoding="utf-8", newline="")
        return True
    return False


def main() -> None:
    changed_files = 0
    renamed_paths = 0
    files = []
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.is_file() and path.resolve() != SELF:
            files.append(path)

    # Rewrite contents before renaming paths so references remain discoverable.
    for path in files:
        changed_files += int(replace_text(path))

    # Rename deepest paths first; this handles the Python package directory.
    for path in sorted(files, key=lambda p: len(p.parts), reverse=True):
        if not path.exists():
            continue
        new_name = path.name
        for old, new in REPLACEMENTS:
            new_name = new_name.replace(old, new)
        if new_name != path.name:
            destination = path.with_name(new_name)
            if destination.exists():
                raise FileExistsError(f"Refusing to overwrite existing path: {destination}")
            path.rename(destination)
            renamed_paths += 1

    directories = [
        p for p in ROOT.rglob("*")
        if p.is_dir() and not any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts)
    ]
    for path in sorted(directories, key=lambda p: len(p.parts), reverse=True):
        if not path.exists():
            continue
        new_name = path.name
        for old, new in REPLACEMENTS:
            new_name = new_name.replace(old, new)
        if new_name != path.name:
            destination = path.with_name(new_name)
            if destination.exists():
                raise FileExistsError(f"Refusing to overwrite existing directory: {destination}")
            path.rename(destination)
            renamed_paths += 1

    print(f"Updated text files: {changed_files}")
    print(f"Renamed paths: {renamed_paths}")
    print("Next: review git diff, run tests, and update the GitHub repository name separately.")


if __name__ == "__main__":
    main()
