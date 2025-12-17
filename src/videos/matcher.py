from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence

from ..config import AppSettings, get_settings
from ..logging_utils import get_logger
from ..tags.models import RankedTrend
from ..tags.normalize import normalize_tag
from ..llm.ollama_client import OllamaClient, get_ollama
from .metadata import VideoMetadata

logger = get_logger(__name__)


@dataclass
class VideoMatch:
    trend: RankedTrend
    video: VideoMetadata
    overlap_score: float
    semantic_score: float
    final_score: float


class VideoMatcher:
    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or get_settings()
        self.ollama: OllamaClient | None = get_ollama(self.settings) if self.settings.matching.llm.enabled else None

    def score_trend(self, trend: RankedTrend, videos: Sequence[VideoMetadata], top_n: int = 5) -> List[VideoMatch]:
        prelim: List[tuple[float, VideoMetadata]] = []
        for video in videos:
            overlap = self._overlap_score(trend, video)
            if overlap <= 0:
                continue
            prelim.append((overlap, video))

        prelim.sort(key=lambda item: item[0], reverse=True)
        selected = prelim[: max(top_n * 2, 1)]

        matches: List[VideoMatch] = []
        for overlap, video in selected:
            semantic = self._semantic_score(trend, video)
            final = (overlap * 0.6) + (semantic * 0.4)
            matches.append(
                VideoMatch(
                    trend=trend,
                    video=video,
                    overlap_score=overlap,
                    semantic_score=semantic,
                    final_score=final,
                )
            )

        matches.sort(key=lambda match: match.final_score, reverse=True)
        return matches[:top_n]

    def _overlap_score(self, trend: RankedTrend, video: VideoMetadata) -> float:
        keywords = set(video.keywords)
        normalized_trend = normalize_tag(trend.tag)
        normalized_translated = normalize_tag(trend.translated_tag) if trend.translated_tag else None
        
        if not keywords:
            return 0.0

        hits = 0
        for keyword in keywords:
            if not keyword:
                continue
            if normalized_trend in keyword or keyword in normalized_trend:
                hits += 1
            elif normalized_translated and (normalized_translated in keyword or keyword in normalized_translated):
                hits += 1

        text = f"{video.title} {video.description}".lower()
        if normalized_trend in text:
            hits += 1
        elif normalized_translated and normalized_translated in text:
            hits += 1

        return hits / min(len(keywords), 25)

    def _semantic_score(self, trend: RankedTrend, video: VideoMetadata) -> float:
        if not self.ollama:
            return 0.0
        
        trend_text = trend.tag
        if trend.translated_tag:
            trend_text = f"{trend.tag} ({trend.translated_tag})"
            
        return self.ollama.score_video_for_trend(
            trend=trend_text,
            title=video.title,
            description=video.description,
            keywords=video.keywords,
        )
