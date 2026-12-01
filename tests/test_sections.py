from datetime import UTC, date, datetime
from typing import Self

import pytest

from mini_store import sections
from mini_store.models import ContractKind, DailyContract, GameContext
from mini_store.translations import LanguageEnum, get_language, tr
from tests.conftest import FakeDB


@pytest.fixture(autouse=True)
def silence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sections, 'cls', lambda: None)
    monkeypatch.setattr(sections, 'wait', lambda _key, **_kwargs: None)


def feed_input(monkeypatch: pytest.MonkeyPatch, *values: str) -> None:
    iterator = iter(values)
    monkeypatch.setattr('builtins.input', lambda _prompt='': next(iterator))


class TestProfile:
    def test_lists_empty_inventory(
        self,
        ctx: GameContext,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        sections.profile(ctx)

        output = capsys.readouterr().out
        assert 'Профиль игрока' in output
        assert 'Рюкзак пуст' in output

    def test_lists_bought_items(
        self,
        ctx: GameContext,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        ctx.player.lucky_amulet = True
        ctx.player.potion_luck = True
        ctx.player.lucky_ticket = True
        ctx.player.mining_lvl = 3
        ctx.player.has_coffee = True

        sections.profile(ctx)

        output = capsys.readouterr().out
        assert 'Счастливый Амулет' in output
        assert 'Зелье Удачи' in output
        assert 'Счастливый Тикет' in output
        assert 'Майнинг-ферма' in output
        assert 'Кофе ускорил' in output

    def test_quest_one_completed(self, ctx: GameContext) -> None:
        ctx.player.balance = 500

        sections.profile(ctx)

        assert ctx.player.quest_id == 2
        assert ctx.player.lvl == 2

    def test_quest_one_not_completed(self, ctx: GameContext) -> None:
        ctx.player.balance = 100

        sections.profile(ctx)

        assert ctx.player.quest_id == 1

    def test_quest_two_completed(self, ctx: GameContext) -> None:
        ctx.player.quest_id = 2
        ctx.player.mining_lvl = 3

        sections.profile(ctx)

        assert ctx.player.quest_id == 3
        assert ctx.player.balance == 1000

    def test_quest_three_completed(self, ctx: GameContext) -> None:
        ctx.player.quest_id = 3
        ctx.player.quest_progress = 5

        sections.profile(ctx)

        assert ctx.player.quest_id == 4
        assert ctx.player.quest_progress == 0
        assert ctx.player.balance == 600
        assert ctx.player.lvl == 3

    def test_all_quests_completed(
        self,
        ctx: GameContext,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        ctx.player.quest_id = 4

        sections.profile(ctx)

        assert 'Контракты закончились' in capsys.readouterr().out


class TestMining:
    def test_mining_without_farm(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(sections.time, 'sleep', lambda _seconds: None)

        sections.mining(ctx)

        assert ctx.player.balance == 0
        assert 'Сначала купите ферму' in capsys.readouterr().out

    def test_mining_adds_coins(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.mining_lvl = 2
        monkeypatch.setattr(sections.time, 'sleep', lambda _seconds: None)
        monkeypatch.setattr(sections, 'is_pressed', lambda _key: True)

        with pytest.raises(KeyboardInterrupt):
            sections.mining(ctx)

        assert ctx.player.balance == 6

    def test_mining_speed_does_not_crash(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.mining_lvl = 1
        ctx.player.has_coffee = True
        monkeypatch.setattr(sections.time, 'sleep', lambda _seconds: None)
        monkeypatch.setattr(sections, 'is_pressed', lambda _key: True)

        with pytest.raises(KeyboardInterrupt):
            sections.mining(ctx)

        assert ctx.player.balance == 3

    def test_coffee_sets_half_second_delay(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.mining_lvl = 1
        ctx.player.has_coffee = True
        delays: list[float] = []
        monkeypatch.setattr(sections.time, 'sleep', delays.append)
        monkeypatch.setattr(sections, 'is_pressed', lambda _key: True)

        with pytest.raises(KeyboardInterrupt):
            sections.mining(ctx)

        assert delays == [0.5]


class TestPromocode:
    def test_valid_promocode(self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch) -> None:
        feed_input(monkeypatch, sections.PROMO)

        sections.promocode(ctx)

        assert ctx.player.promo_used is True
        assert ctx.player.balance == 50
        assert ctx.player.xp == 30

    def test_invalid_promocode(self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch) -> None:
        feed_input(monkeypatch, 'wrong')

        sections.promocode(ctx)

        assert ctx.player.promo_used is False
        assert ctx.player.balance == 0

    def test_promocode_is_stripped(self, ctx: GameContext, monkeypatch: pytest.MonkeyPatch) -> None:
        feed_input(monkeypatch, f'  {sections.PROMO}  ')

        sections.promocode(ctx)

        assert ctx.player.promo_used is True


class TestEasterEgg:
    def test_first_activation(self, ctx: GameContext) -> None:
        sections.easter_egg(ctx)

        assert ctx.player.secret_used is True
        assert ctx.player.balance == 100

    def test_second_activation_gives_nothing(self, ctx: GameContext) -> None:
        ctx.player.secret_used = True

        sections.easter_egg(ctx)

        assert ctx.player.balance == 0


class TestChangeLanguage:
    def test_updates_player_and_current_language(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *args, **kwargs: LanguageEnum.EN)

        sections.change_language(ctx)

        assert ctx.player.language == LanguageEnum.EN
        assert get_language() == LanguageEnum.EN
        assert tr('shop') == 'Shop'

    def test_cancel_keeps_current_language(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *args, **kwargs: None)

        sections.change_language(ctx)

        assert ctx.player.language == LanguageEnum.RU
        assert get_language() == LanguageEnum.RU


class TestReset:
    def test_reset_confirmed(
        self,
        ctx: GameContext,
        db: FakeDB,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        old_player = ctx.player
        old_player.balance = 500
        old_player.language = LanguageEnum.EN
        sections.set_language(LanguageEnum.EN)
        monkeypatch.setattr(sections, 'ask_confirmation', lambda _prompt: True)
        monkeypatch.setattr(sections.time, 'sleep', lambda _seconds: None)

        sections.reset(ctx)

        assert ctx.player is not old_player
        assert ctx.player.balance == 0
        assert ctx.player.language == LanguageEnum.RU
        assert get_language() == LanguageEnum.RU
        assert db.resets == 1

    def test_reset_cancelled(
        self,
        ctx: GameContext,
        db: FakeDB,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_confirmation', lambda _prompt: False)

        sections.reset(ctx)

        assert db.resets == 0


class TestDebugMenu:
    def test_add_coins(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 1)
        monkeypatch.setattr(sections, 'ask_number', lambda *a, **k: 100)

        sections.debug_menu(ctx)

        assert ctx.player.balance == 100

    def test_add_xp(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 2)
        monkeypatch.setattr(sections, 'ask_number', lambda *a, **k: 100)

        sections.debug_menu(ctx)

        assert ctx.player.lvl == 2

    def test_set_level(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 3)
        monkeypatch.setattr(sections, 'ask_number', lambda *a, **k: 42)

        sections.debug_menu(ctx)

        assert ctx.player.lvl == 42

    def test_cancel(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: None)

        sections.debug_menu(ctx)

        assert ctx.player.balance == 0


class TestBank:
    def test_deposit_all(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.balance = 500
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 1)
        feed_input(monkeypatch, 'all')

        sections.bank_menu(ctx)

        assert ctx.player.balance == 0
        assert ctx.player.bank_deposit == 500

    def test_deposit_amount(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.balance = 500
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 1)
        feed_input(monkeypatch, '200')

        sections.bank_menu(ctx)

        assert ctx.player.balance == 300
        assert ctx.player.bank_deposit == 200

    def test_deposit_invalid_amount(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.balance = 500
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 1)
        feed_input(monkeypatch, '9999')

        sections.bank_menu(ctx)

        assert ctx.player.balance == 500
        assert ctx.player.bank_deposit == 0

    def test_deposit_invalid_input(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.balance = 500
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 1)
        feed_input(monkeypatch, 'abc')

        sections.bank_menu(ctx)

        assert ctx.player.balance == 500

    def test_withdraw(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.player.bank_deposit = 300
        ctx.player.bank_turns = 2
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 2)

        sections.bank_menu(ctx)

        assert ctx.player.balance == 300
        assert ctx.player.bank_deposit == 0
        assert ctx.player.bank_turns == 0

    def test_withdraw_without_deposit(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: 2)

        sections.bank_menu(ctx)

        assert ctx.player.balance == 0

    def test_cancel(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: None)

        sections.bank_menu(ctx)

        assert ctx.player.balance == 0


class FakeDateTime(datetime):
    @classmethod
    def now(cls, tz=None) -> Self:
        return cls(2026, 1, 1, 12, 0, tzinfo=tz or UTC)


class TestTimeUntilMidnight:
    def test_formats_hours_and_minutes(self) -> None:
        now = datetime(2026, 1, 1, 22, 30, tzinfo=UTC)

        assert sections._time_until_midnight(now) == ' 1ч 30м'

    def test_less_than_an_hour(self) -> None:
        now = datetime(2026, 1, 1, 23, 45, tzinfo=UTC)

        assert sections._time_until_midnight(now) == ' 0ч 15м'

    def test_exactly_midnight(self) -> None:
        now = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)

        assert sections._time_until_midnight(now) == '24ч 00м'


class TestMerchantContracts:
    def test_creates_new_contract(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.setattr(sections, 'datetime', FakeDateTime)
        monkeypatch.setattr(sections.random, 'choice', lambda items: items[0])
        monkeypatch.setattr(sections.random, 'randint', lambda _a, _b: 5)
        feed_input(monkeypatch, '')

        sections.merchant_contracts(ctx)

        contract = ctx.daily.contract
        assert contract is not None
        assert contract.text == 'Сыграть 5 раундов в Блекджек'
        assert contract.target == 5
        assert contract.progress == 0
        assert contract.reward == 750
        assert contract.last_update_date == date(2026, 1, 1)
        assert contract.completed is False
        assert 'обновил ассортимент' in capsys.readouterr().out

    def test_keeps_contract_for_the_same_day(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.daily.contract = DailyContract(
            ContractKind.CRAPS_SCORE, 1, last_update_date=date(2026, 1, 1)
        )
        monkeypatch.setattr(sections, 'datetime', FakeDateTime)
        feed_input(monkeypatch, '')

        sections.merchant_contracts(ctx)

        contract = ctx.daily.contract
        assert contract is not None
        assert contract.text == 'Выбить сумму 12 в Костях (6 и 6) 1 раз(а)'

    def test_claims_reward(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.daily.contract = DailyContract(
            ContractKind.BLACKJACK_ROUNDS,
            5,
            progress=5,
            last_update_date=date(2026, 1, 1),
        )
        monkeypatch.setattr(sections, 'datetime', FakeDateTime)
        monkeypatch.setattr(sections, 'ask_confirmation', lambda _prompt: True)
        feed_input(monkeypatch, '')

        sections.merchant_contracts(ctx)

        assert ctx.daily.contract is not None
        assert ctx.daily.contract.completed is True
        assert ctx.player.balance == 750

    def test_does_not_claim_twice(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.daily.contract = DailyContract(
            ContractKind.BLACKJACK_ROUNDS,
            5,
            progress=5,
            last_update_date=date(2026, 1, 1),
            completed=True,
        )
        monkeypatch.setattr(sections, 'datetime', FakeDateTime)
        feed_input(monkeypatch, '')

        sections.merchant_contracts(ctx)

        assert ctx.player.balance == 0

    def test_no_reward_before_completion(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ctx.daily.contract = DailyContract(
            ContractKind.BLACKJACK_ROUNDS,
            5,
            progress=2,
            last_update_date=date(2026, 1, 1),
        )
        monkeypatch.setattr(sections, 'datetime', FakeDateTime)
        feed_input(monkeypatch, '')

        sections.merchant_contracts(ctx)

        assert ctx.daily.contract is not None
        assert ctx.daily.contract.completed is False
        assert ctx.player.balance == 0


class TestGame:
    def test_starts_selected_game(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        events: list[str] = []

        class FakeGame:
            def __init__(self, game_ctx: GameContext) -> None:
                events.append('init')
                assert game_ctx is ctx

            def play(self) -> None:
                events.append('play')

        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: FakeGame)

        sections.game(ctx)

        assert events == ['init', 'play']

    def test_cancel(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(sections, 'ask_option', lambda *a, **k: None)

        sections.game(ctx)


class TestExitAndDelegation:
    def test_game_exit_saves_and_exits(
        self,
        ctx: GameContext,
        db: FakeDB,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        with pytest.raises(SystemExit):
            sections.game_exit(ctx)

        assert db.saved == [ctx.player]
        assert 'Прогресс сохранен' in capsys.readouterr().out

    def test_shop_delegates_to_shop_class(
        self,
        ctx: GameContext,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        opened: list[GameContext] = []

        class FakeShop:
            def __init__(self, shop_ctx: GameContext) -> None:
                self.ctx = shop_ctx

            def open(self) -> None:
                opened.append(self.ctx)

        monkeypatch.setattr(sections, 'Shop', FakeShop)

        sections.shop(ctx)

        assert opened == [ctx]


def test_promo_constant() -> None:
    assert sections.PROMO == 'MrIcant'
