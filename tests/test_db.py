from datetime import date
from pathlib import Path

import pytest

from mini_store.db import SAVE_VERSION, JsonDataBase, Save
from mini_store.exceptions import SignCheckError
from mini_store.models import ContractKind, DailyContext, DailyContract, Player
from mini_store.sign import SignedJson


@pytest.fixture
def db(tmp_path: Path) -> JsonDataBase:
    db = JsonDataBase(tmp_path / 'game.json')
    db.init_db()
    return db


class TestJsonDataBase:
    def test_init_creates_file(self, tmp_path: Path) -> None:
        path = tmp_path / 'game.json'
        db = JsonDataBase(path)

        db.init_db()

        assert path.exists()
        assert db.get_players() == []

    def test_init_does_not_overwrite_existing_file(self, db: JsonDataBase) -> None:
        player = Player(id=1)
        db.upsert_player(player)

        db.init_db()

        assert db.get_players() == [player]

    def test_save_first_player(self, db: JsonDataBase) -> None:
        player = Player(id=1)
        player.balance = 500

        db.upsert_player(player)

        assert db.get_player_by_id(1) == player

    def test_save_updates_existing_player(self, db: JsonDataBase) -> None:
        player = Player(id=1)
        db.upsert_player(player)

        player.balance = 1000
        player.lvl = 3
        db.upsert_player(player)

        saved = db.get_player_by_id(1)
        assert saved is not None
        assert saved.balance == 1000
        assert saved.lvl == 3
        assert len(db.get_players()) == 1

    def test_save_adds_new_player(self, db: JsonDataBase) -> None:
        db.upsert_player(Player(id=1))
        db.upsert_player(Player(id=2))

        assert {p.id for p in db.get_players()} == {1, 2}

    def test_get_missing_player(self, db: JsonDataBase) -> None:
        assert db.get_player_by_id(42) is None

    def test_get_player_keeps_flags(self, db: JsonDataBase) -> None:
        player = Player(id=1)
        player.lucky_amulet = True
        player.mining_lvl = 4
        db.upsert_player(player)

        saved = db.get_player_by_id(1)

        assert saved is not None
        assert saved.lucky_amulet is True
        assert saved.mining_lvl == 4

    def test_reset_player_returns_defaults(self, db: JsonDataBase) -> None:
        player = Player(id=1)
        player.balance = 500
        player.lvl = 10
        player.lucky_amulet = True

        reset = db.reset_player(player)

        assert reset is not player
        assert reset.id == 1
        assert reset.balance == 0
        assert reset.lvl == 1
        assert reset.lucky_amulet is False

    def test_detects_tampered_save(self, db: JsonDataBase) -> None:
        db.upsert_player(Player(id=1))
        path = Path(db.path)
        path.write_text('bad-sign\n{"players":[]}')

        with pytest.raises(SignCheckError):
            db.get_player_by_id(1)

    def test_daily_round_trip(self, db: JsonDataBase) -> None:
        daily = DailyContext(
            DailyContract(
                ContractKind.BLACKJACK_ROUNDS,
                3,
                progress=1,
                last_update_date=date(2026, 11, 7),
            ),
            discount_item_id=3,
        )

        db.upsert_save(Save(Player(id=1), daily))

        save = db.get_save_by_id(1)
        assert save is not None
        assert save.daily == daily

    def test_delete_save(self, db: JsonDataBase) -> None:
        db.upsert_player(Player(id=1))

        db.delete_save(1)
        db.delete_save(1)

        assert db.get_save_by_id(1) is None
        assert db.get_players() == []

    def test_reset_clears_all_saves(self, db: JsonDataBase) -> None:
        db.upsert_player(Player(id=1))

        db.reset()

        assert db.get_players() == []

    def test_init_keeps_broken_file_for_caller(self, tmp_path: Path) -> None:
        path = tmp_path / 'game.json'
        path.write_text('no-signature')
        db = JsonDataBase(path)

        db.init_db()

        assert path.read_text() == 'no-signature'

    def test_migrates_legacy_save(self, tmp_path: Path) -> None:
        path = tmp_path / 'game.json'
        legacy = {
            'id': 7,
            'balance': 500,
            'lvl': 3,
            'mining_multiplier': 2,
            'removed_field': True,
        }
        SignedJson(path).dump({'players': [legacy]})
        db = JsonDataBase(path)

        db.init_db()

        player = db.get_player_by_id(7)
        assert player is not None
        assert player.balance == 500
        assert player.lvl == 3
        assert player.has_coffee is True
        assert path.with_name('game.json.bak').exists()
        assert SignedJson(path).load()['schema_version'] == SAVE_VERSION

    def test_broken_slot_does_not_hide_other_saves(self, tmp_path: Path) -> None:
        path = tmp_path / 'game.json'
        valid = Save(Player(id=1)).to_dict()
        SignedJson(path).dump(
            {
                'schema_version': SAVE_VERSION,
                'saves': {'1': valid, '2': {'player': {'lvl': 5}}},
            }
        )
        db = JsonDataBase(path)

        assert [player.id for player in db.get_players()] == [1]
