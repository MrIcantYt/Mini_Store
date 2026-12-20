from dataclasses import dataclass
from enum import Enum
from typing import NamedTuple

from mini_store.translations import tr


class ProgressRange(NamedTuple):
    min: int
    max: int


@dataclass(frozen=True, slots=True)
class Contract:
    text_key: str
    progress_range: ProgressRange
    reward_base: int

    @property
    def text(self) -> str:
        return tr(self.text_key)


class ContractKind(Enum):
    # Blackjack - старые
    BLACKJACK_ROUNDS = Contract(
        'contract_blackjack_rounds',
        ProgressRange(3, 7),
        150,
    )
    BLACKJACK_SCORE = Contract(
        'contract_blackjack_score',
        ProgressRange(1, 2),
        300,
    )
    ONCE_SPLIT = Contract(
        'contract_once_split',
        ProgressRange(1, 1),
        250,
    )

    # Craps - старый
    CRAPS_SCORE = Contract(
        'contract_craps_score',
        ProgressRange(1, 1),
        500,
    )

    # Blackjack - новое
    BLACKJACK_WINS = Contract(
        'contract_blackjack_wins',
        ProgressRange(2, 4),
        200,
    )

    # Craps - новые
    CRAPS_SEVEN = Contract(
        'contract_craps_seven',
        ProgressRange(1, 3),
        200,
    )
    CRAPS_WINS = Contract(
        'contract_craps_wins',
        ProgressRange(1, 3),
        250,
    )

    # Guess Number - новые
    GUESS_NUMBER_WINS = Contract(
        'contract_guess_number_wins',
        ProgressRange(2, 4),
        200,
    )
    GUESS_NUMBER_FAST = Contract(
        'contract_guess_number_fast',
        ProgressRange(1, 1),
        350,
    )
    GUESS_NUMBER_HARD = Contract(
        'contract_guess_number_hard',
        ProgressRange(1, 1),
        400,
    )
