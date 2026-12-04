import pytest
from pydantic import SecretStr

from config import Settings

def test_settings_load_successfully(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-oss-20b")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_PROJECT", "CodeRaksha-AI")

    config = Settings()

    assert config.model_name == "openai/gpt-oss-20b"
    assert isinstance(config.groq_api_key, SecretStr)
    assert config.groq_api_key.get_secret_value() == "test-groq-key"
    assert config.langsmith_tracing is True
    assert config.langsmith_project == "CodeRaksha-AI"

def test_missing_groq_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-oss-20b")

    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        Settings()


def test_missing_model_name(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)

    with pytest.raises(ValueError, match="MODEL_NAME"):
        Settings()


def test_langsmith_tracing_disabled(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-oss-20b")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")

    config = Settings()

    assert config.langsmith_tracing is False


def test_default_langsmith_project(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-oss-20b")
    monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)

    config = Settings()

    assert config.langsmith_project == "CodeRaksha-AI"


    