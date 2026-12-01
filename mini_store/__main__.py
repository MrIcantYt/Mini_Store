import sys
from json import JSONDecodeError
from typing import Literal

from mini_store.colors import Colors, enable_ansi
from mini_store.config import CONFIG
from mini_store.db import JsonDataBase, Save
from mini_store.exceptions import SignCheckError
from mini_store.games import *
from mini_store.models import DailyContext, GameContext, Player
from mini_store.sections import *
from mini_store.translations import get_text
from mini_store.utils import *

enable_ansi()


def _delete_save(db: JsonDataBase, players: list[Player]) -> list[Player]:
    """Удаляет выбранное сохранение и возвращает оставшиеся."""
    cls()
    print('=== УДАЛЕНИЕ СОХРАНЕНИЯ ===\n')

    options: list = [Option(f'Сохранение #{p.id}', p) for p in players]
    options.extend([Spacer(), Option('Отмена', 'CANCEL')])

    choice: Player | None | Literal['CANCEL'] = ask_option(
        'Выберите сохранение для удаления: ', options
    )

    if not isinstance(choice, Player):
        return players

    if not ask_confirmation(f'\nВы уверены, что хотите удалить сохранение #{choice.id}?'):
        print(f'\n{Colors.yellow}Удаление отменено.{Colors.reset}\n')
        return players

    db.delete_save(choice.id)

    print(f'\n{Colors.green}Сохранение #{choice.id} удалено.{Colors.reset}\n')

    return [player for player in players if player.id != choice.id]


def select_or_create_player(db: JsonDataBase) -> Player:
    """Выбирает существующее сохранение или создаёт новое."""
    try:
        players = db.get_players()
    except (FileNotFoundError, SignCheckError, ValueError, JSONDecodeError, TypeError) as e:
        if isinstance(e, FileNotFoundError):
            print(
                f'\n{Colors.red}Файл сохранения не был найден. Было создано новое.{Colors.reset}\n'
            )
        elif isinstance(e, (JSONDecodeError, ValueError, TypeError)):
            print(
                f'{Colors.red}Файл сохранения был повреждён или устарел. Ваш прогресс сброшен.{Colors.reset}\n'
            )
        else:
            print(f'\n{Colors.red}{e.message}. Ваш прогресс сброшен!{Colors.reset}\n')

        db.reset()

        players = []

    if not players:
        player = Player(id=1)
        db.upsert_player(player)
        return player

    players.sort(key=lambda p: p.id)

    while True:
        cls()
        print('=== ВЫБОР СОХРАНЕНИЯ ===\n')

        options: list = [Option(f'Сохранение #{p.id}', p) for p in players]

        options.extend(
            [
                Spacer(),
                Option('Создать новую игру', 'NEW', color=Colors.green),
                Spacer(),
                Option('Удалить сохранение', 'DELETE', color=Colors.red),
                Spacer(),
                Option('Выход', 'EXIT'),
            ]
        )

        choice: Player | None | Literal['EXIT', 'NEW', 'DELETE'] = ask_option(
            'Выберите слот: ', options
        )

        match choice:
            case None | 'EXIT':
                print(f'\n{Colors.red}Выход из игры...{Colors.reset}\n')
                sys.exit()
            case 'NEW':
                next_id = max((p.id for p in players), default=0) + 1
                new_player = Player(id=next_id)
                db.upsert_player(new_player)
                return new_player
            case 'DELETE':
                players = _delete_save(db, players)

                if not players:
                    print(f'{Colors.yellow}Сохранений не осталось, создано новое.{Colors.reset}\n')
                    new_player = Player(id=1)
                    db.upsert_player(new_player)
                    return new_player

                continue

        assert isinstance(choice, Player), 'choice must be a Player at this point'
        return choice


def init_game() -> GameContext:
    cls()
    db = JsonDataBase()
    db.init_db()

    player = select_or_create_player(db)
    cls()

    save = db.get_save_by_id(player.id)
    daily = save.daily if save is not None else DailyContext()

    return GameContext(player, db, daily)


def main() -> None:
    if '--version' in sys.argv[1:]:
        print(f'Mini-Store {CONFIG.version}')
        return

    ctx = init_game()

    if CONFIG.is_debug:
        print(
            f"{Colors.green}You're in debug mode. The save's sign check is disabled.{Colors.reset}\n"
        )

    while True:
        print(f'=== {get_text(ctx.player.language, "welcome")} ===\n')

        options: list = [
            Option(get_text(ctx.player.language, 'shop'), shop),
            Option(get_text(ctx.player.language, 'games'), game),
            Option(get_text(ctx.player.language, 'profile'), profile),
            # Option('Язык / Language', change_language),
            Option(get_text(ctx.player.language, 'mining'), mining),
            Option(get_text(ctx.player.language, 'bank'), bank_menu),
            Option(get_text(ctx.player.language, 'contracts'), merchant_contracts),
            Option(get_text(ctx.player.language, 'reset'), reset, color=Colors.red),
            Spacer(),
            Option(get_text(ctx.player.language, 'exit'), game_exit),
            HiddenOption(666, easter_egg),
        ]

        if not ctx.player.promo_used:
            options.extend(
                [
                    Spacer(),
                    Option('Промокод', promocode, color=Colors.yellow),
                ]
            )
        if CONFIG.is_debug:
            options.extend([Spacer(), Option('Debug menu', debug_menu, color=Colors.green)])

        section: SectionFunc | None = ask_option(
            f'{get_text(ctx.player.language, "choose_menu")}: ',
            options,
        )

        if section is None:
            continue

        try:
            section(ctx)
        except KeyboardInterrupt:
            cls()

        ctx.db.upsert_save(Save(player=ctx.player, daily=ctx.daily))


if __name__ == '__main__':
    main()
