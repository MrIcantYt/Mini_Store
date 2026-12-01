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
        1000: 'Вы получили небольшую награду.',
        2000: 'Неплохая находка!',
        3000: 'Отличный выигрыш!',
        5000: 'ДЖЕКПОТ! Редчайшая находка!',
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

        self._roll_discount()

        print(
            f'\n{Colors.blue}🛒 Добро пожаловать в Каталог Незнакомца!{Colors.reset}\n'
            f'\nВаш баланс: {Colors.yellow}{fmt(self._player.balance)} монет{Colors.reset}.\n'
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

        amulet_status = 'Куплен' if player.lucky_amulet else 'Не куплен'
        potion_status = 'Куплено' if player.potion_luck else 'Не куплено'
        ticket_status = 'Куплен' if player.lucky_ticket else 'Не куплен'
        coffee_status = 'Куплен' if player.has_coffee else 'Не куплен'

        catalog = [
            ShopItem(
                0,
                f'Множитель монет ({player.balance_multiplier}/5)',
                balance_price,
                self._buy_balance_multiplier,
                partial(self._sell_multiplier, 'balance_multiplier', 'x5 бонус к монетам'),
            ),
            ShopItem(
                1,
                f'Множитель опыта ({player.xp_multiplier}/5)',
                xp_price,
                self._buy_xp_multiplier,
                partial(self._sell_multiplier, 'xp_multiplier', 'x5 бонус к опыту'),
            ),
            ShopItem(
                2,
                f'Счастливый Амулет ({amulet_status})',
                300,
                partial(self._buy_flag, 'lucky_amulet', 'Счастливый Амулет (+1 жизнь)!'),
                partial(self._sell_flag, 'lucky_amulet', 150, 'Счастливый Амулет'),
            ),
            ShopItem(
                3,
                f'Майнинг-ферма (уровень {player.mining_lvl}/10)',
                mining_price,
                self._buy_mining,
                self._sell_mining,
            ),
            ShopItem(
                4,
                f'Зелье удачи ({potion_status})',
                500,
                partial(
                    self._buy_flag,
                    'potion_luck',
                    'Счастливое Зелье (Больше шансов в Казино)!',
                ),
                partial(self._sell_flag, 'potion_luck', 250, 'Зелье Удачи'),
            ),
            ShopItem(
                5,
                f'Счастливый тикет ({ticket_status})',
                400,
                partial(
                    self._buy_flag,
                    'lucky_ticket',
                    'Счастливый Тикет (Не вычитается жизнь при первой попытке)!',
                ),
                partial(self._sell_flag, 'lucky_ticket', 200, 'Счастливый Тикет'),
            ),
            ShopItem(7, 'Секретный кейс', 2500, self._buy_secret_case, self._sell_secret_case),
        ]

        if player.mining_lvl != 0:
            catalog.insert(
                6,
                ShopItem(
                    6,
                    f'Кофе ({coffee_status})',
                    700,
                    self._buy_coffee,
                    self._sell_coffee,
                ),
            )

        return catalog

    def _roll_discount(self) -> None:
        daily = self._ctx.daily
        now = datetime.now(UTC)

        # Проверяем существующую скидку.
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
                    f'{Colors.purple}✨ У вас действует скидка!{Colors.reset}\n'
                    f'{Colors.green}{item.name}{Colors.reset}'
                )
                return

        # Скидка закончилась или товар больше недоступен.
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
            f'{Colors.purple}✨ Загадочный Незнакомец хитро улыбается вам...{Colors.reset}\n'
            f'{Colors.yellow}«Сегодня твой счастливый день, приятель! Устраиваю распродажу!»{Colors.reset}\n'
            f'🔥 Временная скидка 20% на товар '
            f'{Colors.green}"{item.name}"{Colors.reset}'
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
        options = [Option(item.name, item) for item in self._catalog]
        return ask_option('Выберите товар для действия: ', options, allow_cancel=True)

    def _choose_action(self) -> ShopAction | None:
        action = ask_number(
            '\nКупить или вернуть? (1 или 2. 3 Для выхода): ',
            max=2,
            allow_cancel=True,
            cancel_on='3',
        )

        if action is None:
            return None

        return ShopAction(action)

    def _price_label(self, item: ShopItem) -> str:
        if item.price is None:
            return f'{Colors.red}MAX{Colors.reset} монет'

        if self._has_active_discount(item.id):
            discounted = self._discounted_price(item.price)
            return (
                f'{Colors.red}{fmt(item.price)}{Colors.reset} -> '
                f'{Colors.green}{fmt(discounted)}{Colors.reset} монет '
                f'{Colors.yellow}% СКИДКА! %{Colors.reset}'
            )

        return f'{fmt(item.price)} монет'

    def _buy(self, item: ShopItem) -> None:
        if item.price is None:
            print(
                f'\n{Colors.yellow}Вы уже имеете максимальный уровень прокачки этого улучшения!{Colors.reset}\n'
            )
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
            f'\n{Colors.red}Недостаточно монет! Нужно {fmt(price)} монет, а у вас {fmt(self._player.balance)} монет.{Colors.reset}\n'
        )
        return False

    def _already_bought(self) -> None:
        print(f'\n{Colors.yellow}Вы уже купили этот товар!{Colors.reset}\n')

    def _not_bought(self, name: str) -> None:
        print(f'\n{Colors.red}У вас не куплено "{name}"!{Colors.reset}\n')

    def _buy_balance_multiplier(self, price: int) -> None:
        if not self._check_funds(price):
            return

        if not ask_confirmation(
            f'\nУлучшение множителя монет обойдётся вам в {Colors.yellow}{fmt(price)} монет{Colors.reset}. Купить?'
        ):
            return

        self._player.balance -= price
        self._player.balance_multiplier += 1

        print(
            f'\n{Colors.green}Успешно! Списано {fmt(price)} монет. Ваш множитель монет {self._player.balance_multiplier}x{Colors.reset}\n'
        )

    def _buy_xp_multiplier(self, price: int) -> None:
        if not self._check_funds(price):
            return

        if not ask_confirmation(
            f'\nУлучшение множителя опыта обойдётся вам в {Colors.yellow}{fmt(price)} монет{Colors.reset}. Купить?'
        ):
            return

        self._player.balance -= price
        self._player.xp_multiplier += 1

        print(
            f'\n{Colors.green}Успешно! Списано {fmt(price)} монет. Ваш множитель опыта {self._player.xp_multiplier}x{Colors.reset}\n'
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
            f'\n{Colors.green}Успешно! Списано {fmt(price)} монет, теперь у вас есть {description}{Colors.reset}\n'
        )

    def _buy_mining(self, price: int) -> None:
        if not self._check_funds(price):
            return

        self._player.balance -= price
        self._player.mining_lvl += 1

        next_price = (
            'MAX прокачка.'
            if self._player.mining_lvl == 10
            else f'{fmt(300 * (self._player.mining_lvl + 1))} монет.'
        )

        print(
            f'\n{Colors.green}Успешно! Списано {fmt(price)} монет, теперь у вас есть Майнинг ферма (лвл: {self._player.mining_lvl})!'
            f'\nСледующая прокачка будет стоить: {next_price}{Colors.reset}\n'
        )

    def _buy_coffee(self, price: int) -> None:
        if self._player.mining_lvl == 0:
            self._not_bought('майнинг-ферма')
            return

        if self._player.has_coffee:
            self._already_bought()
            return

        if not self._check_funds(price):
            return

        if not ask_confirmation(
            f'\nНезнакомец: {Colors.blue_dark}Хм... Кофе? Ты уверен? Это не обычный напиток. Его аромат способен разогнать до предела любую электронику... Точно берешь?{Colors.reset}'
        ):
            return

        print(
            f'\nНезнакомец: {Colors.blue_dark}Отличный выбор. Твоя Майнинг-ферма скажет тебе спасибо. Работа пойдет в два раза быстрее!{Colors.reset}'
        )

        self._player.balance -= price
        self._player.has_coffee = True

        print(
            f'\n{Colors.green}Успешно! Списано {fmt(price)} монет, теперь у вас есть Кофе (Майнинг ускорен)!{Colors.reset}\n'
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

        print(
            f'\n{Colors.green}Успешно! Куплен Секретный кейс за {fmt(price)} монет.{Colors.reset}'
        )
        print('\nВы открываете кейс... ', end='')

        time.sleep(1)

        print(f'и внутри оказывается: {Colors.yellow}{fmt(win_money)} монет{Colors.reset}! 🔓')
        print(self.CASE_DROPS[win_money])
        print()

    def _sell_multiplier(self, attr: str, name: str) -> None:
        if getattr(self._player, attr) != 5:
            self._not_bought(name)
            return

        setattr(self._player, attr, 1)

        self._player.add_coins(1500, apply_multipliers=False)

        print(
            f'\n{Colors.green}Успешно! Вы вернули "{name}"! К вашему балансу было прибавлено 1.500 монет!{Colors.reset}\n'
        )

    def _sell_flag(self, attr: str, refund: int, name: str) -> None:
        if not getattr(self._player, attr):
            self._not_bought(name)
            return

        setattr(self._player, attr, False)

        self._player.add_coins(refund, apply_multipliers=False)

        print(
            f'\n{Colors.green}Успешно! Вы вернули "{name}"! К вашему балансу было прибавлено {fmt(refund)} монет!{Colors.reset}\n'
        )

    def _sell_mining(self) -> None:
        if self._player.mining_lvl == 10:
            self._player.mining_lvl = 0
            self._player.add_coins(8250, apply_multipliers=False)

            if self._player.has_coffee:
                self._player.has_coffee = False
                self._player.add_coins(350, apply_multipliers=False)

                print(f'\n{Colors.green}Кофе возвращено! Вы получили 350 монет.{Colors.reset}')

            print(
                f'\n{Colors.green}Успешно! Вы вернули "Майнинг-ферму"! '
                f'К вашему балансу было прибавлено 8.250 монет!{Colors.reset}\n'
            )

        elif 0 < self._player.mining_lvl < 10:
            print(
                f'\nНезнакомец: {Colors.blue}Хех, у тебя ферма всего '
                f'{Colors.yellow}{self._player.mining_lvl}-го уровня{Colors.blue}. '
                f'Мелкие долги по свету меня не интересуют. Разгони её до максимума '
                f'(10 LVL), вот тогда и поговорим о демонтаже!{Colors.reset}'
            )

        else:
            self._not_bought('Майнинг-ферма')

    def _sell_coffee(self) -> None:
        if not self._player.has_coffee:
            self._not_bought('Кофе')
            return

        self._player.has_coffee = False
        self._player.add_coins(350, apply_multipliers=False)

        print(
            f'\n{Colors.green}Успешно! Вы вернули "Кофе"! К вашему балансу было прибавлено 350 монет!{Colors.reset}\n'
        )

    def _sell_secret_case(self) -> None:
        print(f'\n{Colors.red}Ошибка! Секретный кейс нельзя вернуть!{Colors.reset}\n')
