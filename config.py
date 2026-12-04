import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from pydantic import SecretStr

PROJECT_ROOT = Path(__file__).resolve().parent

load_dotenv(PROJECT_ROOT / ".env")


def get_config_value(key: str, default=None):
    """Read from Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets.get(key)
        if value is not None:
            return value
    except Exception:
        pass

    return os.getenv(key, default)


class Settings:
    """Centralized application configuration."""

    def __init__(self):
        groq_api_key = get_config_value("GROQ_API_KEY")
        model_name = get_config_value("MODEL_NAME")

        if not groq_api_key:
            raise ValueError("GROQ_API_KEY is missing")

        if not model_name:
            raise ValueError("MODEL_NAME is missing")

        self.groq_api_key = SecretStr(str(groq_api_key))
        self.model_name = str(model_name)

        langsmith_api_key = get_config_value("LANGSMITH_API_KEY")

        self.langsmith_api_key = (
            SecretStr(str(langsmith_api_key))
            if langsmith_api_key
            else None
        )

        self.langsmith_tracing = str(get_config_value("LANGSMITH_TRACING", "false")).lower() == "true"

        print("LangSmith tracing:", os.getenv("LANGSMITH_TRACING"))
        print("LangSmith API key configured:", bool(os.getenv("LANGSMITH_API_KEY")))
        print("LangSmith project:", os.getenv("LANGSMITH_PROJECT"))

        self.langsmith_project = get_config_value(
            "LANGSMITH_PROJECT", "CodeRaksha-AI"
        )
        if self.langsmith_api_key:
            os.environ["LANGSMITH_API_KEY"] = self.langsmith_api_key.get_secret_value()

        os.environ["LANGSMITH_TRACING"] = str(self.langsmith_tracing).lower()
        os.environ["LANGSMITH_PROJECT"] = self.langsmith_project

        # Supabase configuration
        self.supabase_url = get_config_value("SUPABASE_URL")

        service_role_key = get_config_value("SUPABASE_SERVICE_ROLE_KEY")

        self.supabase_service_role_key = (
            SecretStr(str(service_role_key))
            if service_role_key
            else None
        )
        self.google_client_id = get_config_value("GOOGLE_CLIENT_ID")


settings = Settings()