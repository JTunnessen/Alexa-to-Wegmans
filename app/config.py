import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    GCP_PROJECT_ID: str
    CLOUD_RUN_SERVICE_URL: str

    ALEXA_SKILL_ID: str
    ALEXA_CLIENT_ID: str
    ALEXA_CLIENT_SECRET: str

    WEGMANS_API_KEY: str
    WEGMANS_STORE_ID: str
    WEGMANS_USERNAME: str
    WEGMANS_PASSWORD: str

    OPENCLAW_HOOK_TOKEN: str

    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_CHAT_ID: str

    VERIFY_SIGNATURE: bool = True
    VERIFY_TIMESTAMP: bool = True


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def _bool_env(key: str, default: bool = True) -> bool:
    val = os.environ.get(key)
    if val is None:
        return default
    return val.lower() not in ("false", "0", "no")


def load_settings() -> Settings:
    """
    Load configuration from environment variables.
    In production (Cloud Run), sensitive values are injected via Secret Manager
    and passed as env vars by the Cloud Run service configuration.
    In local development, values come from the .env file.
    """
    return Settings(
        GCP_PROJECT_ID=_env("GCP_PROJECT_ID"),
        CLOUD_RUN_SERVICE_URL=_env("CLOUD_RUN_SERVICE_URL"),

        ALEXA_SKILL_ID=_env("ALEXA_SKILL_ID"),
        ALEXA_CLIENT_ID=_env("ALEXA_CLIENT_ID"),
        ALEXA_CLIENT_SECRET=_env("ALEXA_CLIENT_SECRET"),

        WEGMANS_API_KEY=_env("WEGMANS_API_KEY"),
        WEGMANS_STORE_ID=_env("WEGMANS_STORE_ID", "59"),
        WEGMANS_USERNAME=_env("WEGMANS_USERNAME"),
        WEGMANS_PASSWORD=_env("WEGMANS_PASSWORD"),

        OPENCLAW_HOOK_TOKEN=_env("OPENCLAW_HOOK_TOKEN"),

        TELEGRAM_BOT_TOKEN=_env("TELEGRAM_BOT_TOKEN"),
        TELEGRAM_CHAT_ID=_env("TELEGRAM_CHAT_ID"),

        VERIFY_SIGNATURE=_bool_env("VERIFY_SIGNATURE", True),
        VERIFY_TIMESTAMP=_bool_env("VERIFY_TIMESTAMP", True),
    )
