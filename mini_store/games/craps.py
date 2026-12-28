import random
from time import sleep

from mini_store.colors import Colors
from mini_store.models import ContractKind
from mini_store.translations import get_language, tr
from mini_store.utils import ask_confirmation, cls, fmt

from .abstract import AbstractGame


class CrapsGame(AbstractGame):
    def _roll_dice_get_total(self) -> int:
        print(f'\n{tr("craps_shaking_dice")}')

        sleep(0.8)

        dice = random.choices(range(1, 7), k=2)
        total = sum(dice)

        print(
            f'\n{tr("craps_roll_result")}: '
            f'{Colors.yellow}[ {dice[0]} ] [ {dice[1]} ]{Colors.reset} '
            f'-> {Colors.blue}{total} {tr("craps_points")}{Colors.reset}'
        )

        if total == 12 and self._ctx.daily.update_contract_progress(ContractKind.CRAPS_SCORE):
            print(f'\n{Colors.green}{tr("craps_contract_sixes")}{Colors.reset}')

        if total == 7 and self._ctx.daily.update_contract_progress(ContractKind.CRAPS_SEVEN):
            print(f'\n{Colors.green}{tr("craps_contract_seven")}{Colors.reset}')

        return total

    def play(self):
        cls()

        print(f'{Colors.yellow}{tr("craps_title")}{Colors.reset}\n')

        user_input = (
            input(
                tr('craps_enter_bet').format(
                    balance=f'{Colors.yellow}{fmt(self._player.balance)}{Colors.reset}'
                )
            )
            .strip()
            .lower()
        )

        try:
            if user_input == ('все' if get_language() == 'ru' else 'all'):
                money_player = self._player.balance
            else:
                money_player = int(user_input)

        except ValueError:
            cls()
            print(f'{Colors.red}{tr("craps_invalid_bet")}{Colors.reset}\n')
            return

        if money_player <= 0:
            cls()
            print(
                f'{Colors.red}{tr("craps_invalid_amount").format(amount=fmt(money_player))}'
                f'{Colors.reset}\n'
            )
            return

        elif money_player > self._player.balance:
            cls()
            print(f'{Colors.red}{tr("craps_insufficient_balance")}{Colors.reset}\n')
            return

        self._player.balance -= money_player

        print(f'\n{Colors.blue}--- {tr("craps_first_round")} ---{Colors.reset}')

        input(f'\n{tr("craps_press_enter")}')

        total = self._roll_dice_get_total()

        if total in (7, 11):
            reward_money = int(money_player * 1.5)
            reward_xp = 25

            print(f'\n🎉 {Colors.green}{tr("craps_natural_win").format(total=total)}{Colors.reset}')
            print(
                self._player.add_coins_and_xp(
                    coins=reward_money,
                    xp=reward_xp,
                )
            )

            self._player.record_game_win('craps')
            self._ctx.daily.update_contract_progress(ContractKind.CRAPS_WINS)

            print()
            return

        elif total in (2, 3, 12):
            print(
                f'\n💥 {Colors.red}{tr("craps_natural_loss").format(total=total)}{Colors.reset}\n'
            )
            return

        point = total

        print(f'\n📌 {Colors.purple}{tr("craps_point_set").format(point=point)}{Colors.reset}')
        print(
            tr('craps_point_rules').format(
                point=f'{Colors.yellow}{point}{Colors.reset}',
                seven=f'{Colors.red}7{Colors.reset}',
            )
        )

        roll_count = 1

        while True:
            roll_count += 1

            print(
                f'\n{Colors.blue}'
                f'--- {tr("craps_roll_number").format(number=roll_count)} ---'
                f'{Colors.reset}'
            )

            if not ask_confirmation(tr('craps_continue_prompt')):
                refund = int(money_player / 2)
                self._player.add_coins(refund)

                print(
                    f'\n{Colors.yellow}🏳️ '
                    f'{tr("craps_surrender").format(refund=fmt(refund))}'
                    f'{Colors.reset}\n'
                )
                return

            total = self._roll_dice_get_total()

            if total == point:
                reward_money = int(money_player * 1.5)
                reward_xp = 25

                print(
                    f'\n🎉 {Colors.green}{tr("craps_point_win").format(point=point)}{Colors.reset}'
                )
                print(
                    self._player.add_coins_and_xp(
                        coins=reward_money,
                        xp=reward_xp,
                    )
                )

                self._player.record_game_win('craps')
                self._ctx.daily.update_contract_progress(ContractKind.CRAPS_WINS)

                print()
                return

            elif total == 7:
                print(f'\n🔴 {Colors.red}{tr("craps_seven_out")}{Colors.reset}\n')
                return

            else:
                print(f'\n{tr("craps_no_result").format(total=total, point=point)}')
