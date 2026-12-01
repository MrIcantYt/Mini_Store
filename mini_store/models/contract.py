from dataclasses import dataclass
from enum import Enum
from typing import NamedTuple


class ProgressRange(NamedTuple):
    min: int
    max: int


@dataclass(frozen=True, slots=True)
class Contract:
    text: str
    progress_range: ProgressRange
    reward_base: int


class ContractKind(Enum):
    # Blackjack — старые
    BLACKJACK_ROUNDS = Contract(
        'Сыграть {target} раундов в Блекджек',
        ProgressRange(3, 7),
        150,
    )
    BLACKJACK_SCORE = Contract(
        'Набрать ровно 21 очко {target} раз(а)',
        ProgressRange(1, 2),
        300,
    )
    ONCE_SPLIT = Contract(
        'Разделить карты (Сплит) хотя бы {target} раз',
        ProgressRange(1, 1),
        250,
    )

    # Craps — старый
    CRAPS_SCORE = Contract(
        'Выбить сумму 12 в Костях (6 и 6) {target} раз(а)',
        ProgressRange(1, 1),
        500,
    )

    # Blackjack — новое
    BLACKJACK_WINS = Contract(
        'Выиграть {target} раундов в Блекджек',
        ProgressRange(2, 4),
        200,
    )

    # Craps — новые
    CRAPS_SEVEN = Contract(
        'Выбросить сумму 7 в Костях {target} раз(а)',
        ProgressRange(1, 3),
        200,
    )
    CRAPS_WINS = Contract(
        'Выиграть {target} раундов в Костях',
        ProgressRange(1, 3),
        250,
    )

    # Guess Number — новые
    GUESS_NUMBER_WINS = Contract(
        'Угадать число {target} раз(а)',
        ProgressRange(2, 4),
        200,
    )
    GUESS_NUMBER_FAST = Contract(
        'Угадать число за 3 попытки или меньше',
        ProgressRange(1, 1),
        350,
    )
    GUESS_NUMBER_HARD = Contract(
        'Победить {target} раз(а) на сложной сложности',
        ProgressRange(1, 1),
        400,
    )
