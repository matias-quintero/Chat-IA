import pytest
from pydantic_settings import BaseSettings

from app.core.config import Settings, settings


def test_settings_has_required_fields():
    assert hasattr(settings, "sqlite_url")
    assert hasattr(settings, "pg_dsn")
    assert hasattr(settings, "openrouter_api_key")
    assert hasattr(settings, "allowed_origins")


def test_sqlite_url_default():
    s = Settings(_env_file=None)
    assert s.sqlite_url == "sqlite:///./app.db"


def test_pg_dsn_default_is_empty():
    s = Settings(_env_file=None)
    assert s.pg_dsn == ""


def test_openrouter_api_key_default_is_empty():
    s = Settings(_env_file=None)
    assert s.openrouter_api_key == ""


def test_origins_list_parses_single_origin():
    s = Settings(_env_file=None, allowed_origins="http://localhost:5173")
    assert s.origins_list == ["http://localhost:5173"]


def test_origins_list_parses_multiple_origins():
    s = Settings(_env_file=None, allowed_origins="http://localhost:5173,http://localhost:3000")
    assert s.origins_list == ["http://localhost:5173", "http://localhost:3000"]


def test_origins_list_strips_whitespace():
    s = Settings(_env_file=None, allowed_origins=" http://localhost:5173 , http://localhost:3000 ")
    assert s.origins_list == ["http://localhost:5173", "http://localhost:3000"]


def test_openrouter_model_default():
    s = Settings(_env_file=None)
    assert s.openrouter_model == "anthropic/claude-3-haiku"
