import pytest

from app.config import load_settings


def test_load_valid_configuration(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-password")
    monkeypatch.setenv("POSTGRES_DB", "test_database")
    monkeypatch.setenv("MATCH_THRESHOLD", "0.65")
    monkeypatch.setenv("APP_ENV", "testing")

    settings = load_settings()

    assert settings.postgres_password == "test-password"
    assert settings.postgres_db == "test_database"
    assert settings.match_threshold == 0.65
    assert settings.environment == "testing"


def test_missing_database_password(monkeypatch):
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)

    with pytest.raises(ValueError, match="POSTGRES_PASSWORD"):
        load_settings()


def test_invalid_matching_threshold(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-password")
    monkeypatch.setenv("MATCH_THRESHOLD", "1.5")

    with pytest.raises(ValueError, match="MATCH_THRESHOLD"):
        load_settings()


def test_environment_variables_override_defaults(monkeypatch):
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-password")
    monkeypatch.setenv("POSTGRES_HOST", "test-host")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("POSTGRES_DB", "custom_database")
    monkeypatch.setenv("MATCH_THRESHOLD", "0.75")

    settings = load_settings()

    assert settings.postgres_host == "test-host"
    assert settings.postgres_port == 5433
    assert settings.postgres_db == "custom_database"
    assert settings.match_threshold == 0.75
