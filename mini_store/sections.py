__all__ = (
    'SectionFunc',
    'bank_menu',
    'change_language',
    'debug_menu',
    'easter_egg',
    'game',
    'game_exit',
    'merchant_contracts',
    'mining',
    'profile',
    'promocode',
    'reset',
    'shop',
)

import random
import sys
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Final

from mini_store.colors import Colors
from mini_store.db import Save
from mini_store.games import *
from mini_store.keyboard import is_pressed, wait
from mini_store.models import ContractKind, DailyContext, DailyContract, GameContext
from mini_store.shop import Shop
from mini_store.translations import get_text
from mini_store.utils import *

PROMO: Final[str] = 'MrIcant'

type SectionFunc = Callable[[GameContext], None]


def game(ctx: GameContext) -> None:
    cls()
    game_type: type[AbstractGame] | None = ask_option(
        'Выберите игру: ',
        [
            Option('Угадать число', GuessNumberGame),
            Option('Камень, ножницы, бумага', RockScissorsPaperGame),
            Option('Игровой автомат (Слоты)', SlotsGame),
            Option('Блекдежек (21 очко)', BlackjackGame),
            Option('Колесо Рулетки', RouletteGame),
            Option('Кости (Craps)', CrapsGame),
        ],
        allow_cancel=True,
    )

    if game_type is None:
        cls()
        return

    game: AbstractGame = game_type(ctx)
    game.play()


def shop(ctx: GameContext) -> None:
    Shop(ctx).open()


def profile(ctx: GameContext) -> None:
    cls()

    next_lvl_info = (
        f' ({get_text(ctx.player.language, "xp_to_next_level")} '
        f'{Colors.yellow}{fmt(ctx.player.next_lvl_xp_needed - ctx.player.xp)}'
        f'{Colors.reset} XP)\n'
        if ctx.player.lvl < 100
        else ' (MAX)\n'
    )

    print(
        f'\n--- {get_text(ctx.player.language, "profile_title")} ---\n'
        f'⭐ {get_text(ctx.player.language, "level")}: '
        f'{Colors.yellow}{ctx.player.lvl}{Colors.reset}{next_lvl_info}'
        f'📈 {get_text(ctx.player.language, "experience")}: '
        f'{Colors.yellow}{fmt(ctx.player.xp)}{Colors.reset} / '
        f'{Colors.yellow}{fmt(ctx.player.lvl * 100)}{Colors.reset} XP\n'
        f'💰 {get_text(ctx.player.language, "balance")}: '
        f'{Colors.yellow}{fmt(ctx.player.balance)}{Colors.reset} '
        f'{get_text(ctx.player.language, "coins")}'
    )

    print(
        f'\n{get_text(ctx.player.language, "multipliers")}:\n'
        f' - {get_text(ctx.player.language, "level_multiplier")} '
        f'{Colors.yellow}{ctx.player.level_multiplier:.1f}x{Colors.reset}\n'
        f' - {get_text(ctx.player.language, "balance_multiplier")} '
        f'{Colors.yellow}{ctx.player.balance_multiplier:.1f}x{Colors.reset}\n'
        f' - {get_text(ctx.player.language, "xp_multiplier")} '
        f'{Colors.yellow}{ctx.player.xp_multiplier:.1f}x{Colors.reset}\n'
    )

    print(get_text(ctx.player.language, 'purchased_items'))

    items = []

    if ctx.player.lucky_amulet:
        items.append(
            f' - {get_text(ctx.player.language, "lucky_amulet")} '
            f'{Colors.green}[{get_text(ctx.player.language, "extra_life")}]{Colors.reset}'
        )

    if ctx.player.potion_luck:
        items.append(
            f' - {get_text(ctx.player.language, "potion_luck")} '
            f'{Colors.green}[{get_text(ctx.player.language, "casino_luck")}]{Colors.reset}'
        )

    if ctx.player.lucky_ticket:
        items.append(
            f' - {get_text(ctx.player.language, "lucky_ticket")} '
            f'{Colors.green}[{get_text(ctx.player.language, "loss_protection")}]{Colors.reset}'
        )

    if ctx.player.mining_lvl > 0:
        msg = (
            f' - {get_text(ctx.player.language, "mining_farm")}: '
            f'{Colors.yellow}{ctx.player.mining_lvl} '
            f'{get_text(ctx.player.language, "level_short")}{Colors.reset}.'
        )

        if ctx.player.has_coffee:
            msg += (
                f' {Colors.blue}[{get_text(ctx.player.language, "coffee_boosted")}]{Colors.reset}'
            )

        items.append(msg)

    if not items:
        print(f'{Colors.red}{get_text(ctx.player.language, "empty_backpack")}{Colors.reset}')
    else:
        print('\n'.join(items))

    print(f'\n--- 📜 {get_text(ctx.player.language, "stranger_tasks")} ---\n')

    if ctx.player.quest_id == 1:
        print(
            f'{get_text(ctx.player.language, "task_1")}: '
            f'{Colors.blue}«{get_text(ctx.player.language, "first_steps")}»{Colors.reset}'
        )
        print(
            f'{get_text(ctx.player.language, "goal")}: '
            f'{get_text(ctx.player.language, "collect")} '
            f'{Colors.yellow}500 {get_text(ctx.player.language, "coins")}{Colors.reset}. '
            f'({get_text(ctx.player.language, "currently_have")}: '
            f'{Colors.yellow}{fmt(ctx.player.balance)} '
            f'{get_text(ctx.player.language, "coins")}{Colors.reset})'
        )

        if ctx.player.balance >= 500:
            ctx.player.quest_id = 2

            print(
                f'\n{Colors.green}'
                f'🎉 {get_text(ctx.player.language, "quest_completed")} '
                f'{get_text(ctx.player.language, "reward")}: +150 XP. '
                f'{get_text(ctx.player.language, "new_task_unlocked")}'
                f'{Colors.reset}'
            )

            ctx.player.add_xp(150)

        else:
            print(
                f'\n{Colors.red}'
                f'{get_text(ctx.player.language, "task_failed_collect")}'
                f'{Colors.reset}'
            )

    elif ctx.player.quest_id == 2:
        print(
            f'{get_text(ctx.player.language, "task_2")}: '
            f'{Colors.blue}«{get_text(ctx.player.language, "farm_boost")}»{Colors.reset}'
        )
        print(
            f'{get_text(ctx.player.language, "goal")}: '
            f'{get_text(ctx.player.language, "upgrade_mining")} '
            f'{Colors.yellow}3 {get_text(ctx.player.language, "level_short")}{Colors.reset} '
            f'{get_text(ctx.player.language, "or_more")}. '
            f'({get_text(ctx.player.language, "your_level")}: '
            f'{Colors.yellow}{ctx.player.mining_lvl} '
            f'{get_text(ctx.player.language, "level_short")}{Colors.reset})'
        )

        if ctx.player.mining_lvl >= 3:
            ctx.player.quest_id = 3

            print(
                f'\n{Colors.green}'
                f'🎉 {get_text(ctx.player.language, "quest_completed")} '
                f'{get_text(ctx.player.language, "reward")}: +1.000 '
                f'{get_text(ctx.player.language, "coins")}. '
                f'{get_text(ctx.player.language, "new_task_unlocked")}'
                f'{Colors.reset}'
            )

            ctx.player.add_coins(1000)

        else:
            print(
                f'\n{Colors.red}{get_text(ctx.player.language, "task_failed_mining")}{Colors.reset}'
            )

    elif ctx.player.quest_id == 3:
        print(
            f'{get_text(ctx.player.language, "task_3")}: '
            f'{Colors.blue}«{get_text(ctx.player.language, "lucky_tiktoker")}»{Colors.reset}'
        )
        print(
            f'{get_text(ctx.player.language, "goal")}: '
            f'{get_text(ctx.player.language, "play_slots")} '
            f'{Colors.yellow}5 {get_text(ctx.player.language, "times")}{Colors.reset}. '
            f'({get_text(ctx.player.language, "progress")}: '
            f'{Colors.yellow}{ctx.player.quest_progress} / 5{Colors.reset})'
        )

        if ctx.player.quest_progress >= 5:
            ctx.player.quest_id = 4
            ctx.player.quest_progress = 0

            print(
                f'\n{Colors.green}'
                f'🎉 {get_text(ctx.player.language, "all_tasks_completed")} '
                f'{get_text(ctx.player.language, "reward")}: +500 '
                f'{get_text(ctx.player.language, "coins")} '
                f'{get_text(ctx.player.language, "and")} +300 XP!'
                f'{Colors.reset}'
            )

            ctx.player.add_coins_and_xp(coins=500, xp=300)

        else:
            print(
                f'\n{Colors.red}'
                f'{get_text(ctx.player.language, "task_in_progress_casino")}'
                f'{Colors.reset}'
            )

    else:
        print(
            f'{Colors.yellow}'
            f'Незнакомец: {get_text(ctx.player.language, "contracts_finished")}'
            f'{Colors.reset}'
        )

    print('-' * 20)
    print(f'\n{get_text(ctx.player.language, "press_q_exit")}')

    wait('q')
    cls()


def change_language(ctx: GameContext) -> None:
    cls()

    print('Выберите язык / Choose language:')
    options = [
        Option('Русский', 'ru'),
        Option('English', 'en'),
    ]

    language = ask_option('> ', options, allow_cancel=True)

    if language is None:
        return

    ctx.player.language = language

    print('Язык изменён! / Language changed!')
    print('Нажмите "q" для выхода / Press "q" to return to menu')
    wait('q')
    cls()


def mining(ctx: GameContext) -> None:
    cls()

    if ctx.player.mining_lvl > 0:
        print(f'\n⛏️ {Colors.green}Майнинг-ферма запущена! [Нажмите Q для выхода]{Colors.reset}\n')

        while True:
            ctx.player.add_coins(3 * ctx.player.mining_lvl)

            print(
                f'Добыча... Ваш баланс: {Colors.yellow}{fmt(ctx.player.balance)}{Colors.reset} монет 💰',
                end='\r',
            )

            sleep_time = 0.5 if ctx.player.has_coffee else 1

            time.sleep(sleep_time)

            if is_pressed('q'):
                raise KeyboardInterrupt()

    else:
        print(f'\n{Colors.red}Сначала купите ферму в каталоге!{Colors.reset}\n')


def promocode(ctx: GameContext) -> None:
    cls()
    user_promo = input('\nВведите промокод: ').strip()

    if user_promo == PROMO:
        ctx.player.promo_used = True

        print(
            f'\n🎉 {Colors.green}Успешно, промокод был активирован!{Colors.reset}'
            f'\n{ctx.player.add_coins_and_xp(coins=50, xp=30)}\n'
        )

    else:
        print(f'\n{Colors.red}Промокод не верен! {Colors.reset}\n')


def game_exit(ctx: GameContext) -> None:
    ctx.db.upsert_save(Save(player=ctx.player, daily=ctx.daily))

    print('\nПрогресс сохранен! Прощайте, удачи вам! \n')

    sys.exit()


def reset(ctx: GameContext) -> None:
    if not ask_confirmation(
        f'\nНезнакомец: {Colors.blue_dark}Вы уверенны, что хотите сбросить весь свой прогресс?{Colors.reset}\n'
    ):
        return

    cls()
    print(f'\nНезнакомец: {Colors.blue_dark}Хорошо! Ваше решение принято.{Colors.reset}\n')

    ctx.player = ctx.db.reset_player(ctx.player)

    # TODO: when DailyContext will be field of Player, remove this
    ctx.daily = DailyContext()


def easter_egg(ctx: GameContext) -> None:
    cls()

    if not ctx.player.secret_used:
        print(
            f'\n{Colors.green}Успешно! Вы нашли пасхалку!{Colors.reset}\n'
            f'\n{ctx.player.add_coins(100)}\n'
        )

        ctx.player.secret_used = True

    else:
        print(f'\n{Colors.red}Ошибка 666! Вы уже нашли пасхалку!{Colors.reset}\n')


def debug_menu(ctx: GameContext) -> None:
    cls()

    print('=== Debug menu ===\n')

    action_choose = ask_option(
        'Выберите действие: ',
        [
            Option('Добавить монет', 1),
            Option('Добавить опыта', 2),
            Option('Установить уровень', 3),
        ],
        allow_cancel=True,
    )

    cls()

    if action_choose is None:
        return

    match action_choose:
        case 1:
            amount = ask_number('Сколько монет добавить: ')

            if amount is None:
                return

            print(ctx.player.add_coins(amount, False))

        case 2:
            amount = ask_number('Сколько опыта добавить: ')

            if amount is None:
                return

            print(ctx.player.add_xp(amount, False))

        case 3:
            level: int | None = ask_number('Какой уровень установить: ')

            if level is None:
                return

            set_lvl = min(level, 100)
            ctx.player.lvl = set_lvl

            print(f'Был установлен {set_lvl} уровень.')


def bank_menu(ctx: GameContext) -> None:
    cls()

    print(f'\n{Colors.blue}=== 🏦 Инвестиции Незнакомца ==={Colors.reset}')
    print(
        f'\n{Colors.yellow}Правила{Colors.reset}: Сложный процент ({Colors.yellow}+10%{Colors.reset}) начисляется каждые 3 сыгранных раунда в Блекджек.'
    )

    if ctx.player.bank_deposit > 0:
        print(
            f'\nВаш текущий вклад: {Colors.yellow}{fmt(ctx.player.bank_deposit)}{Colors.reset} монет.'
        )

    else:
        print('\nУ вас пока нет активных вкладов.')

    action = ask_option(
        'Выберите действие: ',
        [
            Option(
                f'Положить монеты на депозит (Ваш баланс: {Colors.yellow}{fmt(ctx.player.balance)}{Colors.reset} монет)',
                1,
            ),
            Option('Снять все деньги с депозита', 2),
        ],
        allow_cancel=True,
        cancel_on='3',
    )

    if action is None:
        cls()
        return

    match action:
        case 1:
            try:
                dep_input = input("\nВведите сумму для вклада или 'all'/'все': ").strip().lower()

                if dep_input in ('all', 'все'):
                    dep_amount = ctx.player.balance
                else:
                    dep_amount = int(dep_input)

                if 0 < dep_amount <= ctx.player.balance:
                    ctx.player.balance -= dep_amount
                    ctx.player.bank_deposit += dep_amount

                    print(
                        f'\n{Colors.green}✅ Вы успешно инвестировали {fmt(dep_amount)} монет!{Colors.reset}\n'
                    )
                else:
                    print(f'\n{Colors.red}Ошибка! Некорректная сумма.{Colors.reset}\n')

            except ValueError:
                print(f'\n{Colors.red}Ошибка ввода.{Colors.reset}\n')

        case 2:
            if ctx.player.bank_deposit > 0:
                withdrawn = ctx.player.bank_deposit

                ctx.player.add_coins(withdrawn)
                ctx.player.bank_deposit = 0
                ctx.player.bank_turns = 0

                print(
                    f'\n{Colors.green}💰 Вы сняли весь свой вклад: {fmt(withdrawn)} монет!{Colors.reset}\n'
                )

            else:
                print(f'\n{Colors.red}У вас нет денег на депозите!{Colors.reset}\n')


def _time_until_midnight(now: datetime) -> str:
    """Return formated time to midnight."""
    midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    time_left = midnight - now
    hours, remainder = divmod(int(time_left.total_seconds()), 3600)
    minutes, _ = divmod(remainder, 60)

    return f'{hours:2d}ч {minutes:02d}м'


def merchant_contracts(ctx: GameContext):

    cls()

    print(f'\n {Colors.yellow}== 📅 Ежедневные Контракты Торговца =={Colors.reset}\n')

    now = datetime.now().astimezone()
    today = now.date()
    timer_str = _time_until_midnight(now)

    if ctx.daily.contract is None or ctx.daily.contract.last_update_date != today:
        today_kind = random.choice(tuple(ContractKind))
        target_value = random.randint(*today_kind.value.progress_range)

        ctx.daily.contract = DailyContract(
            today_kind,
            target_value,
            last_update_date=today,
        )

        print(
            f'{Colors.blue}🛒 Торговец обновил ассортимент контрактов на сегодня!{Colors.reset}\n'
        )

    contract = ctx.daily.contract
    assert contract is not None

    print(f'🕒 Время до обновления контракта: {Colors.red}{timer_str}{Colors.reset}')
    print(f'📜 Задание: {Colors.yellow}{contract.text}{Colors.reset}')

    if contract.completed:
        print(
            f'📊 Прогресс: [{Colors.green}ВЫПОЛНЕНО{Colors.reset}] ({contract.progress}/{contract.target})'
        )
        print('🎉 Вы уже забрали награду за этот контракт!')

    else:
        print(f'📊 Прогресс: {Colors.blue}{contract.progress}/{contract.target}{Colors.reset}')
        print(
            f'💰 Награда за выполнение: {Colors.yellow}{fmt(contract.reward)}{Colors.reset} монет'
        )

        if contract.progress >= contract.target:
            print(f'\n{Colors.green}⭐ Контракт выполнен! Торговец готов заплатить. {Colors.reset}')

            if ask_confirmation('\nЗабрать награду?'):
                ctx.player.add_coins(contract.reward)
                contract.completed = True

                print(
                    f'\n💰 {Colors.green}Вы получили {fmt(contract.reward)} монет от Торговца!{Colors.reset}'
                )

        else:
            print('\nВозвращайтесь за наградой, когда выполните условия контракта.')

    input('\nНажмите Enter, чтобы вернуться в меню...')

    print()

    cls()
