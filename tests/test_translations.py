import json
from collections.abc import Iterator
from pathlib import Path

import pytest

import mini_store.translations as translations_module
from mini_store.translations import (
    LanguageEnum,
    get_language,
    load_locs,
    set_language,
    tr,
)

RU_WELCOME = 'Добро пожаловать в "{store_name}"'
EN_WELCOME = 'Welcome to "{store_name}"'


@pytest.fixture
def isolated_locs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Point `load_locs` at an empty directory and reset its cache."""
    monkeypatch.setattr(translations_module, 'LOCS_DIR', tmp_path)
    load_locs.cache_clear()
    yield tmp_path
    load_locs.cache_clear()


class TestLanguageEnum:
    def test_values(self) -> None:
        assert LanguageEnum.RU == 'ru'
        assert LanguageEnum.EN == 'en'

    def test_contains_only_supported_languages(self) -> None:
        assert {language.value for language in LanguageEnum} == {'ru', 'en'}


class TestLoadLocs:
    def test_loads_russian(self) -> None:
        locs = load_locs(LanguageEnum.RU)

        assert isinstance(locs, dict)
        assert locs['welcome'] == RU_WELCOME

    def test_loads_english(self) -> None:
        assert load_locs(LanguageEnum.EN)['welcome'] == EN_WELCOME

    def test_caches_each_language_separately(self) -> None:
        russian = load_locs(LanguageEnum.RU)
        english = load_locs(LanguageEnum.EN)

        assert load_locs(LanguageEnum.RU) is russian
        assert load_locs(LanguageEnum.EN) is english
        assert russian is not english

    def test_reads_utf8(self, isolated_locs: Path) -> None:
        path = isolated_locs / 'ru.json'
        path.write_text(json.dumps({'welcome': RU_WELCOME}, ensure_ascii=False), encoding='utf-8')

        assert load_locs('ru') == {'welcome': RU_WELCOME}

    def test_unknown_language_raises(self, isolated_locs: Path) -> None:
        with pytest.raises(FileNotFoundError):
            load_locs('de')


class TestGetText:
    def test_defaults_to_russian(self) -> None:
        assert tr('welcome') == RU_WELCOME

    def test_explicit_language(self) -> None:
        assert tr('welcome', LanguageEnum.EN) == EN_WELCOME

    @pytest.mark.parametrize('language', list(LanguageEnum))
    def test_returns_value_for_existing_key(self, language: LanguageEnum) -> None:
        locs = load_locs(language)

        for key, value in locs.items():
            assert tr(key, language) == value

    def test_missing_key_returns_key(self) -> None:
        assert tr('__missing_key__') == '__missing_key__'

    def test_missing_key_in_english_returns_key(self) -> None:
        assert tr('__missing_key__', LanguageEnum.EN) == '__missing_key__'

    def test_missing_english_key_falls_back_to_russian(self, isolated_locs: Path) -> None:
        (isolated_locs / 'ru.json').write_text(
            json.dumps({'only_ru': 'Только по-русски'}, ensure_ascii=False),
            encoding='utf-8',
        )
        (isolated_locs / 'en.json').write_text('{}', encoding='utf-8')

        assert tr('only_ru', LanguageEnum.EN) == 'Только по-русски'


class TestCurrentLanguage:
    def test_defaults_to_russian(self) -> None:
        assert get_language() is LanguageEnum.RU

    def test_set_language_changes_default_lookup(self) -> None:
        set_language(LanguageEnum.EN)

        assert get_language() is LanguageEnum.EN
        assert tr('welcome') == EN_WELCOME

    def test_set_language_accepts_string(self) -> None:
        assert set_language('en') is LanguageEnum.EN
        assert tr('welcome') == EN_WELCOME

    def test_unknown_language_falls_back_to_russian(self) -> None:
        assert set_language('de') is LanguageEnum.RU
        assert tr('welcome') == RU_WELCOME

    def test_explicit_language_overrides_current(self) -> None:
        set_language(LanguageEnum.RU)

        assert tr('welcome', LanguageEnum.EN) == EN_WELCOME
        assert tr('welcome') == RU_WELCOME


class TestLocalizationFiles:
    def test_languages_have_same_keys(self) -> None:
        assert load_locs(LanguageEnum.RU).keys() == load_locs(LanguageEnum.EN).keys()

    def test_no_empty_translations(self) -> None:
        for language in LanguageEnum:
            for key, value in load_locs(language).items():
                assert value.strip(), f'empty translation for {language.value!r}: {key!r}'
