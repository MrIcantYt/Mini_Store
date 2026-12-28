from __future__ import annotations

from collections.abc import Iterator

import pytest

from mini_store import keyboard
from mini_store import sections
from mini_store.models import GameContext, Player
from mini_store.secret_shop import open_secret_shop


@pytest.fixture(autouse=True)
def no_clear(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr('mini_store.secret_shop.cls', lambda: None)
    monkeypatch.setattr(sections, 'cls', lambda: None)


class TestRebirthAndAchievements:
    def test_rebirth_resets_progress_but_keeps_permanent_items_and_rewards_tokens(
        self, player: Player
    ) -> None:
        player.balance = 100_000
        player.lvl = 5
        player.xp = 25
        player.balance_multiplier = 3
        player.xp_multiplier = 2
        player.promo_used = True
        player.lucky_amulet = True
        player.secret_items.append('wealth_ring')
        player.bank_deposit = 500
        player.bank_turns = 2

        assert player.perform_rebirth()
        assert player.rebirths == 1
        assert player.tokens == 50
        assert player.balance == 0
        assert (
            player.lvl, player.xp, player.balance_multiplier, player.xp_multiplier
        ) == (1, 0, 1, 1)
        assert not player.promo_used and not player.lucky_amulet
        assert player.bank_deposit == player.bank_turns == 0
        assert player.secret_items == ['wealth_ring']
        assert 'first_rebirth' in player.achievements
        assert player.permanent_coin_bonus >= 0.02

    def test_rebirth_rejected_when_requirements_not_met(self, player: Player) -> None:
        assert player.rebirth_requirement == (100_000, 5)
        assert not player.can_rebirth
        assert not player.perform_rebirth()
        assert player.rebirths == player.tokens == 0

    def test_rebirth_limit_and_title_selection(self, player: Player) -> None:
        player.rebirths = 10
        assert player.rebirth_requirement is None
        assert not player.can_rebirth
        assert player.select_title(None)
        assert not player.select_title('locked')
        player.achievements.append('rich')
        assert player.unlocked_titles == ('rich',)
        assert player.select_title('rich')
        assert player.selected_title == 'rich'

    def test_all_achievement_conditions_unlock_once(self, player: Player) -> None:
        player.rebirths = 10
        player.lvl = 100
        player.balance = 999_999_999
        player.mining_lvl = 10
        player.secret_items.append('stranger_key')
        player.achievements.clear()
        game_ids = (
            'guess_number', 'rock_paper_scissors', 'slots',
            'blackjack', 'roulette', 'craps',
        )
        for game_id in game_ids:
            player.game_wins[game_id] = 5
        player.game_wins['guess_number'] = 10
        unlocked = player.check_achievements()
        assert len(unlocked) == 12
        assert set(unlocked) == set(player.achievements)
        assert player.check_achievements() == []
        assert player.permanent_coin_bonus == 0.30
        assert player.permanent_xp_bonus == 0.28

    def test_secret_items_apply_permanent_bonuses(self, player: Player) -> None:
        player.secret_items.extend(('wealth_ring', 'wise_feather'))
        player.add_coins(100)
        assert player.balance == 110
        player.add_xp(10)
        assert player.xp == 11


class TestSecretShop:
    def test_shop_is_locked_before_first_rebirth(self, ctx: GameContext) -> None:
        open_secret_shop(ctx)
        assert ctx.player.tokens == 0

    def test_purchase_consumes_tokens_and_persists_item(
        self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import mini_store.secret_shop as module
        ctx.player.rebirths = 1
        ctx.player.tokens = 100
        choices: Iterator[str | None] = iter(('wealth_ring', None))
        monkeypatch.setattr(module, 'ask_option', lambda *a, **k: next(choices))
        monkeypatch.setattr(module, 'ask_confirmation', lambda *a, **k: True)
        monkeypatch.setattr('builtins.input', lambda *_: '')
        open_secret_shop(ctx)
        assert ctx.player.tokens == 50
        assert ctx.player.has_secret_item('wealth_ring')

    def test_insufficient_tokens_and_duplicate_purchase(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        import mini_store.secret_shop as module
        ctx.player.rebirths = 1
        choices: Iterator[str | None] = iter(('luck_crystal', 'wealth_ring', None))
        monkeypatch.setattr(module, 'ask_option', lambda *a, **k: next(choices))
        monkeypatch.setattr(module, 'ask_confirmation', lambda *a, **k: True)
        monkeypatch.setattr('builtins.input', lambda *_: '')
        ctx.player.secret_items.append('wealth_ring')
        open_secret_shop(ctx)
        output = capsys.readouterr().out
        assert 'Недостаточно' in output
        assert 'уже' in output.lower() or 'куплен' in output.lower()

    def test_cancelled_purchase_and_stranger_key_achievement(
        self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import mini_store.secret_shop as module
        ctx.player.rebirths = 1
        ctx.player.tokens = 200
        choices: Iterator[str | None] = iter(('stranger_key', None))
        confirmations: Iterator[bool] = iter((False,))
        monkeypatch.setattr(module, 'ask_option', lambda *a, **k: next(choices))
        monkeypatch.setattr(module, 'ask_confirmation', lambda *a, **k: next(confirmations))
        monkeypatch.setattr('builtins.input', lambda *_: '')
        open_secret_shop(ctx)
        assert not ctx.player.has_secret_item('stranger_key')
        assert ctx.player.tokens == 200

        choices = iter(('stranger_key', None))
        monkeypatch.setattr(module, 'ask_confirmation', lambda *a, **k: True)
        open_secret_shop(ctx)
        assert ctx.player.has_secret_item('stranger_key')
        assert 'stranger_key_achievement' in ctx.player.achievements


class TestNewSections:
    def test_achievements_page_lists_all_and_waits(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr('builtins.input', lambda *_: '')
        sections.achievements(ctx)
        output = capsys.readouterr().out
        assert '12' in output
        assert 'Достижения' in output

    def test_titles_page_selects_and_clears_title(
        self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx.player.achievements.append('rich')
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 'rich')
        monkeypatch.setattr('builtins.input', lambda *_: '')
        sections.titles(ctx)
        assert ctx.player.selected_title == 'rich'
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: '__clear_title__')
        sections.titles(ctx)
        assert ctx.player.selected_title is None

    def test_titles_cancel_keeps_title(
        self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx.player.achievements.append('rich')
        ctx.player.selected_title = 'rich'
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: None)
        monkeypatch.setattr('builtins.input', lambda *_: '')
        sections.titles(ctx)
        assert ctx.player.selected_title == 'rich'

    def test_leaderboard_sorts_and_displays_other_saves(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        other = Player(id=2)
        other.balance = 500
        ctx.db.upsert_player(other)
        ctx.player.balance = 1000
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 'coins')
        monkeypatch.setattr('builtins.input', lambda *_: '')
        sections.leaderboard(ctx)
        output = capsys.readouterr().out
        assert 'Игрок #1' in output
        assert 'Игрок #2' in output

    def test_rebirth_section_not_ready_and_cancel(
        self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr('builtins.input', lambda *_: '')
        sections.rebirth(ctx)
        assert ctx.player.rebirths == 0

        ctx.player.balance = 100_000
        ctx.player.lvl = 5
        monkeypatch.setattr(sections, 'ask_confirmation', lambda *_: False)
        sections.rebirth(ctx)
        assert ctx.player.rebirths == 0

    def test_rebirth_section_success(
        self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx.player.balance = 100_000
        ctx.player.lvl = 5
        monkeypatch.setattr(sections, 'ask_confirmation', lambda *_: True)
        monkeypatch.setattr('builtins.input', lambda *_: '')
        sections.rebirth(ctx)
        assert ctx.player.rebirths == 1
        assert ctx.player.tokens == 50

    def test_rebirth_section_at_maximum(
        self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ctx.player.rebirths = 10
        monkeypatch.setattr('builtins.input', lambda *_: '')
        sections.rebirth(ctx)
        assert ctx.player.rebirths == 10


class TestKeyboard:
    def test_is_pressed_matches_case_insensitively(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(keyboard, '_read_key', lambda: 'Q')
        assert keyboard.is_pressed('q')

    def test_is_pressed_returns_false_for_no_key_and_nonmatch(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(keyboard, '_read_key', lambda: None)
        assert not keyboard.is_pressed('q')
        monkeypatch.setattr(keyboard, '_read_key', lambda: 'x')
        assert not keyboard.is_pressed('q')

    def test_is_pressed_applies_interval(self, monkeypatch: pytest.MonkeyPatch) -> None:
        delays: list[float] = []
        monkeypatch.setattr(keyboard, '_read_key', lambda: 'q')
        monkeypatch.setattr(keyboard.time, 'sleep', delays.append)
        assert keyboard.is_pressed('q', interval=0.25)
        assert delays == [0.25]

    def test_wait_polls_until_key_pressed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        results = iter((False, False, True))
        monkeypatch.setattr(keyboard, 'is_pressed', lambda *_: next(results))
        delays: list[float] = []
        monkeypatch.setattr(keyboard.time, 'sleep', delays.append)
        keyboard.wait('q', poll=0.1)
        assert delays == [0.1, 0.1]
