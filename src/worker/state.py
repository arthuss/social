from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field

from ..config import AppSettings, get_settings
from ..logging_utils import get_logger

logger = get_logger(__name__)


class UploadEntry(BaseModel):
    trend: str
    video_id: str
    video_path: str
    status: str
    planned_at: datetime
    executed_at: Optional[datetime] = None
    tiktok_video_id: Optional[str] = None
    error: Optional[str] = None


class UploadLog(BaseModel):
    entries: List[UploadEntry] = Field(default_factory=list)

    def add(self, entry: UploadEntry) -> None:
        self.entries.append(entry)

    def total_for_day(self, day: date) -> int:
        return sum(1 for entry in self.entries if entry.planned_at.date() == day)

    def video_usage_for_day(self, video_id: str, day: date) -> int:
        return sum(1 for entry in self.entries if entry.video_id == video_id and entry.planned_at.date() == day)


class UsageTracker:
    def __init__(self, log: UploadLog, settings: AppSettings) -> None:
        self.log = log
        self.settings = settings

    def can_schedule_more(self, day: date) -> bool:
        return self.log.total_for_day(day) < self.settings.schedule.max_daily_posts

    def video_allowed(self, video_id: str, day: date) -> bool:
        return self.log.video_usage_for_day(video_id, day) < self.settings.matching.max_video_reuse_per_day


def load_log(settings: AppSettings | None = None) -> UploadLog:
    settings = settings or get_settings()
    path = settings.paths.uploads_log
    if not path.exists():
        return UploadLog()
    try:
        raw = path.read_text(encoding="utf-8")
        return UploadLog.model_validate_json(raw)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to parse upload log: %s", exc)
        return UploadLog()


def persist_log(log: UploadLog, settings: AppSettings | None = None) -> None:
    settings = settings or get_settings()
    path = settings.paths.uploads_log
    path.write_text(log.model_dump_json(indent=2, exclude_none=True), encoding="utf-8")