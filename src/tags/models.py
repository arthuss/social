from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from pydantic import BaseModel, Field, computed_field

from .normalize import normalize_tag


class TrendRecord(BaseModel):
    tag: str
    source: str
    score: float = 1.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @computed_field
    def normalized_tag(self) -> str:  # type: ignore[override]
        return normalize_tag(self.tag)


class RankedTrend(BaseModel):
    tag: str
    normalized_tag: str
    translated_tag: str | None = None
    score: float
    sources: List[str]
    last_seen: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TrendSnapshot(BaseModel):
    generated_at: datetime
    trends: List[RankedTrend]
