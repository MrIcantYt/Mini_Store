from dataclasses import dataclass

from mini_store.colors import Colors
from mini_store.models import GameContext
from mini_store.translations import tr
from mini_store.utils import ask_confirmation, ask_option, cls, fmt
from mini_store.utils.ask_functions import Option


@dataclass(frozen=True, slots=True)
class SecretItem:
    id: str
    name_key: str
    description_key: str
    price: int


SECRET_ITEMS: tuple[SecretItem, ...] = (
    SecretItem('wealth_ring', 'secret_item_wealth_ring', 'secret_desc_wealth_ring', 50),
    SecretItem('wise_feather', 'secret_item_wise_feather', 'secret_desc_wise_feather', 50),
    SecretItem('luck_crystal', 'secret_item_luck_crystal', 'secret_desc_luck_crystal', 75),
    SecretItem('miner_clock', 'secret_item_miner_clock', 'secret_desc_miner_clock', 100),
    SecretItem('survival_charm', 'secret_item_survival_charm', 'secret_desc_survival_charm', 125),
    SecretItem('stranger_key', 'secret_item_stranger_key', 'secret_desc_stranger_key', 100),
)


def open_secret_shop(ctx: GameContext) -> None:
    player = ctx.player

    if player.rebirths < 1:
        return

    while True:
        cls()

        print(f'\n{Colors.blue}=== {tr("secret_shop_title")} ==={Colors.reset}\n')
        print(f'{Colors.yellow}{tr("secret_shop_greeting")}{Colors.reset}\n')
        print(f'{tr("secret_shop_tokens")}: {Colors.yellow}{fmt(player.tokens)}{Colors.reset}\n')

        options: list = []

        for item in SECRET_ITEMS:
            if player.has_secret_item(item.id):
                status = f'{Colors.green}{tr("secret_shop_owned")}{Colors.reset}'
            else:
                status = f'{Colors.yellow}{fmt(item.price)}{Colors.reset} {tr("secret_shop_tokens_unit")}'

            options.append(Option(f'{tr(item.name_key)} — {status}', item.id))

        options.append(Option(tr('secret_shop_leave'), None))

        choice = ask_option(tr('secret_shop_choose'), options, allow_cancel=True)

        if choice is None:
            cls()
            return

        item = next(item for item in SECRET_ITEMS if item.id == choice)

        cls()

        print(f'{Colors.yellow}{tr(item.name_key)}{Colors.reset}')
        print(f'{tr(item.description_key)}\n')

        if player.has_secret_item(item.id):
            print(f'{Colors.green}{tr("secret_shop_already_owned")}{Colors.reset}')

        elif player.tokens < item.price:
            message = tr('secret_shop_not_enough').format(
                needed=fmt(item.price), current=fmt(player.tokens)
            )

            print(f'{Colors.red}{message}{Colors.reset}')
        else:
            confirm = ask_confirmation(tr('secret_shop_confirm').format(price=fmt(item.price)))

            if confirm:
                player.tokens -= item.price
                player.secret_items.append(item.id)
                player.check_achievements()

                print(f'\n{Colors.green}{tr("secret_shop_purchase_success")}{Colors.reset}')

                if (
                    item.id == 'stranger_key'
                    and 'stranger_key_achievement' not in player.achievements
                ):
                    player.achievements.append('stranger_key_achievement')
            else:
                print(f'\n{Colors.yellow}{tr("secret_shop_purchase_cancelled")}{Colors.reset}')

        input(f'\n{tr("press_enter_continue")}')
