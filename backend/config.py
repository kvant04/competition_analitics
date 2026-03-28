"""
Конфигурация приложения
"""
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Каталог с backend/frontend (в PyInstaller — _MEIPASS)
_default_root = Path(__file__).resolve().parent.parent
BUNDLE_ROOT = Path(
    os.environ.get("COMPETITOR_MONITOR_BUNDLE_ROOT", _default_root)
)
# .env, history.json рядом с .exe в сборке; в разработке = корень репозитория
DATA_DIR = Path(os.environ.get("COMPETITOR_MONITOR_DATA_DIR", BUNDLE_ROOT))
PROJECT_ROOT = BUNDLE_ROOT

_env_file = DATA_DIR / ".env"
load_dotenv(_env_file)


class Settings(BaseSettings):
    """Настройки приложения"""

    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_vision_model: str = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    history_file: str = "history.json"
    max_history_items: int = 10

    parser_timeout: int = 10
    parser_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    parser_use_selenium: bool = True
    selenium_headless: bool = True
    selenium_page_load_timeout: int = 30
    competitor_urls: str = ""
    parse_batch_concurrency: int = 2

    model_config = SettingsConfigDict(
        env_file=str(_env_file),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def history_path(self) -> Path:
        p = Path(self.history_file)
        return p if p.is_absolute() else DATA_DIR / p

    @property
    def frontend_dir(self) -> Path:
        return BUNDLE_ROOT / "frontend"

    @property
    def competitor_url_list(self) -> List[str]:
        if not (self.competitor_urls or "").strip():
            return []
        parts = [
            u.strip()
            for u in self.competitor_urls.split(",")
            if u.strip()
        ]
        out = []
        for u in parts:
            if not u.startswith(("http://", "https://")):
                u = "https://" + u
            out.append(u)
        return out


settings = Settings()
