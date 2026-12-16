from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str
    data_go_kr_api_key: str
    openfda_api_key: str | None
    bronze_dir: Path
    raw_dir: Path
    http_timeout: float = 30.0
    http_max_retries: int = 4
    wap_max_drop_ratio: float = 0.15
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    return Settings(
        database_url=os.environ["DATABASE_URL"],
        data_go_kr_api_key=unquote(raw_key) if raw_key else "",
        openfda_api_key=os.environ.get("OPENFDA_API_KEY", "").strip() or None,
        bronze_dir=Path(
            os.environ.get("YAK_BRONZE_DIR", PROJECT_ROOT / "data" / "bronze")
        ),
        raw_dir=Path(os.environ.get("YAK_RAW_DIR", PROJECT_ROOT / "data" / "raw")),
        gemini_api_key=(
            os.environ.get("GEMINI_API_KEY", "").strip()
            or os.environ.get("GOOGLE_API_KEY", "").strip()
            or None
        ),
        gemini_model=(os.environ.get("GEMINI_MODEL", "").strip() or "gemini-2.5-flash"),
    )
