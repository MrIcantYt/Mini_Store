import json
from enum import StrEnum
from functools import cache

from mini_store.config import Config

LOCS_DIR = Config.root / 'locs'


class LanguageEnum(StrEnum):
    RU = 'ru'
    EN = 'en'


DEFAULT_LANGUAGE: LanguageEnum = LanguageEnum.RU
_current_language: LanguageEnum = DEFAULT_LANGUAGE


def resolve_language(language: str | LanguageEnum) -> LanguageEnum:
    """Return a supported language, falling back to Russian for unknown values."""
    try:
        return LanguageEnum(language)
    except ValueError:
        return LanguageEnum(DEFAULT_LANGUAGE)


def set_language(language: str | LanguageEnum) -> LanguageEnum:
    """Set the language used by `get_text` when no explicit language is given."""
    global _current_language

    _current_language = resolve_language(language)
    return _current_language


def get_language() -> LanguageEnum:
    return _current_language


@cache
def load_locs(language: LanguageEnum) -> dict[str, str]:
    path = LOCS_DIR / f'{language}.json'
    with path.open(encoding='utf-8') as f:
        return json.load(f)


def tr(key: str, lang: LanguageEnum | str | None = None) -> str:
    language = _current_language if lang is None else resolve_language(lang)
    value = load_locs(language).get(key)

    if value is None and language is not DEFAULT_LANGUAGE:
        value = load_locs(DEFAULT_LANGUAGE).get(key)

    return value if value is not None else key
