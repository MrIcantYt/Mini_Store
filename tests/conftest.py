import subprocess
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

import mini_store.utils
from mini_store.db import AbstractDataBase, Save
from mini_store.models import DailyContext, GameContext, Player
from mini_store.translations import LanguageEnum, set_language


@pytest.fixture(autouse=True)
def reset_language() -> Iterator[None]:
    set_language(LanguageEnum.RU)
    yield
    set_language(LanguageEnum.RU)


@pytest.fixture
def feed_input(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Return a helper that feeds the given values to `input` one by one."""

    def feed(*values: str, default: str | None = None) -> None:
        iterator = iter(values)
        monkeypatch.setattr('builtins.input', lambda _prompt='': next(iterator, default))

    return feed


class FakeDB(AbstractDataBase):
    def __init__(self) -> None:
        self.path = Path(':memory:')
        self.saved: list[Player] = []
        self.dailies: dict[int, DailyContext] = {}
        self.resets = 0

    def init_db(self) -> None:
        pass

    def reset(self) -> None:
        self.saved.clear()
        self.dailies.clear()

    def reset_player(self, player: Player) -> Player:
        self.resets += 1
        return Player(id=player.id)

    def upsert_player(self, player: Player) -> None:
        for index, saved in enumerate(self.saved):
            if saved.id == player.id:
                self.saved[index] = player
                break
        else:
            self.saved.append(player)

    def save_player(self, player: Player) -> None:
        """Compatibility helper used by older tests."""
        self.upsert_player(player)

    def get_player_by_id(self, player_id: int) -> Player | None:
        return next((p for p in self.saved if p.id == player_id), None)

    def get_all_players(self) -> list[Player]:
        return list(self.saved)

    def get_players(self) -> list[Player]:
        return self.get_all_players()

    def upsert_save(self, save: Save) -> None:
        self.dailies[save.id] = save.daily
        self.upsert_player(save.player)

    def get_saves(self) -> list[Save]:
        return [
            Save(player=player, daily=self.dailies.get(player.id, DailyContext()))
            for player in self.saved
        ]

    def get_save_by_id(self, id: int) -> Save | None:
        player = self.get_player_by_id(id)

        if player is None:
            return None

        return Save(player=player, daily=self.dailies.get(id, DailyContext()))

    def delete_save(self, id: int) -> None:
        self.saved = [player for player in self.saved if player.id != id]
        self.dailies.pop(id, None)


@pytest.fixture
def db() -> FakeDB:
    return FakeDB()


@pytest.fixture
def player() -> Player:
    return Player(id=1)


@pytest.fixture
def ctx(player: Player, db: FakeDB) -> GameContext:
    return GameContext(player=player, db=db, daily=DailyContext())


@pytest.fixture(autouse=True)
def disable_clear_screen(monkeypatch):
    def fake_run(*args, **kwargs):
        cmd = args[0] if args else kwargs.get('args', '')
        if isinstance(cmd, str) and cmd.lower() in ('cls', 'clear'):
            return subprocess.CompletedProcess(args, returncode=0)

        return original_run(*args, **kwargs)

    original_run = subprocess.run

    monkeypatch.setattr(mini_store.utils, 'run', fake_run)
