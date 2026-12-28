import random
from enum import Enum
from time import sleep

from mini_store.colors import Colors
from mini_store.models import GameContext
from mini_store.translations import get_language, tr
from mini_store.utils import cls, fmt

from .abstract import AbstractGame


class Slot(Enum):
    SEVEN = ('7', 30, 240, 'slots_seven_win', 'slots_seven_vip')
    SACK_MONEY = ('💰', 15, 120, 'slots_money_win', 'slots_money_vip')
    CROWN = ('👑', 7, 60, 'slots_crown_win', 'slots_crown_vip')
    DIAMOND = ('💎', 4, 40, 'slots_diamond_win', 'slots_diamond_vip')
    CHERRY = ('🍒', 2, 20, 'slots_cherry_win', 'slots_cherry_vip')

    symbol: str
    coins_reward: int
    xp_reward: int
    msg: str
    vip_msg: str

    def __init__(
        self,
        symbol: str,
        win_reward: int,
        xp_reward: int,
        msg: str,
        vip_msg: str,
    ):
        self.symbol = symbol
        self.coins_reward = win_reward
        self.xp_reward = xp_reward
        self.msg = msg
        self.vip_msg = vip_msg

    def __str__(self):
        return self.symbol


class SlotsGame(AbstractGame):
    def __init__(self, ctx: GameContext) -> None:
        super().__init__(ctx)

        self._variants = self._setup_variants()
        self._slots = random.choices(self._variants, k=3)
        self._is_vip = False

    def _setup_variants(self) -> list[Slot]:
        variants = [
            Slot.CHERRY,
            Slot.CHERRY,
            Slot.CHERRY,
            Slot.CHERRY,
            Slot.CHERRY,
            Slot.DIAMOND,
            Slot.DIAMOND,
            Slot.CROWN,
        ]

        if self._player.potion_luck:
            variants.extend(
                [
                    Slot.DIAMOND,
                    Slot.CROWN,
                    Slot.SACK_MONEY,
                    Slot.SEVEN,
                ]
            )

        return variants

    def _all_slots_is(self) -> Slot | None:
        set_ = set(self._slots)
        return next(iter(set_)) if len(set_) == 1 else None

    def play(self):
        cls()

        print(f'{Colors.yellow}{tr("slots_title")}{Colors.reset}\n')

        user_bet = (
            input(
                tr('slots_bet_prompt').format(
                    balance=f'{Colors.yellow}{fmt(self._player.balance)}{Colors.reset}'
                )
            )
            .strip()
            .lower()
        )

        try:
            if user_bet == ('все' if get_language() == 'ru' else 'all'):
                money_player = self._player.balance
            else:
                money_player = int(user_bet)

        except ValueError:
            cls()
            print(f'{Colors.red}{tr("slots_invalid_bet")}{Colors.reset}\n')
            return

        if money_player <= 0:
            cls()
            print(
                f'\n{Colors.red}'
                f'{tr("slots_invalid_amount").format(balance=fmt(self._player.balance))}'
                f'{Colors.reset}\n'
            )
            return

        elif money_player > self._player.balance:
            cls()
            print(f'\n{Colors.red}{tr("slots_insufficient_balance")}{Colors.reset}\n')
            return

        if money_player == 777 and self._player.balance >= 777:
            self._is_vip = True

            print(
                f'\n{Colors.yellow}{tr("slots_vip_activated")}{Colors.reset}\n'
                f'{Colors.red}{tr("slots_vip_warning")}{Colors.reset}\n'
                f'\n{tr("slots_vip_spinning")}'
            )

        else:
            print(f'\n{tr("slots_spinning")}')

        self._player.balance -= money_player

        sleep(0.4)
        print(f'[{self._slots[0]}]')
        sleep(0.4)
        print(f'[{self._slots[0]}] [{self._slots[1]}]')
        sleep(0.4)
        print(f'[{self._slots[0]}] [{self._slots[1]}] [{self._slots[2]}]\n')
        sleep(0.4)

        if self._player.quest_id == 3:
            self._player.quest_progress += 1

        if slot := self._all_slots_is():
            self._player.record_game_win('slots')
            win_coins = slot.coins_reward * money_player
            win_xp = slot.xp_reward
            msg = slot.msg

            if self._is_vip:
                win_coins *= 2
                win_xp *= 2
                msg = slot.vip_msg

            print(
                f'{Colors.green}{tr(msg)}{Colors.reset}\n',
                self._player.add_coins_and_xp(
                    coins=win_coins,
                    xp=win_xp,
                ),
                end='\n\n',
            )
            return

        if self._is_vip:
            print(f'{Colors.red}{tr("slots_vip_loss")}{Colors.reset}')

            self._player.balance -= money_player
            return

        print(f'{Colors.red}{tr("slots_loss")}{Colors.reset}\n')
