import random
import time

from mini_store.colors import Colors
from mini_store.translations import get_language, tr
from mini_store.utils import cls, fmt
from mini_store.utils.ask_functions import Option, ask_option

from .abstract import AbstractGame


class RouletteGame(AbstractGame):
    def play(self) -> None:
        cls()

        print(f'{Colors.yellow}{tr("roulette_title")}{Colors.reset}\n')

        user_input = (
            input(
                tr('roulette_bet_prompt').format(
                    balance=f'{Colors.yellow}{fmt(self._player.balance)}{Colors.reset}'
                )
            )
            .strip()
            .lower()
        )

        print()

        if user_input == ('все' if get_language() == 'ru' else 'all'):
            bet = self._player.balance

        elif not user_input.isdigit():
            cls()
            print(f'{Colors.red}{tr("roulette_invalid_bet")}{Colors.reset}\n')
            return

        else:
            bet = int(user_input)

        if bet <= 0:
            cls()
            print(f'{Colors.red}{tr("roulette_invalid_amount")}{Colors.reset}\n')
            return

        if bet > self._player.balance:
            cls()
            print(f'{Colors.red}{tr("roulette_insufficient_balance")}{Colors.reset}')
            return

        bet_option = ask_option(
            tr('roulette_choose_bet'),
            [
                Option(
                    f'{Colors.red}{tr("roulette_bet_red")}{Colors.reset}',
                    'красное',
                ),
                Option(tr('roulette_bet_black'), 'черное'),
                Option(
                    f'{Colors.green}{tr("roulette_bet_zero")}{Colors.reset}',
                    'зеро',
                ),
            ],
        )

        if bet_option is None:
            return

        bet_option = {
            'красное': 'red',
            'черное': 'black',
            'чёрное': 'black',
            'зеро': 'zero',
        }.get(bet_option, bet_option)

        self._player.balance -= bet

        print(f'\n{tr("roulette_bet_accepted")}')
        time.sleep(0.5)
        print(' [ . ]', end='', flush=True)
        time.sleep(0.5)
        print(' [ .. ]', end='', flush=True)
        time.sleep(0.5)
        print(' [ ... ]\n')
        time.sleep(0.5)

        wheel_result = random.randint(0, 36)

        if (
            self._player.potion_luck
            and bet_option in ('red', 'black')
            and random.randint(1, 100) <= (40 if self._player.has_secret_item('luck_crystal') else 35)
        ):
            winning_color = bet_option
            wheel_result = 2 if winning_color == 'red' else 1
        elif wheel_result == 0:
            winning_color = 'zero'
        elif wheel_result % 2 == 0:
            winning_color = 'red'
        else:
            winning_color = 'black'

        color_data = {
            'zero': (tr('roulette_zero'), Colors.green),
            'red': (tr('roulette_red'), Colors.red),
            'black': (tr('roulette_black'), Colors.reset),
        }

        color_name, color = color_data[winning_color]

        print(
            f'{tr("roulette_landed")}: {color}[ {wheel_result} {color_name.upper()} ]{Colors.reset}'
        )

        time.sleep(0.4)

        if bet_option == winning_color:
            self._player.record_game_win('roulette')
            if bet_option == 'zero':
                multiplier = 35
                reward_xp = 250
                print(f'\n{Colors.green}{tr("roulette_jackpot")}{Colors.reset}')
            else:
                multiplier = 2
                reward_xp = 30
                print(f'\n{Colors.green}{tr("roulette_win_message")}{Colors.reset}')

            reward_coins = int(bet * multiplier)
            print(f'{self._player.add_coins_and_xp(coins=reward_coins, xp=reward_xp)}\n')
        else:
            print(f'\n{Colors.red}{tr("roulette_lose")}{Colors.reset}\n')
