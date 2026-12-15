"""Language detection service using langdetect (offline, zero-cost)."""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {"vi", "en", "zh"}
DEFAULT_LANGUAGE = "vi"

# Human-readable names for logging / system prompts
LANGUAGE_NAMES = {
    "vi": "Vietnamese",
    "en": "English",
    "zh": "Chinese",
}


def detect_language(text: str) -> str:
    """Detect the language of the given text.

    Returns an ISO 639-1 code from SUPPORTED_LANGUAGES, or DEFAULT_LANGUAGE
    when detection fails or the detected language is not supported.
    """
    if not text or len(text.strip()) < 3:
        return DEFAULT_LANGUAGE

    try:
        from langdetect import detect, LangDetectException  # type: ignore

        lang = detect(text)

        # langdetect uses zh-cn / zh-tw — normalise to "zh"
        if lang and lang.startswith("zh"):
            lang = "zh"

        if lang in SUPPORTED_LANGUAGES:
            return lang

    except Exception as exc:  # noqa: BLE001
        logger.debug("Language detection failed: %s", exc)

    return DEFAULT_LANGUAGE


def get_language_instruction(lang_code: str) -> str:
    """Return a system-prompt instruction for the detected language."""
    lang_name = LANGUAGE_NAMES.get(lang_code, "the same language as the customer")
    return (
        f"IMPORTANT: You MUST respond in {lang_name} only. "
        f"The customer's language has been detected as: {lang_code}. "
        "Do NOT switch languages unless explicitly asked."
    )


def build_language_context(text: str, stored_lang: Optional[str] = None) -> tuple[str, str]:
    """Detect language and build the prompt instruction.

    Returns (lang_code, instruction_string).
    If a stored_lang is provided (from the Conversation model) and valid,
    reuse it to avoid re-detecting on every message in the same session.
    """
    if stored_lang and stored_lang in SUPPORTED_LANGUAGES:
        return stored_lang, get_language_instruction(stored_lang)

    lang = detect_language(text)
    return lang, get_language_instruction(lang)
