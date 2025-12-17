from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import BaseModel, Field

CONFIG_PATH = Path("config/settings.yaml")
DEFAULT_CONFIG_PATH = Path("config/settings.example.yaml")


class GoogleTrendsConfig(BaseModel):
    enabled: bool = True
    geo: str = "worldwide"
    language: str = "en-US"
    keyword_limit: int = 20


class Trends24Config(BaseModel):
    enabled: bool = True
    regions: List[str] = Field(default_factory=lambda: ["worldwide"])
    top_n: int = 3


class TrendSettings(BaseModel):
    refresh_minutes: int = 15
    google: GoogleTrendsConfig = GoogleTrendsConfig()
    trends24: Trends24Config = Trends24Config()
    max_tags: int = 50


class LLMConfig(BaseModel):
    enabled: bool = True
    host: str = "http://localhost:11434"
    model: str = "gpt-oss"
    timeout: int = 30


class MatchingConfig(BaseModel):
    llm: LLMConfig = LLMConfig()
    max_video_reuse_per_day: int = 3


class ScheduleConfig(BaseModel):
    post_interval_minutes: int = 30
    max_daily_posts: int = 48


class TikTokConfig(BaseModel):
    enabled: bool = True
    access_token: Optional[str] = None
    client_key: Optional[str] = None
    client_secret: Optional[str] = None


class APISettings(BaseModel):
    tiktok: TikTokConfig = TikTokConfig()


class PathsConfig(BaseModel):
    video_output: Path = Path("/TTS/local_tts/output")
    metadata_inventory: Path = Path("/TTS/local_tts/metadata_inventory.csv")
    upload_target: Path = Path("/mnt/readyfor_direct_upload") # Placeholder, needs correct mount path
    trends_cache: Path = Path("data/trends_cache.json")
    video_index: Path = Path("data/video_index.json")
    uploads_log: Path = Path("data/uploads_log.json")
    logs_dir: Path = Path("logs")


class AppSettings(BaseModel):
    paths: PathsConfig = PathsConfig()
    trends: TrendSettings = TrendSettings()
    matching: MatchingConfig = MatchingConfig()
    schedule: ScheduleConfig = ScheduleConfig()
    apis: APISettings = APISettings()

    def ensure_directories(self) -> None:
        self.paths.trends_cache.parent.mkdir(parents=True, exist_ok=True)
        self.paths.video_index.parent.mkdir(parents=True, exist_ok=True)
        self.paths.uploads_log.parent.mkdir(parents=True, exist_ok=True)
        self.paths.logs_dir.mkdir(parents=True, exist_ok=True)


def _load_yaml() -> dict:
    if CONFIG_PATH.exists():
        return yaml.safe_load(CONFIG_PATH.read_text()) or {}
    if DEFAULT_CONFIG_PATH.exists():
        return yaml.safe_load(DEFAULT_CONFIG_PATH.read_text()) or {}
    return {}


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    raw = _load_yaml()
    settings = AppSettings(**raw)
    settings.ensure_directories()
    return settings
