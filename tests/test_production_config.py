"""Production configuration must reject development security defaults."""

import pytest
from pydantic import ValidationError

from parsel_diagnostics.core.config import Settings


def test_development_settings_keep_local_defaults():
    settings = Settings(_env_file=None)
    assert settings.app_env == "development"
    assert settings.auth_enabled is False


def test_production_settings_reject_insecure_defaults():
    with pytest.raises(ValidationError, match="Unsafe production configuration"):
        Settings(_env_file=None, app_env="production")


def test_production_settings_accept_explicit_hardened_values():
    settings = Settings(
        _env_file=None,
        app_env="production",
        auth_enabled=True,
        debug=False,
        pipeline_mode="production",
        secret_key="production-jwt-secret-value-at-least-32-chars",
        edge_bundle_secret="production-edge-secret-value-at-least-32-chars",
        database_url="postgresql://parsel:strong-password@db.internal:5432/parsel",
        s3_access_key="parsel-production",
        s3_secret_key="another-production-secret",
        redis_url="redis://:redis-password@redis.internal:6379/0",
        celery_broker_url="redis://:redis-password@redis.internal:6379/1",
        celery_result_backend="redis://:redis-password@redis.internal:6379/2",
    )
    assert settings.app_env == "production"
    assert settings.auth_enabled is True
    assert settings.pipeline_mode == "production"


def test_production_settings_reject_bundled_redis_password():
    with pytest.raises(ValidationError, match="Redis URLs must not use bundled development credentials"):
        Settings(
            _env_file=None,
            app_env="production",
            auth_enabled=True,
            debug=False,
            pipeline_mode="production",
            secret_key="production-jwt-secret-value-at-least-32-chars",
            edge_bundle_secret="production-edge-secret-value-at-least-32-chars",
            database_url="postgresql://parsel:strong-password@db.internal:5432/parsel",
            s3_access_key="parsel-production",
            s3_secret_key="another-production-secret",
            redis_url="redis://:barekatredis@redis.internal:6379/0",
            celery_broker_url="redis://:barekatredis@redis.internal:6379/1",
            celery_result_backend="redis://:barekatredis@redis.internal:6379/2",
        )
