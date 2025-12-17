from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional

import httpx

from ..config import AppSettings, TikTokConfig, get_settings
from ..logging_utils import get_logger

logger = get_logger(__name__)


class TikTokAPIError(RuntimeError):
    pass


class TikTokClient:
    base_url = "https://open-api.tiktok.com"

    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or get_settings()
        self.config: TikTokConfig = self.settings.apis.tiktok

    def upload_video(self, *, video_path: Path, caption: str, tags: List[str], draft: bool = True) -> Dict:
        token = self._require_token()
        url = f"{self.base_url}/share/video/upload/"
        data = {
            "text": caption[:2000],
            "draft": "true" if draft else "false",
            "tags": ",".join(tags[:20]),
        }
        logger.info("Uploading %s to TikTok (draft=%s)", video_path, draft)
        with video_path.open("rb") as file_handle:
            files = {"video": (video_path.name, file_handle, "video/mp4")}
            with httpx.Client(timeout=60) as client:
                response = client.post(url, data=data, files=files, headers=self._auth_header(token))
        return self._handle_response(response)

    def publish(self, *, video_id: str, schedule_epoch: Optional[int] = None) -> Dict:
        token = self._require_token()
        url = f"{self.base_url}/share/video/publish/"
        data = {"video_id": video_id}
        if schedule_epoch:
            data["schedule_time"] = str(schedule_epoch)
        with httpx.Client(timeout=30) as client:
            response = client.post(url, data=data, headers=self._auth_header(token))
        return self._handle_response(response)

    def _auth_header(self, token: str) -> Dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def _handle_response(self, response: httpx.Response) -> Dict:
        if response.status_code >= 400:
            raise TikTokAPIError(f"TikTok API error {response.status_code}: {response.text[:200]}")
        payload = response.json()
        if payload.get("code") not in (None, 0):
            raise TikTokAPIError(str(payload))
        return payload

    def _require_token(self) -> str:
        token = self.config.access_token
        if not token:
            raise TikTokAPIError("Missing TikTok access token in config")
        return token
