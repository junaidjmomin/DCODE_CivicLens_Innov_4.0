"""Focused configuration regressions; no database, providers or chain activity."""

import importlib
import socket

import pytest


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for name in (
        "DATABASE_URL", "JWT_SECRET_KEY", "PRIVATE_KEY", "SEPOLIA_RPC_URL",
        "OPENAI_API_KEY", "GEMINI_API_KEY", "GROQ_API_KEY", "HUGGINGFACE_API_KEY",
        "PINATA_API_KEY", "PINATA_SECRET_KEY", "DEBUG",
    ):
        monkeypatch.delenv(name, raising=False)

    def no_network(*args, **kwargs):
        raise AssertionError("Network access is forbidden in configuration tests")

    monkeypatch.setattr(socket.socket, "connect", no_network)


def test_defaults_are_local_and_unconfigured():
    from app.core.config import Settings

    settings = Settings(_env_file=None)
    assert settings.is_sqlite
    assert settings.async_database_url == "sqlite+aiosqlite:///./civiclens_fallback.db"
    assert settings.sepolia_rpc_url == "http://127.0.0.1:8545"
    for name in (
        "jwt_secret_key", "private_key", "openai_api_key", "gemini_api_key",
        "groq_api_key", "huggingface_api_key", "pinata_api_key", "pinata_secret_key",
        "issue_lifecycle_contract", "fund_release_contract", "audit_registry_contract",
    ):
        assert getattr(settings, name) == "", name


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_postgresql_url_normalization(scheme):
    from app.core.config import Settings

    settings = Settings(database_url=f"{scheme}://localhost/civic?sslmode=require", _env_file=None)
    assert settings.is_postgresql
    assert settings.async_database_url == "postgresql+asyncpg://localhost/civic"


def test_origin_configuration():
    from app.core.config import Settings

    settings = Settings(allowed_origins_str="http://localhost:3000, http://localhost:5173", _env_file=None)
    assert settings.allowed_origins == ["http://localhost:3000", "http://localhost:5173"]


@pytest.mark.parametrize("operation", ["create", "decode"])
def test_authentication_rejects_empty_signing_key(monkeypatch, operation):
    from fastapi import HTTPException

    security = importlib.import_module("app.core.security")
    monkeypatch.setattr(security.settings, "jwt_secret_key", "")
    with pytest.raises(HTTPException) as error:
        if operation == "create":
            security.create_access_token({"sub": "local-test"})
        else:
            security.decode_access_token("not-a-credential")
    assert error.value.status_code == 503
