from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, fields
from os import PathLike
from pathlib import Path
from shutil import copy2
from typing import Any, Final

from mini_store.config import Config
from mini_store.exceptions import SignCheckError
from mini_store.models import DailyContext, Player
from mini_store.sign import SignedJson

SAVE_VERSION: Final[int] = 2
SCHEMA_VERSION_KEY: Final[str] = 'schema_version'
SAVES_KEY: Final[str] = 'saves'
LEGACY_PLAYERS_KEY: Final[str] = 'players'

_PLAYER_KEYS: Final[frozenset[str]] = frozenset(
    ({field.name for field in fields(Player)} - {'_balance'}) | {'balance'}
)


def _normalize_player_data(data: dict[str, Any]) -> dict[str, Any]:
    """Drop unknown fields and keep old saves loadable."""
    payload = {key: value for key, value in data.items() if key in _PLAYER_KEYS}

    if 'balance' not in payload:
        payload['balance'] = data.get('_balance', 0)

    return payload


@dataclass
class Save:
    player: Player
    daily: DailyContext = field(default_factory=DailyContext)
    id: int = field(init=False)

    def __post_init__(self) -> None:
        self.id = self.player.id

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Save:
        daily = data.get('daily')

        return cls(
            player=Player.from_dict(_normalize_player_data(dict(data['player']))),
            daily=DailyContext.from_dict(daily) if daily is not None else DailyContext(),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            'player': self.player.to_dict(),
            'daily': self.daily.to_dict(),
        }


class AbstractDataBase(ABC):
    path: Path

    @abstractmethod
    def init_db(self) -> None:
        pass

    @abstractmethod
    def get_save_by_id(self, id: int) -> Save | None:
        pass

    @abstractmethod
    def get_saves(self) -> list[Save]:
        pass

    @abstractmethod
    def upsert_save(self, save: Save) -> None:
        pass

    @abstractmethod
    def delete_save(self, id: int) -> None:
        pass

    @abstractmethod
    def get_players(self) -> list[Player]:
        pass

    @abstractmethod
    def get_player_by_id(self, player_id: int) -> Player | None:
        pass

    @abstractmethod
    def upsert_player(self, player: Player) -> None:
        pass

    @abstractmethod
    def reset(self) -> None:
        pass

    @abstractmethod
    def reset_player(self, player: Player) -> Player:
        pass


class JsonDataBase(AbstractDataBase):
    def __init__(self, db_path: str | PathLike[str] = Path('game.json')) -> None:
        self.path = Path(db_path)
        self.json = SignedJson(self.path, check_sign=not Config.is_debug)

    @property
    def _base_struct(self) -> dict[str, Any]:
        return {SCHEMA_VERSION_KEY: SAVE_VERSION, SAVES_KEY: {}}

    @property
    def _backup_path(self) -> Path:
        return self.path.with_name(f'{self.path.name}.bak')

    def _migrate(self, data: dict[str, Any]) -> dict[str, Any]:
        """Convert a save of any supported version to the current structure."""
        if not isinstance(data, dict) or not data:
            return self._base_struct

        if SAVES_KEY in data:
            saves = data.get(SAVES_KEY) or {}
            normalized_saves: dict[str, Any] = {}

            for key, raw_save in saves.items():
                if not isinstance(raw_save, dict):
                    continue

                # Defensive: a save from an intermediate version may not
                # have the player/daily wrapper yet.
                if 'player' not in raw_save:
                    raw_save = {'player': raw_save}

                player = raw_save.get('player')
                if not isinstance(player, dict):
                    continue

                normalized_saves[str(key)] = raw_save

            return {SCHEMA_VERSION_KEY: SAVE_VERSION, SAVES_KEY: normalized_saves}

        players = data.get(LEGACY_PLAYERS_KEY) or []
        if not isinstance(players, list):
            return self._base_struct

        saves = {}

        for record in players:
            if not isinstance(record, dict):
                continue

            try:
                # Schema version 1 kept coffee in `mining_multiplier`.
                if record.get('mining_multiplier', 1) > 1:
                    record = {**record, 'has_coffee': True}

                save = Save(player=Player.from_dict(_normalize_player_data(record)))
            except (KeyError, TypeError, ValueError):
                continue

            saves[str(save.id)] = save.to_dict()

        return {SCHEMA_VERSION_KEY: SAVE_VERSION, SAVES_KEY: saves}

    def _load(self) -> dict[str, Any]:
        return self._migrate(self.json.load())

    def _backup(self) -> None:
        if self.path.exists():
            copy2(self.path, self._backup_path)

    def init_db(self) -> None:
        if not self.path.exists():
            self.json.dump(self._base_struct)
            return

        try:
            raw = self.json.load()
        except (FileNotFoundError, SignCheckError, TypeError, ValueError):
            # Let the caller decide how to recover. `select_or_create_player`
            # catches these errors, notifies the user and calls `reset()`.
            return

        migrated = self._migrate(raw)

        if migrated != raw:
            self._backup()
            self.json.dump(migrated)

    def reset(self) -> None:
        self.json.dump(self._base_struct)

    def upsert_save(self, save: Save) -> None:
        data = self._load()
        saves = data.setdefault(SAVES_KEY, {})

        saves[str(save.id)] = save.to_dict()

        self.json.dump(data)

    def get_saves(self) -> list[Save]:
        saves = self._load().get(SAVES_KEY, {})
        result = []

        for raw_save in saves.values():
            try:
                result.append(Save.from_dict(raw_save))
            except (KeyError, TypeError, ValueError):
                # One broken slot must not make all other saves unreadable.
                continue

        return result

    def get_save_by_id(self, id: int) -> Save | None:
        raw_save = self._load().get(SAVES_KEY, {}).get(str(id))

        if raw_save is None:
            return None

        try:
            return Save.from_dict(raw_save)
        except (KeyError, TypeError, ValueError):
            return None

    def delete_save(self, id: int) -> None:
        data = self._load()
        saves = data.get(SAVES_KEY)
        key = str(id)

        if not saves or key not in saves:
            return

        del saves[key]
        self.json.dump(data)

    def get_players(self) -> list[Player]:
        return [save.player for save in self.get_saves()]

    def get_player_by_id(self, player_id: int) -> Player | None:
        save = self.get_save_by_id(player_id)
        return save.player if save is not None else None

    def upsert_player(self, player: Player) -> None:
        save = self.get_save_by_id(player.id)

        if save is None:
            self.upsert_save(Save(player=player))
            return

        save.player = player
        self.upsert_save(save)

    def reset_player(self, player: Player) -> Player:
        return Player(id=player.id)
