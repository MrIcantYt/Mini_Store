import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import IntEnum
from functools import cached_property, partial
from typing import ClassVar

from mini_store.colors import Colors
from mini_store.models import GameContext, Player
from mini_store.translations import tr
from mini_store.utils import Option, ask_confirmation, ask_number, ask_option, cls, fmt

type BuyHandler = Callable[[int], None]
type SellHandler = Callable[[], None]


@dataclass(frozen=True, slots=True)
class ShopItem:
    id: int
    name: str
    price: int | None
    buy_handler: BuyHandler
    sell_handler: SellHandler


class ShopAction(IntEnum):
    BUY = 1
    RETURN = 2


class Shop:
    """Каталог Незнакомца: покупка и возврат товаров."""

    DISCOUNT_CHANCE: ClassVar[float] = 0.15
    DISCOUNT_RATE: ClassVar[float] = 0.8
    CASE_DROPS: ClassVar[dict[int, str]] = {
        1000: 'shop_case_drop_1000',
        2000: 'shop_case_drop_2000',
        3000: 'shop_case_drop_3000',
        5000: 'shop_case_drop_5000',
    }

    def __init__(self, ctx: GameContext) -> None:
        self._ctx = ctx
        self._player: Player = ctx.player
        self._catalog: list[ShopItem] = self._build_catalog()

    @cached_property
    def _catalog_by_id(self) -> dict[int, ShopItem]:
        return {item.id: item for item in self._catalog}

    def open(self) -> None:
        cls()

        self._catalog = self._build_catalog()
        self.__dict__.pop('_catalog_by_id', None)

        self._roll_discount()

        print(
            f'{Colors.blue}🛒 {tr("shop_welcome")}{Colors.reset}\n'
            f'\n{tr("shop_balance")}: {Colors.yellow}'
            f'{fmt(self._player.balance)}{Colors.reset} {tr("coins")}.\n'
        )

        item = self._choose_item()

        if item is None:
            cls()
            return

        action = self._choose_action()

        if action is None:
            cls()
            return

        if action is ShopAction.BUY:
            self._buy(item)
        else:
            self._return(item)

    def _build_catalog(self) -> list[ShopItem]:
        player = self._player

        balance_price = (
            100 * 2**player.balance_multiplier if player.balance_multiplier < 5 else None
        )
        xp_price = 100 * 2**player.xp_multiplier if player.xp_multiplier < 5 else None
        mining_price = 300 * (player.mining_lvl + 1) if player.mining_lvl < 10 else None

        amulet_status = (
            f'{Colors.green}{tr("shop_purchased")}{Colors.reset}'
            if player.lucky_amulet
            else f'{Colors.red}{tr("shop_not_purchased")}{Colors.reset}'
        )
        potion_status = (
            f'{Colors.green}{tr("shop_purchased_f")}{Colors.reset}'
            if player.potion_luck
            else f'{Colors.red}{tr("shop_not_purchased_f")}{Colors.reset}'
        )
        ticket_status = (
            f'{Colors.green}{tr("shop_purchased")}{Colors.reset}'
            if player.lucky_ticket
            else f'{Colors.red}{tr("shop_not_purchased")}{Colors.reset}'
        )
        coffee_status = (
            f'{Colors.green}{tr("shop_purchased")}{Colors.reset}'
            if player.has_coffee
            else f'{Colors.red}{tr("shop_not_purchased")}{Colors.reset}'
        )

        catalog = [
            ShopItem(
                0,
                f'{tr("shop_buy_multiplier")} ({Colors.yellow}{player.balance_multiplier}{Colors.reset}/{Colors.yellow}5{Colors.reset})',
                balance_price,
                self._buy_balance_multiplier,
                partial(self._sell_multiplier, 'balance_multiplier', tr('shop_coin_bonus')),
            ),
            ShopItem(
                1,
                f'{tr("shop_xp_multiplier")} ({Colors.yellow}{player.xp_multiplier}{Colors.reset}/{Colors.yellow}5{Colors.reset})',
                xp_price,
                self._buy_xp_multiplier,
                partial(self._sell_multiplier, 'xp_multiplier', tr('shop_xp_bonus')),
            ),
            ShopItem(
                2,
                f'{tr("shop_amulet")} ({amulet_status})',
                300,
                partial(self._buy_flag, 'lucky_amulet', tr('shop_amulet_description')),
                partial(self._sell_flag, 'lucky_amulet', 150, tr('shop_amulet_name')),
            ),
            ShopItem(
                3,
                f'{tr("shop_mining")} ({tr("level")}: {Colors.yellow}{player.mining_lvl}{Colors.reset}/{Colors.yellow}10{Colors.reset})',
                mining_price,
                self._buy_mining,
                self._sell_mining,
            ),
            ShopItem(
                4,
                f'{tr("shop_potion")} ({potion_status})',
                500,
                partial(
                    self._buy_flag,
                    'potion_luck',
                    tr('shop_potion_description'),
                ),
                partial(self._sell_flag, 'potion_luck', 250, tr('shop_potion_name')),
            ),
            ShopItem(
                5,
                f'{tr("shop_ticket")} ({ticket_status})',
                400,
                partial(
                    self._buy_flag,
                    'lucky_ticket',
                    tr('shop_ticket_description'),
                ),
                partial(self._sell_flag, 'lucky_ticket', 200, tr('shop_ticket_name')),
            ),
            ShopItem(
                7, tr('shop_secret_case'), 2500, self._buy_secret_case, self._sell_secret_case
            ),
        ]

        if player.mining_lvl != 0:
            catalog.insert(
                6,
                ShopItem(
                    6,
                    f'{tr("shop_coffee")} ({coffee_status})',
                    700,
                    self._buy_coffee,
                    self._sell_coffee,
                ),
            )

        return catalog

    def _roll_discount(self) -> None:
        daily = self._ctx.daily
        now = datetime.now(UTC)

        if (daily.discount_item_id is not None and daily.discount_expires_at is not None) and (
            daily.discount_expires_at > now
        ):
            item = next(
                (
                    item
                    for item in self._catalog
                    if item.id == daily.discount_item_id and self._is_item_available(item)
                ),
                None,
            )

            if item is not None:
                print(
                    f'{Colors.purple}✨ {tr("shop_active_discount")}{Colors.reset}\n'
                    f'{Colors.green}{tr(f"shop_item_{item.id}")}{Colors.reset}\n'
                )
                return

        daily.discount_item_id = None
        daily.discount_expires_at = None

        if random.random() >= self.DISCOUNT_CHANCE:
            return

        available_items = [item for item in self._catalog if self._is_item_available(item)]

        if not available_items:
            return

        item = random.choice(available_items)

        daily.discount_item_id = item.id
        daily.discount_expires_at = now + timedelta(minutes=10)

        print(
            f'{Colors.purple}✨ {tr("shop_discount_announcement")}{Colors.reset}\n'
            f'{Colors.yellow}«{tr("shop_discount_quote")}»{Colors.reset}\n'
            f'🔥 {tr("shop_discount_label")} '
            f'{Colors.green}"{tr(f"shop_item_{item.id}")}"{Colors.reset}\n'
        )

    def _is_item_available(self, item: ShopItem) -> bool:
        player = self._player

        if item.price is None:
            return False

        if item.id == 2:
            return not player.lucky_amulet

        if item.id == 4:
            return not player.potion_luck

        if item.id == 5:
            return not player.lucky_ticket

        if item.id == 6:
            return not player.has_coffee

        if item.id == 7:
            return False

        if item.id == 3:
            return player.mining_lvl < 10

        return True

    def _choose_item(self) -> ShopItem | None:
        options = [
            Option(
                f'{item.name} — {self._price_label(item)}',
                item,
            )
            for item in self._catalog
        ]

        return ask_option(
            tr('shop_choose_item'),
            options,
            allow_cancel=True,
        )

    def _choose_action(self) -> ShopAction | None:
        action = ask_number(
            f'\n{tr("shop_choose_action")}',
            max=2,
            allow_cancel=True,
            cancel_on='3',
        )

        if action is None:
            return None

        return ShopAction(action)

    def _price_label(self, item: ShopItem) -> str:
        if item.price is None or (item.id != 7 and not self._is_item_available(item)):
            return f'{Colors.red}MAX{Colors.reset}'

        if self._has_active_discount(item.id):
            discounted = self._discounted_price(item.price)
            return (
                f'{Colors.red}{fmt(item.price)}{Colors.reset} -> '
                f'{Colors.green}{fmt(discounted)}{Colors.reset} {tr("coins")} '
                f'{Colors.yellow}% {tr("shop_discount_badge")} %{Colors.reset}'
            )

        return f'{Colors.yellow}{fmt(item.price)}{Colors.reset} {tr("coins")}'

    def _buy(self, item: ShopItem) -> None:
        if item.price is None:
            print(f'\n{Colors.yellow}{tr("shop_max_upgrade")}{Colors.reset}\n')
            return

        item.buy_handler(self._final_price(item))

    def _final_price(self, item: ShopItem) -> int:
        if item.price is None:
            return 0

        if self._has_active_discount(item.id):
            return self._discounted_price(item.price)

        return item.price

    def _discounted_price(self, price: int) -> int:
        return int(price * self.DISCOUNT_RATE)

    def _has_active_discount(self, item_id: int) -> bool:
        daily = self._ctx.daily

        return (
            daily.discount_item_id == item_id
            and daily.discount_expires_at is not None
            and daily.discount_expires_at > datetime.now(UTC)
        )

    def _return(self, item: ShopItem) -> None:
        item.sell_handler()

    def _check_funds(self, price: int) -> bool:
        if self._player.balance >= price:
            return True

        print(
            f'\n{Colors.red}{tr("shop_not_enough_coins")} '
            f'{fmt(price)} {tr("coins")}, '
            f'{tr("shop_you_have")} {fmt(self._player.balance)} '
            f'{tr("coins")}.{Colors.reset}\n'
        )
        return False

    def _already_bought(self) -> None:
        print(f'\n{Colors.yellow}{tr("shop_already_bought")}{Colors.reset}\n')

    def _not_bought(self, name: str) -> None:
        print(f'\n{Colors.red}{tr("shop_not_bought")} "{name}"!{Colors.reset}\n')

    def _buy_balance_multiplier(self, price: int) -> None:
        if not self._check_funds(price):
            return

        if not ask_confirmation(
            f'\n{tr("shop_upgrade_coins")} '
            f'{Colors.yellow}{fmt(price)} {tr("coins")}{Colors.reset}. '
            f'{tr("shop_buy_question")}'
        ):
            return

        self._player.balance -= price
        self._player.balance_multiplier += 1

        print(
            f'\n{Colors.green}{tr("shop_success")} '
            f'{fmt(price)} {tr("coins")}. '
            f'{tr("shop_your_multiplier")} '
            f'{self._player.balance_multiplier}x{Colors.reset}\n'
        )

    def _buy_xp_multiplier(self, price: int) -> None:
        if not self._check_funds(price):
            return

        if not ask_confirmation(
            f'\n{tr("shop_upgrade_xp")} '
            f'{Colors.yellow}{fmt(price)} {tr("coins")}{Colors.reset}. '
            f'{tr("shop_buy_question")}'
        ):
            return

        self._player.balance -= price
        self._player.xp_multiplier += 1

        print(
            f'\n{Colors.green}{tr("shop_success")} '
            f'{fmt(price)} {tr("coins")}. '
            f'{tr("shop_your_multiplier")} '
            f'{self._player.xp_multiplier}x{Colors.reset}\n'
        )

    def _buy_flag(self, attr: str, description: str, price: int) -> None:
        if getattr(self._player, attr):
            self._already_bought()
            return

        if not self._check_funds(price):
            return

        self._player.balance -= price

        setattr(self._player, attr, True)

        print(
            f'\n{Colors.green}{tr("shop_success")} '
            f'{fmt(price)} {tr("coins")}, '
            f'{tr("shop_flag_success")} {description}{Colors.reset}\n'
        )

    def _buy_mining(self, price: int) -> None:
        if not self._check_funds(price):
            return

        self._player.balance -= price
        self._player.mining_lvl += 1
        self._player.check_achievements()

        next_price = (
            tr('shop_max_upgrade_label')
            if self._player.mining_lvl == 10
            else f'{fmt(300 * (self._player.mining_lvl + 1))} {tr("coins")}.'
        )

        print(
            f'\n{Colors.green}{tr("shop_success")} '
            f'{fmt(price)} {tr("coins")}, '
            f'{tr("shop_mining")} '
            f'({tr("level")}: {self._player.mining_lvl})!'
            f'\n{tr("shop_next_upgrade")} {next_price}{Colors.reset}\n'
        )

    def _buy_coffee(self, price: int) -> None:
        if self._player.mining_lvl == 0:
            self._not_bought(tr('shop_coffee_no_mining'))
            return

        if self._player.has_coffee:
            self._already_bought()
            return

        if not self._check_funds(price):
            return

        if not ask_confirmation(f'\n{Colors.blue_dark}{tr("shop_coffee_confirm")}{Colors.reset}'):
            return

        print(f'\n{Colors.blue_dark}{tr("shop_coffee_quote")}{Colors.reset}')

        self._player.balance -= price
        self._player.has_coffee = True

        print(
            f'\n{Colors.green}{tr("shop_success")} '
            f'{fmt(price)} {tr("coins")}, '
            f'{tr("shop_coffee_success")}{Colors.reset}\n'
        )

    def _buy_secret_case(self, price: int) -> None:
        if not self._check_funds(price):
            return

        self._player.balance -= price

        win_money = random.choices(
            population=list(self.CASE_DROPS.keys()),
            weights=(50, 30, 15, 5),
            k=1,
        )[0]

        self._player.add_coins(win_money, apply_multipliers=False)

        print(f'\n{Colors.green}{tr("shop_case_purchased").format(price=fmt(price))}{Colors.reset}')

        print(f'\n{tr("shop_case_opening")} ', end='')

        time.sleep(1)

        print(
            f'{tr("shop_case_result").format(amount=fmt(win_money))}'
            f' {Colors.yellow}🔓{Colors.reset}'
        )

        print(tr(self.CASE_DROPS[win_money]))
        print()

    def _sell_multiplier(self, attr: str, name: str) -> None:
        if getattr(self._player, attr) != 5:
            self._not_bought(name)
            return

        setattr(self._player, attr, 1)

        self._player.add_coins(1500, apply_multipliers=False)

        print(
            f'\n{Colors.green}{tr("shop_sell_multiplier_success")} "{name}"! '
            f'{tr("shop_multiplier_refund")} '
            f'{fmt(1500)} {tr("coins")}!{Colors.reset}\n'
        )

    def _sell_flag(self, attr: str, refund: int, name: str) -> None:
        if not getattr(self._player, attr):
            self._not_bought(name)
            return

        setattr(self._player, attr, False)

        self._player.add_coins(refund, apply_multipliers=False)

        print(
            f'\n{Colors.green}{tr("shop_sell_success")} "{name}"! '
            f'{tr("shop_refund_added")} {fmt(refund)} '
            f'{tr("coins")}!{Colors.reset}\n'
        )

    def _sell_mining(self) -> None:
        if self._player.mining_lvl == 10:
            self._player.mining_lvl = 0
            self._player.add_coins(8250, apply_multipliers=False)

            if self._player.has_coffee:
                self._player.has_coffee = False
                self._player.add_coins(350, apply_multipliers=False)

                print(
                    f'\n{Colors.green}{tr("shop_coffee_returned")} 350 {tr("coins")}.{Colors.reset}'
                )

            print(
                f'\n{Colors.green}{tr("shop_sell_success")} '
                f'"{tr("shop_mining")}"! '
                f'{tr("shop_refund_added")} 8.250 {tr("coins")}!'
                f'{Colors.reset}\n'
            )

        elif 0 < self._player.mining_lvl < 10:
            print(
                f'\n{tr("shop_mining_partial_level")} '
                f'{Colors.yellow}{self._player.mining_lvl}'
                f'{tr("shop_mining_partial_explanation")} '
                f'(10 {tr("level_short")}), {tr("shop_mining_max_level")}{Colors.reset}'
            )

        else:
            self._not_bought(tr('shop_mining'))

    def _sell_coffee(self) -> None:
        if not self._player.has_coffee:
            self._not_bought(tr('shop_coffee'))
            return

        self._player.has_coffee = False
        self._player.add_coins(350, apply_multipliers=False)

        print(
            f'\n{Colors.green}{tr("shop_sell_success")} '
            f'"{tr("shop_coffee")}"! '
            f'{tr("shop_refund_added")} 350 {tr("coins")}!'
            f'{Colors.reset}\n'
        )

    def _sell_secret_case(self) -> None:
        print(f'\n{Colors.red}{tr("shop_secret_case_no_refund")}{Colors.reset}\n')
