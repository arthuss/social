from __future__ import annotations

from typing import Dict, List

from ..config import AppSettings, get_settings
from ..logging_utils import get_logger
from ..videos.matcher import VideoMatch
from .api_client import TikTokAPIError, TikTokClient

logger = get_logger(__name__)


class TikTokUploader:
    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or get_settings()
        self.client = TikTokClient(self.settings)

    def execute(self, match: VideoMatch, *, draft: bool = True) -> Dict:
        if not self.settings.apis.tiktok.enabled:
            logger.info("TikTok upload skipped for %s (API disabled)", match.video.id)
            return {"status": "skipped", "reason": "tiktok_disabled"}
        caption = self._build_caption(match)
        tags = self._build_tags(match)
        try:
            result = self.client.upload_video(video_path=match.video.path, caption=caption, tags=tags, draft=draft)
        except TikTokAPIError as exc:
            logger.error("Upload failed for %s: %s", match.video.path, exc)
            raise

        video_id = result.get("data", {}).get("video_id")
        if video_id and not draft:
            self.client.publish(video_id=video_id)
        logger.info("TikTok upload complete for %s", match.video.id)
        return result

    def _build_caption(self, match: VideoMatch) -> str:
        parts = [match.video.title.strip(), "", match.video.description.strip()]
        parts.append(f"#{match.trend.normalized_tag}")
        return "\n".join(part for part in parts if part)

    def _build_tags(self, match: VideoMatch) -> List[str]:
        tags = {match.trend.normalized_tag}
        tags.update(match.video.tags)
        return [f"#{tag}" if not tag.startswith("#") else tag for tag in list(tags)[:20]]
