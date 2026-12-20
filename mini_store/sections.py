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
from mini_store.translations import LanguageEnum, set_language, tr
from mini_store.utils import *

PROMO: Final[str] = 'MrIcant'

type SectionFunc = Callable[[GameContext], None]


def game(ctx: GameContext) -> None:
    cls()
    game_type: type[AbstractGame] | None = ask_option(
        tr('sections_choose_game'),
        [
            Option(tr('sections_game_guess_number'), GuessNumberGame),
            Option(tr('sections_game_rps'), RockScissorsPaperGame),
            Option(tr('sections_game_slots'), SlotsGame),
            Option(tr('sections_game_blackjack'), BlackjackGame),
            Option(tr('sections_game_roulette'), RouletteGame),
            Option(tr('sections_game_craps'), CrapsGame),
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
        f' ({tr("xp_to_next_level")} '
        f'{Colors.yellow}{fmt(ctx.player.next_lvl_xp_needed - ctx.player.xp)}'
        f'{Colors.reset} XP)\n'
        if ctx.player.lvl < 100
        else f' ({tr("sections_max_level")})\n'
    )

    print(
        f'\n--- {tr("profile_title")} ---\n'
        f'⭐ {tr("level")}: '
        f'{Colors.yellow}{ctx.player.lvl}{Colors.reset}{next_lvl_info}'
        f'📈 {tr("experience")}: '
        f'{Colors.yellow}{fmt(ctx.player.xp)}{Colors.reset} / '
        f'{Colors.yellow}{fmt(ctx.player.lvl * 100)}{Colors.reset} XP\n'
        f'💰 {tr("balance")}: '
        f'{Colors.yellow}{fmt(ctx.player.balance)}{Colors.reset} '
        f'{tr("coins")}'
    )

    print(
        f'\n{tr("multipliers")}:\n'
        f' - {tr("level_multiplier")} '
        f'{Colors.yellow}{ctx.player.level_multiplier:.1f}x{Colors.reset}\n'
        f' - {tr("balance_multiplier")} '
        f'{Colors.yellow}{ctx.player.balance_multiplier:.1f}x{Colors.reset}\n'
        f' - {tr("xp_multiplier")} '
        f'{Colors.yellow}{ctx.player.xp_multiplier:.1f}x{Colors.reset}\n'
    )

    print(tr('purchased_items'))

    items = []

    if ctx.player.lucky_amulet:
        items.append(f' - {tr("lucky_amulet")} {Colors.green}[{tr("extra_life")}]{Colors.reset}')

    if ctx.player.potion_luck:
        items.append(f' - {tr("potion_luck")} {Colors.green}[{tr("casino_luck")}]{Colors.reset}')

    if ctx.player.lucky_ticket:
        items.append(
            f' - {tr("lucky_ticket")} {Colors.green}[{tr("loss_protection")}]{Colors.reset}'
        )

    if ctx.player.mining_lvl > 0:
        msg = (
            f' - {tr("mining_farm")}: '
            f'{Colors.yellow}{ctx.player.mining_lvl} '
            f'{tr("level_short")}{Colors.reset}.'
        )

        if ctx.player.has_coffee:
            msg += f' {Colors.blue}[{tr("coffee_boosted")}]{Colors.reset}'

        items.append(msg)

    if not items:
        print(f'{Colors.red}{tr("empty_backpack")}{Colors.reset}')
    else:
        print('\n'.join(items))

    print(f'\n--- 📜 {tr("stranger_tasks")} ---\n')

    if ctx.player.quest_id == 1:
        print(f'{tr("task_1")}: {Colors.blue}«{tr("first_steps")}»{Colors.reset}')
        print(
            f'{tr("goal")}: '
            f'{tr("collect")} '
            f'{Colors.yellow}500 {tr("coins")}{Colors.reset}. '
            f'({tr("currently_have")}: '
            f'{Colors.yellow}{fmt(ctx.player.balance)} '
            f'{tr("coins")}{Colors.reset})'
        )

        if ctx.player.balance >= 500:
            ctx.player.quest_id = 2

            print(
                f'\n{Colors.green}'
                f'🎉 {tr("quest_completed")} '
                f'{tr("reward")}: +150 XP. '
                f'{tr("new_task_unlocked")}'
                f'{Colors.reset}'
            )

            ctx.player.add_xp(150)

        else:
            print(f'\n{Colors.red}{tr("task_failed_collect")}{Colors.reset}')

    elif ctx.player.quest_id == 2:
        print(f'{tr("task_2")}: {Colors.blue}«{tr("farm_boost")}»{Colors.reset}')
        print(
            f'{tr("goal")}: '
            f'{tr("upgrade_mining")} '
            f'{Colors.yellow}3 {tr("level_short")}{Colors.reset} '
            f'{tr("or_more")}. '
            f'({tr("your_level")}: '
            f'{Colors.yellow}{ctx.player.mining_lvl} '
            f'{tr("level_short")}{Colors.reset})'
        )

        if ctx.player.mining_lvl >= 3:
            ctx.player.quest_id = 3

            print(
                f'\n{Colors.green}'
                f'🎉 {tr("quest_completed")} '
                f'{tr("reward")}: +1.000 '
                f'{tr("coins")}. '
                f'{tr("new_task_unlocked")}'
                f'{Colors.reset}'
            )

            ctx.player.add_coins(1000)

        else:
            print(f'\n{Colors.red}{tr("task_failed_mining")}{Colors.reset}')

    elif ctx.player.quest_id == 3:
        print(f'{tr("task_3")}: {Colors.blue}«{tr("lucky_tiktoker")}»{Colors.reset}')
        print(
            f'{tr("goal")}: '
            f'{tr("play_slots")} '
            f'{Colors.yellow}5 {tr("times")}{Colors.reset}. '
            f'({tr("progress")}: '
            f'{Colors.yellow}{ctx.player.quest_progress} / 5{Colors.reset})'
        )

        if ctx.player.quest_progress >= 5:
            ctx.player.quest_id = 4
            ctx.player.quest_progress = 0

            print(
                f'\n{Colors.green}'
                f'🎉 {tr("all_tasks_completed")} '
                f'{tr("reward")}: +500 '
                f'{tr("coins")} '
                f'{tr("and")} +300 XP!'
                f'{Colors.reset}'
            )

            ctx.player.add_coins_and_xp(coins=500, xp=300)

        else:
            print(f'\n{Colors.red}{tr("task_in_progress_casino")}{Colors.reset}')

    else:
        print(f'{Colors.yellow}{tr("sections_stranger")}: {tr("contracts_finished")}{Colors.reset}')

    print('-' * 20)
    print(f'\n{tr("press_q_exit")}')

    wait('q')
    cls()


def change_language(ctx: GameContext) -> None:
    cls()

    print(tr('sections_choose_language'))

    options = [
        Option('Русский', LanguageEnum.RU),
        Option('English', LanguageEnum.EN),
    ]

    language = ask_option('> ', options, allow_cancel=True)

    if language is None:
        return

    ctx.player.language = language
    set_language(language)

    print(tr('sections_language_changed'))
    print(tr('sections_press_q_return'))
    wait('q')
    cls()


def mining(ctx: GameContext) -> None:
    cls()

    if ctx.player.mining_lvl > 0:
        print(f'\n⛏️ {Colors.green}{tr("sections_mining_started")}{Colors.reset}\n')

        while True:
            ctx.player.add_coins(3 * ctx.player.mining_lvl)

            print(
                f'{tr("sections_mining_progress")}: '
                f'{Colors.yellow}{fmt(ctx.player.balance)}'
                f'{Colors.reset} {tr("coins")} 💰',
                end='\r',
            )

            sleep_time = 0.5 if ctx.player.has_coffee else 1
            time.sleep(sleep_time)

            if is_pressed('q'):
                raise KeyboardInterrupt()

    else:
        print(f'\n{Colors.red}{tr("sections_buy_farm_first")}{Colors.reset}\n')


def promocode(ctx: GameContext) -> None:
    cls()
    user_promo = input(f'{tr("sections_enter_promo")}: ').strip()

    if user_promo == PROMO:
        ctx.player.promo_used = True

        print(
            f'\n🎉 {Colors.green}'
            f'{tr("sections_promo_activated")}'
            f'{Colors.reset}'
            f'\n{ctx.player.add_coins_and_xp(coins=50, xp=30)}\n'
        )

    else:
        print(f'\n{Colors.red}{tr("sections_promo_invalid")}{Colors.reset}\n')


def game_exit(ctx: GameContext) -> None:
    ctx.db.upsert_save(Save(player=ctx.player, daily=ctx.daily))

    print(f'\n{tr("sections_progress_saved")}\n')

    sys.exit()


def reset(ctx: GameContext) -> None:
    if not ask_confirmation(f'\n{tr("sections_reset_confirmation")}\n'):
        return

    cls()
    print(f'\n{tr("sections_reset_accepted")}\n')

    ctx.player = ctx.db.reset_player(ctx.player)
    set_language(ctx.player.language)

    # TODO: when DailyContext will be field of Player, remove this
    ctx.daily = DailyContext()


def easter_egg(ctx: GameContext) -> None:
    cls()

    if not ctx.player.secret_used:
        print(
            f'\n{Colors.green}'
            f'{tr("sections_easter_found")}'
            f'{Colors.reset}\n'
            f'\n{ctx.player.add_coins(100)}\n'
        )

        ctx.player.secret_used = True

    else:
        print(f'\n{Colors.red}{tr("sections_easter_already_found")}{Colors.reset}\n')


def debug_menu(ctx: GameContext) -> None:
    cls()

    print(f'=== {tr("sections_debug_menu")} ===\n')

    action_choose = ask_option(
        tr('sections_choose_action'),
        [
            Option(tr('sections_add_coins'), 1),
            Option(tr('sections_add_xp'), 2),
            Option(tr('sections_set_level'), 3),
        ],
        allow_cancel=True,
    )

    cls()

    if action_choose is None:
        return

    match action_choose:
        case 1:
            amount = ask_number(tr('sections_how_many_coins'))

            if amount is None:
                return

            print(ctx.player.add_coins(amount, False))

        case 2:
            amount = ask_number(tr('sections_how_much_xp'))

            if amount is None:
                return

            print(ctx.player.add_xp(amount, False))

        case 3:
            level: int | None = ask_number(tr('sections_which_level'))

            if level is None:
                return

            set_lvl = min(level, 100)
            ctx.player.lvl = set_lvl

            print(tr('sections_level_set').format(level=set_lvl))


def bank_menu(ctx: GameContext) -> None:
    cls()

    print(f'\n{Colors.blue}=== 🏦 {tr("sections_bank_title")} ==={Colors.reset}')

    print(
        f'\n{Colors.yellow}{tr("sections_bank_rules")}{Colors.reset}: '
        f'{tr("sections_bank_interest")} '
        f'{Colors.yellow}+10%{Colors.reset} '
        f'{tr("sections_bank_every_three_rounds")}'
    )

    if ctx.player.bank_deposit > 0:
        print(
            f'\n{tr("sections_current_deposit")}: '
            f'{Colors.yellow}{fmt(ctx.player.bank_deposit)}'
            f'{Colors.reset} {tr("coins")}.'
        )
    else:
        print(f'\n{tr("sections_no_deposits")}')

    action = ask_option(
        tr('sections_choose_action'),
        [
            Option(
                tr('sections_deposit_coins').format(
                    balance=f'{Colors.yellow}{fmt(ctx.player.balance)}{Colors.reset} {tr("coins")}'
                ),
                1,
            ),
            Option(tr('sections_withdraw_deposit'), 2),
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
                dep_input = input(f'\n{tr("sections_enter_deposit_amount")}').strip().lower()

                if dep_input in ('all', 'все'):
                    dep_amount = ctx.player.balance
                else:
                    dep_amount = int(dep_input)

                if 0 < dep_amount <= ctx.player.balance:
                    ctx.player.balance -= dep_amount
                    ctx.player.bank_deposit += dep_amount

                    print(
                        f'\n{Colors.green}✅ '
                        f'{tr("sections_deposit_success").format(amount=fmt(dep_amount))}'
                        f'{Colors.reset}\n'
                    )
                else:
                    print(f'\n{Colors.red}{tr("sections_invalid_amount")}{Colors.reset}\n')

            except ValueError:
                print(f'\n{Colors.red}{tr("sections_input_error")}{Colors.reset}\n')

        case 2:
            if ctx.player.bank_deposit > 0:
                withdrawn = ctx.player.bank_deposit

                ctx.player.add_coins(withdrawn)
                ctx.player.bank_deposit = 0
                ctx.player.bank_turns = 0

                print(
                    f'\n{Colors.green}💰 '
                    f'{tr("sections_withdraw_success").format(amount=fmt(withdrawn))}'
                    f'{Colors.reset}\n'
                )

            else:
                print(f'\n{Colors.red}{tr("sections_no_money_to_withdraw")}{Colors.reset}\n')


def _time_until_midnight(now: datetime) -> str:
    """Return formatted time to midnight."""
    midnight = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    time_left = midnight - now
    hours, remainder = divmod(int(time_left.total_seconds()), 3600)
    minutes, _ = divmod(remainder, 60)

    return tr('sections_time_left').format(hours=hours, minutes=minutes)


def merchant_contracts(ctx: GameContext):
    cls()

    print(f'\n{Colors.yellow}== 📅 {tr("sections_daily_contracts")} =={Colors.reset}\n')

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

        print(f'{Colors.blue}🛒 {tr("sections_contracts_updated")}{Colors.reset}\n')

    contract = ctx.daily.contract
    assert contract is not None

    print(f'🕒 {tr("sections_time_until_update")}: {Colors.red}{timer_str}{Colors.reset}')
    print(f'📜 {tr("sections_task")}: {Colors.yellow}{contract.text}{Colors.reset}')

    if contract.completed:
        print(
            f'📊 {tr("sections_progress")}: '
            f'[{Colors.green}{tr("sections_completed")}{Colors.reset}] '
            f'({contract.progress}/{contract.target})'
        )
        print(tr('sections_contract_reward_claimed'))

    else:
        print(
            f'📊 {tr("sections_progress")}: '
            f'{Colors.blue}{contract.progress}/{contract.target}'
            f'{Colors.reset}'
        )
        print(
            f'💰 {tr("sections_contract_reward")}: '
            f'{Colors.yellow}{fmt(contract.reward)}'
            f'{Colors.reset} {tr("coins")}'
        )

        if contract.progress >= contract.target:
            print(f'\n{Colors.green}⭐ {tr("sections_contract_completed")}{Colors.reset}')

            if ask_confirmation(tr('sections_claim_reward')):
                ctx.player.add_coins(contract.reward)
                contract.completed = True

                print(
                    f'\n💰 {Colors.green}'
                    f'{tr("sections_contract_received").format(amount=fmt(contract.reward))}'
                    f'{Colors.reset}'
                )

        else:
            print(f'\n{tr("sections_return_when_completed")}')

    input(f'\n{tr("sections_press_enter_return")}')

    print()
    cls()
