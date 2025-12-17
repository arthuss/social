from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Set

from ..config import AppSettings, get_settings
from ..logging_utils import get_logger
from .fetch_trends import fetch_all_trends
from .models import RankedTrend, TrendRecord, TrendSnapshot
from .normalize import normalize_tag
from .translate import translate_to_english

logger = get_logger(__name__)


def refresh_and_cache_trends(settings: AppSettings | None = None) -> TrendSnapshot:
    settings = settings or get_settings()
    records = fetch_all_trends(settings)
    ranked = rank_trends(records, max_items=settings.trends.max_tags)
    snapshot = TrendSnapshot(generated_at=datetime.now(timezone.utc), trends=ranked)
    persist_snapshot(snapshot, settings.paths.trends_cache)
    logger.info("Cached %s ranked trends", len(snapshot.trends))
    return snapshot


def rank_trends(records: Iterable[TrendRecord], max_items: int = 50) -> List[RankedTrend]:
    aggregates: Dict[str, Dict[str, object]] = {}
    sources: Dict[str, Set[str]] = defaultdict(set)

    for record in records:
        normalized = record.normalized_tag or normalize_tag(record.tag)
        if not normalized:
            continue
        entry = aggregates.get(normalized)
        if entry is None:
            aggregates[normalized] = {
                "tag": record.tag,
                "normalized": normalized,
                "score": record.score,
                "last_seen": record.timestamp,
                "metadata": {record.source: record.metadata},
            }
        else:
            entry["score"] = float(entry["score"]) + record.score
            entry["last_seen"] = max(entry["last_seen"], record.timestamp)
            metadata = entry["metadata"]
            if isinstance(metadata, dict):
                metadata[record.source] = record.metadata
        sources[normalized].add(record.source)

    ranked = sorted(aggregates.values(), key=lambda item: item["score"], reverse=True)
    results: List[RankedTrend] = []
    for item in ranked[:max_items]:
        tag_text = str(item["tag"])
        translated = translate_to_english(tag_text)
        results.append(
            RankedTrend(
                tag=tag_text,
                normalized_tag=str(item["normalized"]),
                translated_tag=translated if translated != tag_text else None,
                score=float(item["score"]),
                sources=sorted(sources[item["normalized"]]),
                last_seen=item["last_seen"],
                metadata=item["metadata"],
            )
        )
    return results


def persist_snapshot(snapshot: TrendSnapshot, path: Path) -> None:
    path.write_text(snapshot.model_dump_json(indent=2, exclude_none=True), encoding="utf-8")


def load_snapshot(path: Path | None = None) -> TrendSnapshot | None:
    target = path or get_settings().paths.trends_cache
    if not target.exists():
        return None
    try:
        raw = target.read_text(encoding="utf-8")
        data = TrendSnapshot.model_validate_json(raw)
        return data
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load trend snapshot: %s", exc)
        return None
