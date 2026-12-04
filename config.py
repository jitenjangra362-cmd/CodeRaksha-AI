import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic import SecretStr

PROJECT_ROOT = Path(__file__).resolve().parent

load_dotenv(PROJECT_ROOT / ".env")

class Settings:
    """Centralized application configuration."""

    def __init__(self):
        groq_api_key = os.getenv("GROQ_API_KEY")
        model_name = os.getenv("MODEL_NAME")

        if not groq_api_key:
            raise ValueError("GROQ_API_KEY is missing from .env")

        if not model_name:
            raise ValueError("MODEL_NAME is missing from .env")

        self.groq_api_key = SecretStr(groq_api_key)
        self.model_name = model_name

        langsmith_api_key = os.getenv("LANGSMITH_API_KEY")

        self.langsmith_api_key= (
            SecretStr(langsmith_api_key)
            if langsmith_api_key
            else None
        )

        self.langsmith_tracing = (
            os.getenv("LANGSMITH_TRACING", "false").lower() == "true"
        )

        self.langsmith_project = os.getenv("LANGSMITH_PROJECT", "CodeRaksha-AI")

        #Supabase config
        supabase_url = os.getenv("SUPABASE_URL")
        supabase_key = os.getenv("SUPABASE_KEY")

        self.supabase_url = os.getenv("SUPABASE_URL")
        service_role_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        self.supabase_service_role_key = SecretStr(service_role_key) if service_role_key else None
        #self.supabase_key = SecretStr(supabase_key) if supabase_key else None
settings = Settings()