from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from pydantic import BaseModel, Field, validator


class VideoMetadata(BaseModel):
    id: str
    path: Path
    title: str
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    topics: List[str] = Field(default_factory=list)
    style: List[str] = Field(default_factory=list)
    language: str = "de"
    rarity: Optional[str] = None
    rating: Optional[float] = None
    generated_at: Optional[datetime] = None
    extra: Dict[str, Any] = Field(default_factory=dict)

    @validator("tags", "topics", "style", pre=True)
    def _normalize(cls, value: Any) -> List[str]:  # noqa: D401
        items = value or []
        return [str(item).strip().lower() for item in items]

    @validator("id", pre=True)
    def _ensure_id(cls, value: str, values: Dict[str, Any]) -> str:  # noqa: D401
        if value:
            return str(value)
        path: Path = values.get("path")
        return path.stem if path else "unknown"

    @property
    def keywords(self) -> List[str]:
        base = set(self.tags) | set(self.topics) | set(self.style)
        text = f"{self.title} {self.description}".lower()
        base.update(word.strip("#.,!") for word in text.split())
        return [keyword for keyword in base if keyword]


class VideoIndex(BaseModel):
    generated_at: datetime
    videos: List[VideoMetadata]
