from __future__ import annotations

import shutil
import time
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from ..config import AppSettings, get_settings
from ..logging_utils import get_logger
from ..tags.rank_trends import load_snapshot, refresh_and_cache_trends
from ..videos.matcher import VideoMatch, VideoMatcher
from ..videos.scan_local import build_video_index, load_video_index
from ..tiktok.uploader import TikTokUploader, TikTokAPIError
from ..tags.models import RankedTrend, TrendSnapshot
from .state import UploadEntry, UsageTracker, load_log, persist_log

logger = get_logger(__name__)


class WorkerLoop:
    def __init__(self, *, settings: AppSettings | None = None, dry_run: bool = True) -> None:
        self.settings = settings or get_settings()
        if not self.settings.apis.tiktok.enabled and not dry_run:
            logger.info("TikTok API disabled in settings; forcing dry-run mode")
        self.dry_run = dry_run or not self.settings.apis.tiktok.enabled
        self.matcher = VideoMatcher(self.settings)
        self.uploader = TikTokUploader(self.settings)
        self.log = load_log(self.settings)
        self.usage = UsageTracker(self.log, self.settings)

    def run_once(self) -> bool:
        today = datetime.now(timezone.utc).date()
        if not self.usage.can_schedule_more(today):
            logger.info("Daily post limit reached for %s", today)
            return False

        snapshot = self._ensure_snapshot()
        index = load_video_index(self.settings) or build_video_index(self.settings)
        logger.info("Loaded %s videos for matching", len(index.videos))

        for trend in snapshot.trends:
            matches = self.matcher.score_trend(trend, index.videos, top_n=5)
            candidate = self._pick_candidate(matches, today)
            if not candidate:
                continue
            return self._process_candidate(candidate)

        logger.info("No suitable video found for any trend")
        return False

    def run_forever(self) -> None:
        interval = timedelta(minutes=self.settings.schedule.post_interval_minutes).total_seconds()
        while True:
            start = datetime.now(timezone.utc)
            try:
                self.run_once()
            except Exception as exc:  # noqa: BLE001
                logger.exception("Worker iteration failed: %s", exc)
            elapsed = datetime.now(timezone.utc) - start
            sleep_for = max(0.0, interval - elapsed.total_seconds())
            logger.info("Sleeping %.0f seconds until next slot", sleep_for)
            time.sleep(sleep_for)

    def _ensure_snapshot(self) -> TrendSnapshot:
        snapshot = load_snapshot(self.settings.paths.trends_cache)
        if snapshot and not self._snapshot_stale(snapshot):
            return snapshot
        logger.info("Refreshing trend snapshot")
        return refresh_and_cache_trends(self.settings)

    def _snapshot_stale(self, snapshot: TrendSnapshot) -> bool:
        age = datetime.now(timezone.utc) - snapshot.generated_at
        return age > timedelta(minutes=self.settings.trends.refresh_minutes)

    def _pick_candidate(self, matches: list[VideoMatch], day: date) -> Optional[VideoMatch]:
        for match in matches:
            if self.usage.video_allowed(match.video.id, day):
                return match
        return None

    def _process_candidate(self, match: VideoMatch) -> bool:
        now = datetime.now(timezone.utc)
        entry = UploadEntry(
            trend=match.trend.tag,
            video_id=match.video.id,
            video_path=str(match.video.path),
            status="planned" if self.dry_run else "pending",
            planned_at=now,
        )

        if self.dry_run:
            logger.info("Dry-run: would upload %s for #%s", match.video.id, match.trend.normalized_tag)
            self.log.add(entry)
            persist_log(self.log, self.settings)
            return True

import subprocess

# ...existing code...

        # Copy to upload target instead of TikTok API
        target_dir = self.settings.paths.upload_target
        if target_dir and str(target_dir) != ".":
            mount_cmd = ["sudo", "mount", "-t", "drvfs", r"\\384_AI\Users\Public\Documents\readyfor_direct_upload", str(target_dir)]
            umount_cmd = ["sudo", "umount", str(target_dir)]
            mounted_by_us = False

            try:
                # 1. Check if mounted, if not mount
                if not target_dir.exists() or not any(target_dir.iterdir()): # Simple check, might need better mount check
                     # Create dir if not exists
                    target_dir.mkdir(parents=True, exist_ok=True)
                    logger.info("Mounting upload share...")
                    subprocess.run(mount_cmd, check=True, capture_output=True)
                    mounted_by_us = True

                dest_path = target_dir / f"{match.trend.normalized_tag}_{match.video.path.name}"
                logger.info("Copying video to %s", dest_path)
                shutil.copy2(match.video.path, dest_path)
                
                entry.status = "uploaded" 
                entry.executed_at = datetime.now(timezone.utc)
                entry.metadata = {"destination": str(dest_path)}
                
            except Exception as exc:
                entry.status = "error"
                entry.error = str(exc)
                logger.error("Failed to copy %s to upload target: %s", match.video.id, exc)
            finally:
                if mounted_by_us:
                    logger.info("Unmounting upload share...")
                    try:
                        subprocess.run(umount_cmd, check=True, capture_output=True)
                    except subprocess.CalledProcessError as exc:
                        logger.warning("Failed to unmount: %s", exc)
        else:
            # Fallback to API if no target dir (or keep existing logic if you prefer)
            # For now, assuming we ONLY want to copy to folder as per request
            logger.warning("No upload_target configured, skipping copy.")
            entry.status = "skipped"

        self.log.add(entry)
        persist_log(self.log, self.settings)
        return entry.status == "uploaded"

        # try:
        #     payload = self.uploader.execute(match, draft=False)
        #     entry.status = "uploaded"
        #     entry.executed_at = datetime.now(timezone.utc)
        #     entry.tiktok_video_id = payload.get("data", {}).get("video_id")
        # except TikTokAPIError as exc:
        #     entry.status = "error"
        #     entry.error = str(exc)
        #     logger.error("Failed to upload %s: %s", match.video.id, exc)
        # finally:
        #     self.log.add(entry)
        #     persist_log(self.log, self.settings)
        # return entry.status == "uploaded"
