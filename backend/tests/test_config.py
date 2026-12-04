import pytest

from app import create_app
from app.config import get_config


def test_unknown_app_env_fails(monkeypatch):
    monkeypatch.setenv("APP_ENV", "prod")
    with pytest.raises(ValueError):
        get_config()


def test_production_requires_secure_jwt_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    for value in (None, "", "change-me"):
        if value is None:
            monkeypatch.delenv("JWT_SECRET", raising=False)
        else:
            monkeypatch.setenv("JWT_SECRET", value)
        with pytest.raises(RuntimeError):
            create_app()


def test_production_with_secret_ok(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET", "a-long-random-secret")
    app = create_app()
    assert app.config["JWT_SECRET"] == "a-long-random-secret"
    assert not app.config["DEBUG"]


def test_dev_default_secret(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    app = create_app()
    assert app.config["DEBUG"]
    assert app.config["JWT_SECRET"]


def test_testing_config_is_isolated_from_app_env(monkeypatch, app):
    monkeypatch.setenv("APP_ENV", "bogus")
    assert app.config["TESTING"]
    assert not app.config["DEBUG"]
