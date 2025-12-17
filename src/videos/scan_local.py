from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set

from ..config import AppSettings, get_settings
from ..logging_utils import get_logger
from .metadata import VideoIndex, VideoMetadata

logger = get_logger(__name__)


def build_video_index(settings: AppSettings | None = None) -> VideoIndex:
    settings = settings or get_settings()
    root = settings.paths.video_output
    videos: Dict[str, VideoMetadata] = {}

    # 1. Load from CSV Inventory if available
    if hasattr(settings.paths, "metadata_inventory") and settings.paths.metadata_inventory.exists():
        try:
            with open(settings.paths.metadata_inventory, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    entry = _parse_csv_row(row)
                    if entry and entry.path.exists():
                        videos[entry.id] = entry
        except Exception as exc:
            logger.warning("Failed to read metadata inventory CSV: %s", exc)

    # 2. Load from JSON metadata files (legacy/fallback)
    metadata_files = list(root.rglob("*.json"))

    for meta_path in metadata_files:
        # Skip if already loaded from CSV
        if any(v.path.stem == meta_path.stem for v in videos.values()):
            continue
            
        entry = _parse_metadata(meta_path)
        if entry:
            videos[entry.id] = entry

    discovered_ids: Set[str] = set(videos.keys())
    for video_path in root.rglob("*.mp4"):
        vid_id = video_path.stem
        if vid_id in discovered_ids:
            continue
        videos[vid_id] = VideoMetadata(
            id=vid_id,
            path=video_path,
            title=video_path.stem,
            description="",
            tags=[],
            topics=[],
            style=[],
            generated_at=datetime.fromtimestamp(video_path.stat().st_mtime, tz=timezone.utc),
        )

    index = VideoIndex(
        generated_at=datetime.now(timezone.utc),
        videos=sorted(videos.values(), key=lambda v: v.generated_at or datetime.fromtimestamp(0, tz=timezone.utc), reverse=True),
    )
    _persist_index(index, settings.paths.video_index)
    logger.info("Indexed %s videos from %s", len(index.videos), root)
    return index


def load_video_index(settings: AppSettings | None = None) -> Optional[VideoIndex]:
    settings = settings or get_settings()
    path = settings.paths.video_index
    if not path.exists():
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        return VideoIndex.model_validate_json(raw)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load video index: %s", exc)
        return None


def _persist_index(index: VideoIndex, path: Path) -> None:
    path.write_text(index.model_dump_json(indent=2, exclude_none=True), encoding="utf-8")


def _parse_metadata(meta_path: Path) -> Optional[VideoMetadata]:
    try:
        payload = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Invalid metadata file %s: %s", meta_path, exc)
        return None

    if not isinstance(payload, dict):
        return None

    video_path = Path(payload.get("video_path") or meta_path.with_suffix(".mp4"))
    generated_at = _parse_datetime(payload.get("generated_at") or payload.get("timestamp"))

    known_fields = {"id", "video_path", "title", "description", "tags", "topics", "style", "language", "rarity", "rating", "generated_at", "timestamp"}
    extra = {k: v for k, v in payload.items() if k not in known_fields}

    return VideoMetadata(
        id=str(payload.get("id") or video_path.stem),
        path=video_path,
        title=str(payload.get("title") or video_path.stem),
        description=str(payload.get("description") or payload.get("desc") or ""),
        tags=payload.get("tags", []),
        topics=payload.get("topics", []),
        style=payload.get("style", []),
        language=payload.get("language", "de"),
        rarity=payload.get("rarity"),
        rating=payload.get("rating"),
        generated_at=generated_at,
        extra=extra,
    )


def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        sanitized = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(sanitized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def _parse_csv_row(row: Dict[str, str]) -> Optional[VideoMetadata]:
    # CSV columns: product_id,title,product_name,description,premium_tier,tier_trait,quality_score,motion_energy,visual_density,mood,tags,categories,ai_recommendation,ai_issues,ai_notes,ai_tier_adjusted,created_at,production_video,production_image,preview_video,preview_image,analysis_texture
    
    video_path_str = row.get("production_video")
    if not video_path_str:
        return None
        
    video_path = Path(video_path_str.strip())
    
    # Handle tags: pipe separated
    tags_raw = row.get("tags", "")
    tags = [t.strip() for t in tags_raw.split("|") if t.strip()]
    
    # Handle created_at
    created_at_str = row.get("created_at")
    created_at = _parse_datetime(created_at_str) or datetime.now(timezone.utc)
    
    vid_id = row.get("product_id") or video_path.stem
    
    return VideoMetadata(
        id=vid_id,
        path=video_path,
        title=row.get("title") or row.get("product_name") or vid_id,
        description=row.get("description", ""),
        tags=tags,
        topics=[row.get("categories", "")],
        style=[row.get("mood", "")],
        language="en", # Default to en or infer?
        rarity=row.get("premium_tier"),
        rating=float(row.get("quality_score", 0.0) or 0.0),
        generated_at=created_at,
        extra={k: v for k, v in row.items() if k not in {"product_id", "title", "description", "tags", "production_video"}}
    )
