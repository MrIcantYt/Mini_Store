import sys
from json import JSONDecodeError
from typing import Literal

from mini_store.colors import Colors, enable_ansi
from mini_store.config import Config
from mini_store.db import JsonDataBase, Save
from mini_store.exceptions import SignCheckError
from mini_store.games import *
from mini_store.models import DailyContext, GameContext, Player
from mini_store.sections import *
from mini_store.translations import set_language, tr
from mini_store.utils import *

enable_ansi()


def _delete_save(db: JsonDataBase, players: list[Player]) -> list[Player]:
    """Удаляет выбранное сохранение и возвращает оставшиеся."""
    cls()
    print(f'=== {tr("save_delete_title")} ===\n')

    options: list = [Option(tr('save_option').format(id=p.id), p) for p in players]
    options.extend([Spacer(), Option(tr('save_cancel'), 'CANCEL')])

    choice: Player | None | Literal['CANCEL'] = ask_option(tr('save_delete_prompt'), options)

    if not isinstance(choice, Player):
        return players

    if not ask_confirmation(f'\n{tr("save_delete_confirm").format(id=choice.id)}'):
        print(f'\n{Colors.yellow}{tr("save_delete_cancelled")}{Colors.reset}\n')
        return players

    db.delete_save(choice.id)

    print(f'\n{Colors.green}{tr("save_deleted").format(id=choice.id)}{Colors.reset}\n')

    return [player for player in players if player.id != choice.id]


def select_or_create_player(db: JsonDataBase) -> Player:
    """Выбирает существующее сохранение или создаёт новое."""
    try:
        players = db.get_players()

    except (
        FileNotFoundError,
        SignCheckError,
        ValueError,
        JSONDecodeError,
        TypeError,
    ) as e:
        if isinstance(e, FileNotFoundError):
            print(f'\n{Colors.red}{tr("save_file_missing")}{Colors.reset}\n')

        elif isinstance(e, (JSONDecodeError, ValueError, TypeError)):
            print(f'{Colors.red}{tr("save_file_corrupted")}{Colors.reset}\n')

        else:
            print(
                f'\n{Colors.red}{tr("save_reset_error").format(message=e.message)}{Colors.reset}\n'
            )

        db.reset()
        players = []

    if not players:
        player = Player(id=1)
        db.upsert_player(player)
        return player

    players.sort(key=lambda p: p.id)

    set_language(players[0].language)

    while True:
        cls()
        print(f'=== {tr("save_select_title")} ===\n')

        options: list = [Option(tr('save_option').format(id=p.id), p) for p in players]

        options.extend(
            [
                Spacer(),
                Option(tr('save_create_new'), 'NEW', color=Colors.green),
                Spacer(),
                Option(tr('save_delete_option'), 'DELETE', color=Colors.red),
                Spacer(),
                Option(tr('save_exit'), 'EXIT'),
            ]
        )

        choice: Player | None | Literal['EXIT', 'NEW', 'DELETE'] = ask_option(
            tr('save_select_prompt'), options
        )

        match choice:
            case None | 'EXIT':
                print(f'\n{Colors.red}{tr("save_exit_message")}{Colors.reset}\n')
                sys.exit()

            case 'NEW':
                next_id = max((p.id for p in players), default=0) + 1
                new_player = Player(id=next_id)
                db.upsert_player(new_player)
                return new_player

            case 'DELETE':
                players = _delete_save(db, players)

                if not players:
                    print(f'{Colors.yellow}{tr("save_none_left")}{Colors.reset}\n')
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
    set_language(player.language)
    cls()

    save = db.get_save_by_id(player.id)
    daily = save.daily if save is not None else DailyContext()

    return GameContext(player, db, daily)


def main() -> None:
    if '--version' in sys.argv[1:]:
        print(f'Mini-Store {Config.version}')
        return

    ctx = init_game()

    if Config.is_debug:
        print(f'{Colors.green}{tr("debug_mode_message")}{Colors.reset}\n')

    while True:
        store_name = tr('store_name')

        print(
            '=' * 5,
            tr('welcome').format(store_name=f'{Colors.yellow}{store_name}{Colors.reset}'),
            '=' * 5,
            '\n',
        )

        options: list = [
            Option(tr('shop'), shop),
            Option(tr('games'), game),
            Option(tr('profile'), profile),
            Option(tr('achievements_title'), achievements),
            Option(tr('titles_menu'), titles),
            Option(tr('leaderboard_menu'), leaderboard),
            Option(tr('language_option'), change_language),
            Option(tr('mining'), mining),
            Option(tr('bank'), bank_menu),
            Option(tr('contracts'), merchant_contracts),
            Option(tr('rebirth_menu'), rebirth),
            Option(tr('reset'), reset, color=Colors.red),
            Spacer(),
            Option(tr('exit'), game_exit),
            HiddenOption(666, easter_egg),
        ]

        if ctx.player.rebirths >= 1:
            options.insert(1, Option(tr('secret_shop_menu'), secret_shop))

        if not ctx.player.promo_used:
            options.extend(
                [
                    Spacer(),
                    Option(
                        tr('promocode_option'),
                        promocode,
                        color=Colors.yellow,
                    ),
                ]
            )

        if Config.is_debug:
            options.extend(
                [
                    Spacer(),
                    Option(
                        tr('debug_menu_option'),
                        debug_menu,
                        color=Colors.green,
                    ),
                ]
            )

        section: SectionFunc | None = ask_option(
            f'{tr("choose_menu")}: ',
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
