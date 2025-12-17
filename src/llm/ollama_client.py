from __future__ import annotations

import json
import subprocess
from typing import Optional

from ..config import AppSettings, LLMConfig, get_settings
from ..logging_utils import get_logger

logger = get_logger(__name__)


class OllamaClient:
    def __init__(self, settings: AppSettings | None = None) -> None:
        self.settings = settings or get_settings()
        self.config: LLMConfig = self.settings.matching.llm

    def score_video_for_trend(self, *, trend: str, title: str, description: str, keywords: list[str]) -> float:
        if not self.config.enabled:
            return 0.0
        prompt = self._build_prompt(trend=trend, title=title, description=description, keywords=keywords)
        try:
            result = subprocess.run(
                ["ollama", "run", self.config.model],
                input=prompt.encode("utf-8"),
                capture_output=True,
                check=True,
                env={"OLLAMA_HOST": self.config.host},
                timeout=self.config.timeout,
            )
            score = self._parse_response(result.stdout.decode("utf-8"))
            return max(0.0, min(1.0, score))
        except (subprocess.SubprocessError, ValueError, json.JSONDecodeError, FileNotFoundError) as exc:
            logger.warning("Ollama scoring failed: %s", exc)
            return 0.0

    def _build_prompt(self, *, trend: str, title: str, description: str, keywords: list[str]) -> str:
        return (
            "You are a content strategist. Rate from 0 to 1 how well a video matches a trend. "
            "Respond with only the numeric score.\n"
            f"Trend: {trend}\n"
            f"Title: {title}\n"
            f"Description: {description[:600]}\n"
            f"Keywords: {', '.join(keywords[:40])}\n"
        )

    def _parse_response(self, text: str) -> float:
        stripped = text.strip()
        try:
            return float(stripped.splitlines()[-1])
        except ValueError:
            data = json.loads(stripped)
            return float(data.get("score"))


def get_ollama(settings: AppSettings | None = None) -> OllamaClient:
    return OllamaClient(settings=settings)
