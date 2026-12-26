from __future__ import annotations

from dataclasses import asdict, dataclass, field
from random import randint
from typing import Any, NamedTuple, cast

from mini_store.colors import Colors
from mini_store.translations import LanguageEnum, resolve_language, tr
from mini_store.utils import fmt

MAX_LEVEL = 100
MAX_BALANCE = 999_999_999
XP_PER_LEVEL_MULTIPLIER = 100
GOLD_PER_XP = 2

REBIRTH_REQUIREMENTS: tuple[tuple[int, int], ...] = (
    (100_000, 5),
    (1_000_000, 10),
    (2_500_000, 15),
    (5_000_000, 20),
    (10_000_000, 25),
    (25_000_000, 30),
    (50_000_000, 35),
    (100_000_000, 40),
    (500_000_000, 45),
    (999_999_999, 50),
)

REBIRTH_TOKEN_REWARD = 50
FIRST_REBIRTH_ACHIEVEMENT = 'first_rebirth'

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
    tokens: int = 0
    secret_items: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)
    game_wins: dict[str, int] = field(default_factory=dict)
    selected_title: str | None = None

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
        self.check_achievements()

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
        self.check_achievements()

    @property
    def next_lvl_xp_needed(self) -> int:
        return self.lvl * XP_PER_LEVEL_MULTIPLIER

    @property
    def level_multiplier(self) -> float:
        return 1.0 + (self.lvl - 1) * 0.1

    @property
    def rebirth_requirement(self) -> tuple[int, int] | None:
        if self.rebirths >= len(REBIRTH_REQUIREMENTS):
            return None

        return REBIRTH_REQUIREMENTS[self.rebirths]

    @property
    def can_rebirth(self) -> bool:
        requirement = self.rebirth_requirement

        if requirement is None:
            return False

        required_balance, required_level = requirement

        return self.balance >= required_balance and self.lvl >= required_level

    def has_secret_item(self, item_id: str) -> bool:
        return item_id in self.secret_items

    @property
    def unlocked_titles(self) -> tuple[str, ...]:
        """Return title IDs unlocked by achievements or permanent items."""
        titles = tuple(
            achievement
            for achievement in (
                'first_rebirth', 'beginning_path', 'experienced_player', 'rich',
                'millionaire', 'lucky', 'game_master', 'miner',
                'stranger_key_achievement', 'legend', 'billionaire',
                'absolute_maximum',
            )
            if achievement in self.achievements
        )
        return titles

    def select_title(self, title_id: str | None) -> bool:
        """Select an unlocked title, or clear the current title."""
        if title_id is not None and title_id not in self.unlocked_titles:
            return False
        self.selected_title = title_id
        return True

    def perform_rebirth(self) -> bool:
        if not self.can_rebirth:
            return False
        self.rebirths += 1
        self.tokens += REBIRTH_TOKEN_REWARD
        if self.rebirths == 1 and FIRST_REBIRTH_ACHIEVEMENT not in self.achievements:
            self.achievements.append(FIRST_REBIRTH_ACHIEVEMENT)

        # Reset ordinary progress; permanent secret purchases remain untouched.
        self.balance = 0
        self.xp = 0
        self.lvl = 1
        self.balance_multiplier = 1
        self.xp_multiplier = 1
        self.promo_used = False
        self.lucky_amulet = False
        self.secret_used = False
        self.mining_lvl = 0
        self.has_coffee = False
        self.potion_luck = False
        self.lucky_ticket = False
        self.quest_id = 1
        self.quest_progress = 0
        self.bank_deposit = 0
        self.bank_turns = 0
        self.check_achievements()
        return True

    def add_coins(self, amount: int, apply_multipliers: bool = True) -> str:
        multiplier = self.balance_multiplier * self.level_multiplier
        multiplier *= 1 + self.permanent_coin_bonus
        if self.has_secret_item('wealth_ring'):
            multiplier *= 1.10
        final_amount = int(amount * multiplier if apply_multipliers else amount)

        self.balance += final_amount
        self.check_achievements()

        return tr('player_coins_received').format(
            amount=f'{Colors.yellow}{fmt(final_amount)}{Colors.reset}',
            balance=f'{Colors.yellow}{fmt(self.balance)}{Colors.reset}',
        )

    def add_xp(self, amount: int, apply_multipliers: bool = True) -> str:
        multiplier = self.xp_multiplier * self.level_multiplier
        multiplier *= 1 + self.permanent_xp_bonus
        if self.has_secret_item('wise_feather'):
            multiplier *= 1.10
        final_amount = int(amount * multiplier if apply_multipliers else amount)

        self.xp += final_amount

        level_msg = self.check_level_up()
        self.check_achievements()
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

    @property
    def permanent_coin_bonus(self) -> float:
        bonus = 0.0
        for achievement, value in {
            'first_rebirth': 0.02,
            'rich': 0.03,
            'millionaire': 0.05,
            'legend': 0.10,
            'billionaire': 0.10,
        }.items():
            if achievement in self.achievements:
                bonus += value
        return round(bonus, 4)

    @property
    def permanent_xp_bonus(self) -> float:
        bonus = 0.0
        for achievement, value in {
            'beginning_path': 0.02,
            'experienced_player': 0.03,
            'game_master': 0.03,
            'legend': 0.10,
            'absolute_maximum': 0.10,
        }.items():
            if achievement in self.achievements:
                bonus += value
        return round(bonus, 4)

    def record_game_win(self, game_id: str) -> None:
        self.game_wins[game_id] = self.game_wins.get(game_id, 0) + 1
        self.check_achievements()

    def check_achievements(self) -> list[str]:
        """Unlock achievements once; unlocked bonuses survive rebirths."""
        conditions = {
            'first_rebirth': self.rebirths >= 1,
            'beginning_path': self.lvl >= 10,
            'experienced_player': self.lvl >= 25,
            'rich': self.balance >= 100_000,
            'millionaire': self.balance >= 1_000_000,
            'lucky': self.game_wins.get('guess_number', 0) >= 10,
            'game_master': all(
                self.game_wins.get(game_id, 0) >= 5
                for game_id in (
                    'guess_number', 'rock_paper_scissors', 'slots',
                    'blackjack', 'roulette', 'craps',
                )
            ),
            'miner': self.mining_lvl >= 10,
            'stranger_key_achievement': self.has_secret_item('stranger_key'),
            'legend': self.rebirths >= 10,
            'billionaire': self.balance >= MAX_BALANCE,
            'absolute_maximum': self.lvl >= MAX_LEVEL,
        }
        unlocked: list[str] = []
        for achievement, completed in conditions.items():
            if completed and achievement not in self.achievements:
                self.achievements.append(achievement)
                unlocked.append(achievement)
        return unlocked

    def check_luck(self) -> bool:
        chance = 35 if self.potion_luck else 15
        if self.has_secret_item('luck_crystal'):
            chance += 5
        if 'lucky' in self.achievements:
            chance += 2
        return randint(1, 100) <= min(chance, 100)
