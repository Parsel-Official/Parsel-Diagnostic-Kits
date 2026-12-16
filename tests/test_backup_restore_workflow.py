"""Regression checks for PostgreSQL backup and restore tooling."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_backup_script_creates_restricted_custom_format_dump_and_checksum():
  script = (ROOT / "scripts/backup_postgres.sh").read_text(encoding="utf-8")
  assert "pg_dump" in script
  assert "--format=custom" in script
  assert "chmod 600" in script
  assert "sha256sum" in script


def test_restore_script_is_explicit_and_non_destructive_to_source_database():
  script = (ROOT / "scripts/restore_postgres.sh").read_text(encoding="utf-8")
  assert 'CONFIRM_RESTORE:-' in script
  assert '!= "YES"' in script
  assert "sha256sum -c" in script
  assert 'RESTORE_DATABASE' in script
  assert 'RESTORE_DATABASE" == "$SOURCE_DATABASE"' in script
  assert "pg_restore" in script


def test_infrastructure_ci_performs_a_real_postgres_restore_drill():
  script = (ROOT / "scripts/verify_postgres_backup_restore.sh").read_text(encoding="utf-8")
  workflow = (ROOT / ".github/workflows/infrastructure-integration.yml").read_text(encoding="utf-8")
  assert "pg_dump" in script and "pg_restore" in script
  assert "alembic_version" in script
  assert "SOURCE_TABLES" in script and "RESTORE_TABLES" in script
  assert "bash scripts/verify_postgres_backup_restore.sh" in workflow
