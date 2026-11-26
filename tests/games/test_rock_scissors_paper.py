from collections.abc import Callable

import pytest

import mini_store.games.rock_scissors_paper as rsp_module
from mini_store.games.rock_scissors_paper import RockScissorsPaperGame
from mini_store.models import GameContext


class TestRockScissorsPaper:
    def test_win(
        self,
        feed_input: Callable[..., None],
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(rsp_module.random, 'choice', lambda _items: 'ножницы')
        monkeypatch.setattr(rsp_module.random, 'randint', lambda _a, _b: 50)
        feed_input('камень')

        game = RockScissorsPaperGame(ctx)
        game.play()

        assert ctx.player.balance == 25

    def test_potion_increases_critical_chance(
        self,
        feed_input: Callable[..., None],
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.potion_luck = True

        monkeypatch.setattr(rsp_module.random, 'choice', lambda _items: 'ножницы')
        monkeypatch.setattr(rsp_module.random, 'randint', lambda _a, _b: 20)
        feed_input('камень')

        game = RockScissorsPaperGame(ctx)
        game.play()

        assert ctx.player.balance == 50

    def test_invalid_choice_reprompts(
        self,
        feed_input: Callable[..., None],
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(rsp_module.random, 'choice', lambda _items: 'ножницы')
        monkeypatch.setattr(rsp_module.random, 'randint', lambda _a, _b: 50)
        feed_input('invalid', 'камень')

        game = RockScissorsPaperGame(ctx)
        game.play()

        assert ctx.player.balance == 25

    def test_extra_life(
        self,
        ctx: GameContext,
        capsys: pytest.CaptureFixture[str],
        feed_input: Callable[..., None],
    ) -> None:
        ctx.player.lucky_ticket = True

        feed_input(default='камень')

        game = RockScissorsPaperGame(ctx)
        game.play()

        assert '+1' in capsys.readouterr().out
