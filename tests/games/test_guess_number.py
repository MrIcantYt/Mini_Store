from collections.abc import Callable

import pytest

import mini_store.games.guess_number as guess_module
from mini_store.games.guess_number import GuessNumberGame, Levels
from mini_store.models import ContractKind, GameContext, Player
from mini_store.models.daily import DailyContract


class TestGuessNumber:
    def test_levels(self) -> None:
        assert Levels.easy.to_range == 15
        assert Levels.easy.win_reward == 25
        assert Levels.middle.to_range == 25
        assert Levels.hard.win_reward == 75

    def test_win(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        feed_input: Callable[..., None],
    ) -> None:
        monkeypatch.setattr(guess_module, 'randint', lambda _a, _b: 7)
        monkeypatch.setattr(Player, 'check_luck', lambda _self: False)
        feed_input('1', '7')

        ctx.daily.contract = DailyContract(
            kind=ContractKind.GUESS_NUMBER_WINS,
            target=2,
        )

        game = GuessNumberGame(ctx)
        game.play()

        assert ctx.player.balance == 25
        assert ctx.player.xp == 25
        assert ctx.daily.contract.progress == 1

    def test_fast_win(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        feed_input: Callable[..., None],
    ) -> None:
        ctx.daily.contract = DailyContract(
            kind=ContractKind.GUESS_NUMBER_FAST,
            target=1,
        )

        monkeypatch.setattr(guess_module, 'randint', lambda _a, _b: 7)
        monkeypatch.setattr(Player, 'check_luck', lambda _self: False)
        feed_input('1', '1', '2', '7')

        game = GuessNumberGame(ctx)
        game.play()

        assert ctx.daily.contract.progress == 1

    def test_lucky_ticket_adds_life(
        self,
        ctx: GameContext,
        feed_input: Callable[..., None],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        ctx.player.lucky_ticket = True

        feed_input(default='1')

        game = GuessNumberGame(ctx)
        game.play()

        assert '+1' in capsys.readouterr().out

    def test_lucky_amulet_hint(
        self,
        feed_input: Callable[..., None],
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        ctx.player.balance = 1000
        ctx.player.lucky_amulet = True

        monkeypatch.setattr(guess_module, 'randint', lambda _a, _b: 7)
        feed_input(default='1')

        game = GuessNumberGame(ctx)
        game.play()

        assert 'нечётное' in capsys.readouterr().out

    def test_cancel_level_selection(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(guess_module, 'ask_option', lambda *_, **__: None)

        game = GuessNumberGame(ctx)
        game.play()

        assert ctx.player.balance == 0

    def test_hard_win(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        feed_input: Callable[..., None],
    ) -> None:
        ctx.daily.contract = DailyContract(
            kind=ContractKind.GUESS_NUMBER_HARD,
            target=1,
        )

        monkeypatch.setattr(guess_module, 'randint', lambda _a, _b: 7)
        monkeypatch.setattr(Player, 'check_luck', lambda _self: False)
        feed_input('3', '7')

        game = GuessNumberGame(ctx)
        game.play()

        assert ctx.daily.contract.progress == 1
