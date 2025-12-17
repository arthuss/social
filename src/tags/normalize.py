from __future__ import annotations

import re
import unicodedata


_whitespace = re.compile(r"\s+")
_non_word = re.compile(r"[^\w]+", re.UNICODE)


def normalize_tag(raw: str) -> str:
    """Normalize a raw trend keyword into a lowercase hyphenated slug."""

    text = raw.strip().lower().lstrip("#").replace("_", " ")
    if not text:
        return ""

    normalized = unicodedata.normalize("NFKD", text)
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    normalized = _whitespace.sub("-", normalized)
    normalized = _non_word.sub("-", normalized)
    normalized = normalized.strip("-_")
    normalized = re.sub(r"-+", "-", normalized)
    return normalized
