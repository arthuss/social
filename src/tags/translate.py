from __future__ import annotations

from deep_translator import GoogleTranslator
from ..logging_utils import get_logger

logger = get_logger(__name__)

def translate_to_english(text: str) -> str:
    """Translate text to English using Google Translate."""
    try:
        # Simple heuristic: if it's already mostly ASCII, skip translation to save time/requests
        if all(ord(c) < 128 for c in text.replace(" ", "").replace("#", "")):
            return text
            
        translator = GoogleTranslator(source='auto', target='en')
        translated = translator.translate(text)
        return translated if translated else text
    except Exception as exc:
        logger.warning("Translation failed for '%s': %s", text, exc)
        return text
