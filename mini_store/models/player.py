from dataclasses import asdict, dataclass
from random import randint
from typing import Any, NamedTuple, cast

from mini_store.colors import Colors
from mini_store.translations import LanguageEnum, resolve_language, tr
from mini_store.utils import fmt

MAX_LEVEL = 100
MAX_BALANCE = 999_999_999
XP_PER_LEVEL_MULTIPLIER = 100
GOLD_PER_XP = 2
BOOL_FIELDS = frozenset(
    {
        'promo_used',
        'lucky_amulet',
        'secret_used',
        'potion_luck',
        'lucky_ticket',
    }
)


class Converted(NamedTuple):
    xp_converted: int
    gold: int


@dataclass(slots=True)
class Player:
    id: int
    language: LanguageEnum = LanguageEnum.RU
    rebirths: int = 0
    _balance: int = 0
    balance_multiplier: int = 1
    xp: int = 0
    xp_multiplier: int = 1
    lvl: int = 1
    promo_used: bool = False
    lucky_amulet: bool = False
    secret_used: bool = False
    mining_lvl: int = 0
    has_coffee: bool = False
    potion_luck: bool = False
    lucky_ticket: bool = False
    quest_id: int = 1
    quest_progress: int = 0
    bank_deposit: int = 0
    bank_turns: int = 0

    def __post_init__(self) -> None:
        initial_balance = self._balance
        self._balance = 0
        self.balance = initial_balance

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data['balance'] = data.pop('_balance')
        return data

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Player:
        player_data = data.copy()
        player_data['_balance'] = player_data.pop('balance')
        language = player_data.get('language')

        if isinstance(language, str):
            player_data['language'] = resolve_language(language)

        return cls(**cast(Any, player_data))

    @property
    def balance(self) -> int:
        return self._balance

    @balance.setter
    def balance(self, value: int) -> None:
        if value < 0:
            missing = -value

            print(
                f'{Colors.red}'
                f'{tr("player_insufficient_coins").format(balance=fmt(self._balance), missing=fmt(missing))}'
                f'{Colors.reset}'
            )

            return

        self._balance = min(value, MAX_BALANCE)

    @property
    def next_lvl_xp_needed(self) -> int:
        return self.lvl * XP_PER_LEVEL_MULTIPLIER

    @property
    def level_multiplier(self) -> float:
        return 1.0 + (self.lvl - 1) * 0.1

    def add_coins(self, amount: int, apply_multipliers: bool = True) -> str:
        multiplier = self.balance_multiplier * self.level_multiplier
        final_amount = int(amount * multiplier if apply_multipliers else amount)

        self.balance += final_amount

        return tr('player_coins_received').format(
            amount=f'{Colors.yellow}{fmt(final_amount)}{Colors.reset}',
            balance=f'{Colors.yellow}{fmt(self.balance)}{Colors.reset}',
        )

    def add_xp(self, amount: int, apply_multipliers: bool = True) -> str:
        multiplier = self.xp_multiplier * self.level_multiplier
        final_amount = int(amount * multiplier if apply_multipliers else amount)

        self.xp += final_amount

        level_msg = self.check_level_up()
        suffix = f'\n{level_msg}' if level_msg else ''

        return (
            f'{suffix}\n'
            f'{
                tr("player_xp_received").format(
                    amount=f"{Colors.yellow}{fmt(final_amount)}{Colors.reset}",
                    xp=f"{Colors.yellow}{fmt(self.xp)}{Colors.reset}",
                )
            }'
        )

    def add_coins_and_xp(self, *, coins: int, xp: int) -> str:
        return self.add_xp(xp) + '\n' + self.add_coins(coins)

    def check_level_up(self) -> str | None:
        if self.lvl >= MAX_LEVEL:
            return None

        start_level = self.lvl

        while self.xp >= self.next_lvl_xp_needed and self.lvl < MAX_LEVEL:
            self.xp -= self.next_lvl_xp_needed
            self.lvl += 1

        if self.lvl == start_level:
            return None

        if self.lvl >= MAX_LEVEL:
            xp_converted, gold = self._convert_xp_to_gold()

            return (
                f'{Colors.yellow}'
                f'{tr("player_max_level").format(level=MAX_LEVEL, xp=fmt(xp_converted), gold=fmt(gold))}'
                f'{Colors.reset}'
            )

        return f'{Colors.green}{tr("player_level_up").format(level=self.lvl)}{Colors.reset}'

    def _convert_xp_to_gold(self) -> Converted:
        if self.xp <= 0:
            return Converted(0, 0)

        xp_converted = self.xp
        gold = xp_converted * GOLD_PER_XP

        self.balance += gold
        self.xp = 0

        return Converted(xp_converted, gold)

    def check_luck(self) -> bool:
        return randint(1, 100) <= (35 if self.potion_luck else 15)
