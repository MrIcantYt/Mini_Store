from enum import Enum
from random import randint

from mini_store.colors import Colors
from mini_store.models.contract import ContractKind
from mini_store.translations import tr
from mini_store.utils import cls
from mini_store.utils.ask_functions import Option, ask_number, ask_option

from .abstract import AbstractGame


class Levels(Enum):
    easy = (15, 25, 'guess_easy', Colors.green)
    middle = (25, 50, 'guess_middle', Colors.yellow)
    hard = (50, 75, 'guess_hard', Colors.red)

    def __init__(
        self,
        to_range: int,
        win_base_reward: int,
        title: str,
        color: Colors,
    ):
        self.to_range = to_range
        self.win_reward = win_base_reward
        self.title_key = title
        self.color = color

    @property
    def title(self) -> str:
        return tr(self.title_key)


class GuessNumberGame(AbstractGame):
    def play(self):
        cls()

        print(f'{Colors.yellow}{tr("guess_title")}{Colors.reset}\n')

        level_choose = ask_option(
            f'{tr("guess_choose_level")}: ',
            [Option(level.title, level, color=level.color) for level in Levels],
        )

        if level_choose is None:
            cls()
            return

        guess_number = randint(1, level_choose.to_range)

        life = (
            3 + int(self._player.lucky_amulet) + int(self._player.has_secret_item('survival_charm'))
        )
        attempts = 0

        if self._player.lucky_ticket:
            life += 1

            print(
                f'\n{tr("guess_lucky_ticket")}\n'
                f'{tr("guess_total_lives")}: '
                f'{Colors.yellow}{life}{Colors.reset}'
            )

        if self._player.lucky_amulet:
            parity = tr('guess_even') if guess_number % 2 == 0 else tr('guess_odd')

            print(f'\n{tr("guess_number_parity")}: {Colors.yellow}{parity}{Colors.reset}')

        if self._player.has_secret_item('survival_charm'):
            midpoint = (level_choose.to_range + 1) // 2
            half_hint = (
                tr('guess_charm_half_low')
                if guess_number <= midpoint
                else tr('guess_charm_half_high')
            )

            print(f'\n{tr("guess_charm_hint").format(midpoint=midpoint, half=half_hint)}')

        print()

        while life > 0:
            user_number = ask_number(
                f'{tr("guess_enter_number")} (1-{level_choose.to_range}): ',
                max=level_choose.to_range,
            )

            if user_number is None:
                return

            attempts += 1
            life -= 1

            if user_number == guess_number:
                cls()

                self._ctx.daily.update_contract_progress(ContractKind.GUESS_NUMBER_WINS)

                if attempts <= 3:
                    self._ctx.daily.update_contract_progress(ContractKind.GUESS_NUMBER_FAST)

                if level_choose is Levels.hard:
                    self._ctx.daily.update_contract_progress(ContractKind.GUESS_NUMBER_HARD)

                self._player.record_game_win('guess_number')

                is_win = self._player.check_luck()
                reward = level_choose.win_reward

                if is_win:
                    reward *= 2

                    print(f'\n💥 {tr("guess_lucky_win")}')

                print(
                    f'\n🎉 {Colors.green}{tr("guess_congratulations")}'
                    f'{Colors.reset}\n'
                    f'{self._player.add_coins_and_xp(coins=reward, xp=reward)}\n'
                )
                break

            elif life == 0:
                cls()

                print(f'{Colors.red}{tr("guess_lost").format(number=guess_number)}{Colors.reset}\n')
                break

            else:
                hint = (
                    tr('guess_hint_lower')
                    if user_number > guess_number
                    else tr('guess_hint_higher')
                )

                print(
                    f'\n{tr("guess_number_is")} '
                    f'{Colors.yellow}{hint}{Colors.reset}! '
                    f'{tr("guess_lives_left")}: '
                    f'{Colors.yellow}{life}{Colors.reset}\n'
                )
