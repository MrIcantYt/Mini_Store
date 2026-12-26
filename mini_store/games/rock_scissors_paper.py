import random

from mini_store.colors import Colors
from mini_store.translations import tr
from mini_store.utils import cls

from .abstract import AbstractGame


class RockScissorsPaperGame(AbstractGame):
    def play(self):
        cls()

        print(f'{Colors.yellow}{tr("rsp_title")}{Colors.reset}\n')

        ticket = self._player.lucky_ticket
        variants = [
            'камень',
            'ножницы',
            'бумага',
        ]
        life = (
            3
            + int(self._player.lucky_amulet)
            + int(self._player.has_secret_item('survival_charm'))
        )

        if ticket:
            life += 1
            print(
                f'{tr("rsp_lucky_ticket")} {Colors.yellow}+1{Colors.reset} {tr("rsp_extra_life")}\n'
            )

        while life > 0:
            user_choice = (
                input(
                    f'{tr("rsp_choose")} '
                    f'({tr("rsp_rock")}, '
                    f'{tr("rsp_scissors")}, '
                    f'{tr("rsp_paper")}): '
                )
                .lower()
                .strip()
            )

            choices = {
                tr('rsp_rock').lower(): 'камень',
                tr('rsp_scissors').lower(): 'ножницы',
                tr('rsp_paper').lower(): 'бумага',
            }

            if user_choice not in choices:
                print(f'\n{Colors.red}{tr("rsp_invalid_choice")} {Colors.reset}\n')
                continue

            user_choice = choices[user_choice]
            bot_choice = random.choice(variants)

            bot_translations = {
                'камень': 'rsp_rock',
                'ножницы': 'rsp_scissors',
                'бумага': 'rsp_paper',
            }

            print(
                f'\n{tr("rsp_bot_choice")} {Colors.yellow}{tr(bot_translations[bot_choice])}{Colors.reset}\n'
            )

            if (
                (user_choice == 'камень' and bot_choice == 'ножницы')
                or (user_choice == 'ножницы' and bot_choice == 'бумага')
                or (user_choice == 'бумага' and bot_choice == 'камень')
            ):
                luck = random.randint(1, 100)
                chance = 35 if self._player.potion_luck else 15
                if self._player.has_secret_item('luck_crystal'):
                    chance += 5
                if 'lucky' in self._player.achievements:
                    chance += 2
                is_win = luck <= min(chance, 100)

                self._player.record_game_win('rock_paper_scissors')
                reward = 25

                cls()

                if is_win:
                    reward *= 2
                    print(f'{tr("rsp_critical_win")}\n')

                print(
                    f'{Colors.green}{tr("rsp_victory")} '
                    f'{Colors.reset}\n'
                    f'{self._player.add_coins_and_xp(coins=reward, xp=reward)}\n'
                )

                return

            elif user_choice == bot_choice:
                print(f'{Colors.yellow}{tr("rsp_draw")} {Colors.reset}\n')

            else:
                life -= 1

                print(f'{tr("rsp_missed")} {life} {tr("rsp_lives_left")}\n')

                if life == 0:
                    cls()
                    print(f'{Colors.red}{tr("rsp_game_over")} {Colors.reset}\n')

        return
