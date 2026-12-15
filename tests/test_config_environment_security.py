"""Security invariants for non-development application environments."""

import pytest

from parsel_diagnostics.core.config import Settings


def test_staging_rejects_disabled_authentication():
    with pytest.raises(ValueError, match="AUTH_ENABLED must be true"):
        Settings(app_env="staging", auth_enabled=False)


def test_staging_accepts_explicit_authentication_and_non_default_credentials():
    settings = Settings(
        app_env="staging",
        auth_enabled=True,
        legacy_diagnostic_api_enabled=False,
        legacy_dss_api_enabled=False,
        debug=False,
        secret_key="staging-secret-key-that-is-unique-and-long",
        edge_bundle_secret="staging-edge-bundle-secret-that-is-unique",
        database_url="postgresql://parsel_user:unique-db-password@db.internal:5432/parsel",
        s3_access_key="parsel-staging",
        s3_secret_key="unique-s3-secret",
        redis_url="redis://:unique-redis-password@redis.internal:6379/0",
        celery_broker_url="redis://:unique-redis-password@redis.internal:6379/1",
        celery_result_backend="redis://:unique-redis-password@redis.internal:6379/2",
        pipeline_mode="simulated",
    )

    assert settings.app_env == "staging"
    assert settings.auth_enabled is True
    assert settings.pipeline_mode == "simulated"


def test_development_keeps_local_authentication_bypass_available():
    settings = Settings(app_env="development", auth_enabled=False)

    assert settings.auth_enabled is False


def test_staging_rejects_legacy_diagnosis_api():
    with pytest.raises(ValueError, match="LEGACY_DIAGNOSTIC_API_ENABLED must be false"):
        Settings(
            app_env="staging",
            auth_enabled=True,
            secret_key="staging-secret-key-that-is-unique-and-long",
            edge_bundle_secret="staging-edge-bundle-secret-that-is-unique",
            database_url="postgresql://parsel_user:unique-db-password@db.internal:5432/parsel",
            s3_access_key="parsel-staging",
            s3_secret_key="unique-s3-secret",
            redis_url="redis://:unique-redis-password@redis.internal:6379/0",
            celery_broker_url="redis://:unique-redis-password@redis.internal:6379/1",
            celery_result_backend="redis://:unique-redis-password@redis.internal:6379/2",
        )

 
def test_staging_rejects_legacy_dss_api():
    with pytest.raises(ValueError, match="LEGACY_DSS_API_ENABLED must be false"):
        Settings(
            app_env="staging",
            auth_enabled=True,
            legacy_diagnostic_api_enabled=False,
            secret_key="staging-secret-key-that-is-unique-and-long",
            edge_bundle_secret="staging-edge-bundle-secret-that-is-unique",
            database_url="postgresql://parsel_user:unique-db-password@db.internal:5432/parsel",
            s3_access_key="parsel-staging",
            s3_secret_key="unique-s3-secret",
            redis_url="redis://:unique-redis-password@redis.internal:6379/0",
            celery_broker_url="redis://:unique-redis-password@redis.internal:6379/1",
            celery_result_backend="redis://:unique-redis-password@redis.internal:6379/2",
        )
