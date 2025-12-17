from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, List

import httpx
from bs4 import BeautifulSoup
from pytrends.request import TrendReq

from ..config import AppSettings, get_settings
from ..logging_utils import get_logger
from .models import TrendRecord

logger = get_logger(__name__)


def fetch_all_trends(settings: AppSettings | None = None) -> List[TrendRecord]:
    settings = settings or get_settings()
    records: List[TrendRecord] = []
    if settings.trends.google.enabled:
        records.extend(_safe_fetch(fetch_google_trends, settings))
    if settings.trends.trends24.enabled:
        records.extend(_safe_fetch(fetch_trends24, settings))
    return records


def fetch_google_trends(settings: AppSettings) -> List[TrendRecord]:
    cfg = settings.trends.google
    now = datetime.now(timezone.utc)
    try:
        client = TrendReq(hl=cfg.language, tz=0, retries=2, backoff_factor=0.4)
        frame = client.trending_searches(pn=cfg.geo)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Google Trends fetch failed: %s", exc)
        return []

    keywords = frame[0].tolist() if not frame.empty else []
    records: List[TrendRecord] = []
    for rank, keyword in enumerate(keywords[: cfg.keyword_limit], start=1):
        score = max(cfg.keyword_limit - rank + 1, 1) / cfg.keyword_limit
        records.append(
            TrendRecord(
                tag=str(keyword),
                source="google_trends",
                score=score,
                timestamp=now,
                metadata={"rank": rank, "geo": cfg.geo},
            )
        )
    return records


def fetch_trends24(settings: AppSettings) -> List[TrendRecord]:
    cfg = settings.trends.trends24
    if not cfg.enabled:
        return []

    max_tags = settings.trends.max_tags or 50
    top_n = cfg.top_n or 0
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; SocialBot/1.0; +https://example.com/bot)",
    }
    records: List[TrendRecord] = []
    with httpx.Client(timeout=15, headers=headers) as client:
        for region_index, region in enumerate(cfg.regions):
            slug = region.strip("/")
            if slug.lower() in {"", "worldwide"}:
                url = "https://trends24.in/"
                region_key = "worldwide"
            else:
                url = f"https://trends24.in/{slug}/"
                region_key = slug

            try:
                response = client.get(url)
                response.raise_for_status()
            except httpx.HTTPError as exc:
                logger.warning("Trends24 fetch failed for %s: %s", region or "worldwide", exc)
                continue

            soup = BeautifulSoup(response.text, "html.parser")
            containers = [
                c
                for c in soup.select("div.list-container")
                if not any(cls.startswith("ad-container") for cls in c.get("class", []))
            ]
            if not containers:
                continue

            container = containers[0]
            column_index = 0
            title_el = container.select_one("h3.title")
            ts_raw = title_el.get("data-timestamp") if title_el else None
            snapshot_ts = None
            if ts_raw and ts_raw.isdigit():
                snapshot_ts = datetime.fromtimestamp(int(ts_raw), timezone.utc)

            for rank, li in enumerate(container.select("ol.trend-card__list li"), start=1):
                if top_n and rank > top_n:
                    break
                anchor = li.select_one("a.trend-link")
                if not anchor:
                    continue
                text = anchor.get_text(strip=True)
                if not text:
                    continue
                tweet_count_el = li.select_one("span.tweet-count")
                tweet_count = tweet_count_el.get("data-count") if tweet_count_el else None
                score = 1.0 / (rank + column_index + region_index + 1)
                records.append(
                    TrendRecord(
                        tag=text,
                        source=f"trends24:{region_key}",
                        score=score,
                        timestamp=snapshot_ts or datetime.now(timezone.utc),
                        metadata={
                            "rank": rank,
                            "region": region_key,
                            "snapshot_index": column_index,
                            "tweet_count": tweet_count,
                            "url": anchor.get("href"),
                        },
                    )
                )
                if len(records) >= max_tags:
                    return records
    return records


def _safe_fetch(func, settings: AppSettings) -> List[TrendRecord]:
    try:
        return func(settings)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Trend source %s crashed: %s", func.__name__, exc)
        return []
