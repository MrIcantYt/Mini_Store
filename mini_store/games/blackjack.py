from dataclasses import dataclass
from time import sleep

from mini_store.colors import Colors
from mini_store.deck import Card, Deck
from mini_store.models import ContractKind
from mini_store.translations import get_language, tr
from mini_store.utils import ask_confirmation, cls, fmt

from .abstract import AbstractGame

DEALER_STAND = 17
BLACKJACK_PAYOUT = 1.5
INSURANCE_PAYOUT = 3
WIN_XP = 25
BANK_TURNS = 3
BANK_BONUS_RATE = 0.1


def score_cards(cards: list[Card]) -> int:
    """Returns the blackjack score of the cards, downgrading aces when needed."""
    total = sum(card.value for card in cards)
    aces = sum(card.rank == 1 for card in cards)

    while total > 21 and aces:
        total -= 10
        aces -= 1

    return total


@dataclass(slots=True)
class Hand:
    cards: list[Card]
    bet: int
    overflow: bool

    @property
    def score(self) -> int:
        return score_cards(self.cards)


class BlackjackGame(AbstractGame):
    def play(self):
        cls()
        print(f'{Colors.yellow}{tr("blackjack_title")}{Colors.reset}\n')

        deck = Deck()
        deck.shuffle()

        bet = self._ask_bet()

        if bet is None:
            return

        self._player.balance -= bet

        player_hands, bot_cards = self._deal(deck, bet)
        bot_score = score_cards(bot_cards)

        print(f'\n{tr("blackjack_dealer_deals")}')
        print(
            tr('blackjack_dealer_open_card').format(
                card=f'{Colors.blue}{bot_cards[0]}{Colors.reset}'
            )
        )

        insurance_bet = self._offer_insurance(bot_cards, bet)
        dealer_blackjack = len(bot_cards) == 2 and bot_score == 21

        player_hands, split_aces = self._offer_split(deck, player_hands, bet)

        for index, hand in enumerate(player_hands):
            self._play_hand(index, hand, len(player_hands), deck, split_aces)

        bot_score = self._dealer_turn(deck, bot_cards, bot_score)
        self._settle_insurance(insurance_bet, dealer_blackjack)

        round_won = False

        for index, hand in enumerate(player_hands):
            hand_won = self._settle_hand(
                index, hand, len(player_hands), bot_score, dealer_blackjack
            )
            round_won = round_won or hand_won

        if round_won:
            self._player.record_game_win('blackjack')
            self._ctx.daily.update_contract_progress(ContractKind.BLACKJACK_WINS)

        self._ctx.daily.update_contract_progress(ContractKind.BLACKJACK_ROUNDS)
        self._apply_bank_interest()

    def _ask_bet(self) -> int | None:
        user_input = (
            input(
                tr('blackjack_bet_prompt').format(
                    balance=f'{Colors.yellow}{fmt(self._player.balance)}{Colors.reset}'
                )
            )
            .strip()
            .lower()
        )

        try:
            if user_input == ('все' if get_language() == 'ru' else 'all'):
                bet = self._player.balance
            else:
                bet = int(user_input)

        except ValueError:
            cls()
            print(f'\n{Colors.red}{tr("blackjack_invalid_bet")}{Colors.reset}\n')
            return None

        if bet <= 0:
            cls()
            print(
                f'\n{Colors.red}'
                f'{tr("blackjack_invalid_amount").format(bet=fmt(bet))}'
                f'{Colors.reset}\n'
            )
            return None

        if bet > self._player.balance:
            cls()
            print(f'\n{Colors.red}{tr("blackjack_insufficient_balance")}{Colors.reset}\n')
            return None

        return bet

    def _deal(self, deck: Deck, bet: int) -> tuple[list[Hand], list[Card]]:
        player_hands = [Hand(deck.take_cards(2), bet, False)]
        bot_cards = deck.take_cards(2)

        return player_hands, bot_cards

    def _offer_insurance(self, bot_cards: list[Card], bet: int) -> int:
        if bot_cards[0] != 11:
            return 0

        print(f'\n{Colors.blue}{tr("blackjack_insurance_available")}{Colors.reset}\n')

        insurance_cost = int(bet / 2)

        if self._player.balance < insurance_cost or not ask_confirmation(
            tr('blackjack_insurance_prompt').format(
                cost=f'{Colors.yellow}{fmt(insurance_cost)}{Colors.reset}'
            )
        ):
            return 0

        self._player.balance -= insurance_cost

        print(f'\n{Colors.green}{tr("blackjack_insurance_bought")}{Colors.reset}')

        return insurance_cost

    def _offer_split(
        self,
        deck: Deck,
        player_hands: list[Hand],
        bet: int,
    ) -> tuple[list[Hand], bool]:
        hand = player_hands[0]
        can_split = (
            len(hand.cards) == 2
            and hand.cards[0].value == hand.cards[1].value
            and self._player.balance >= bet
        )

        if not can_split:
            return player_hands, False

        print(
            f'\n{Colors.blue}'
            f'{tr("blackjack_split_available").format(cards=f"{hand.cards[0]} и {hand.cards[1]}")}'
            f'{Colors.reset}'
        )

        if not ask_confirmation(
            tr('blackjack_split_prompt').format(bet=f'{Colors.yellow}{fmt(bet)}{Colors.reset}')
        ):
            return player_hands, False

        self._player.balance -= bet
        self._ctx.daily.update_contract_progress(ContractKind.ONCE_SPLIT)

        left, right = hand.cards
        split_aces = left.rank == 1

        player_hands = [
            Hand([left, *deck.take_cards(1)], bet, False),
            Hand([right, *deck.take_cards(1)], bet, False),
        ]

        print(f'\n{Colors.green}{tr("blackjack_split_done")}{Colors.reset}')

        print(
            tr('blackjack_hand_info').format(
                number=1,
                score=f'{Colors.yellow}{player_hands[0].score}{Colors.reset}',
                cards=', '.join(map(str, player_hands[0].cards)),
            )
        )

        print(
            tr('blackjack_hand_info').format(
                number=2,
                score=f'{Colors.yellow}{player_hands[1].score}{Colors.reset}',
                cards=', '.join(map(str, player_hands[1].cards)),
            )
        )

        return player_hands, split_aces

    def _play_hand(
        self,
        index: int,
        hand: Hand,
        hands_count: int,
        deck: Deck,
        split_aces: bool,
    ) -> None:
        if hands_count > 1:
            print(
                f'\n{Colors.blue}'
                f'{tr("blackjack_playing_hand").format(number=index + 1)}'
                f'{Colors.reset}'
            )

        # After splitting aces each hand gets one card only.
        if split_aces:
            print(
                f'\n{tr("blackjack_current_score").format(score=f"{Colors.yellow}{hand.score}{Colors.reset}")}'
            )
            return

        while hand.score < 21:
            print(
                f'\n{tr("blackjack_current_score").format(score=f"{Colors.yellow}{hand.score}{Colors.reset}")}'
            )

            if not ask_confirmation(tr('blackjack_hit_prompt')):
                break

            card = deck.take_cards(1)[0]
            hand.cards.append(card)

            print(
                f'\n{tr("blackjack_card_drawn").format(card=f"{Colors.yellow}{card}{Colors.reset}")}'
            )

            if hand.score > 21:
                print(
                    f'\n{tr("blackjack_current_score").format(score=f"{Colors.red}{hand.score}{Colors.reset}")}'
                )
                print(f'\n{Colors.red}{tr("blackjack_bust")}{Colors.reset}')

                hand.overflow = True
                break

        if hand.score == 21:
            print(f'\n{Colors.green}{tr("blackjack_twenty_one")}{Colors.reset}')
            self._ctx.daily.update_contract_progress(ContractKind.BLACKJACK_SCORE)

    def _dealer_turn(self, deck: Deck, bot_cards: list[Card], bot_score: int) -> int:
        print(f'\n{Colors.blue}{tr("blackjack_dealer_turn")}{Colors.reset}\n')

        print(
            tr('blackjack_dealer_start_score').format(
                score=f'{Colors.blue}{bot_score}{Colors.reset}',
                card1=f'{Colors.blue}{bot_cards[0]}{Colors.reset}',
                card2=f'{Colors.blue}{bot_cards[1]}{Colors.reset}',
            )
        )

        sleep(0.6)

        while bot_score < DEALER_STAND:
            bot_card = deck.take_cards(1)[0]
            bot_cards.append(bot_card)
            bot_score = score_cards(bot_cards)

            print(
                f'\n{tr("blackjack_dealer_draw").format(card=f"{Colors.blue}{bot_card}{Colors.reset}", score=f"{Colors.blue}{bot_score}{Colors.reset}")}'
            )

            sleep(0.6)

        print(
            f'\n{tr("blackjack_dealer_final_score").format(score=f"{Colors.blue}{bot_score}{Colors.reset}")}\n'
        )

        sleep(0.4)

        return bot_score

    def _settle_insurance(self, insurance_bet: int, dealer_blackjack: bool) -> None:
        if insurance_bet <= 0:
            return

        if dealer_blackjack:
            insurance_payout = insurance_bet * INSURANCE_PAYOUT

            self._player.add_coins(insurance_payout)

            print(
                f'{Colors.green}'
                f'{tr("blackjack_insurance_won").format(payout=fmt(insurance_payout))}'
                f'{Colors.reset}'
            )

        else:
            print(f'{Colors.red}{tr("blackjack_insurance_lost")}{Colors.reset}\n')

    def _settle_hand(
        self,
        index: int,
        hand: Hand,
        hands_count: int,
        bot_score: int,
        dealer_blackjack: bool,
    ) -> bool:
        if hands_count > 1:
            print(
                f'{Colors.blue}'
                f'{tr("blackjack_hand_result").format(number=index + 1, score=hand.score)}'
                f'{Colors.reset}'
            )

        if hand.overflow:
            print(f'{Colors.red}{tr("blackjack_hand_busted")}{Colors.reset}\n')
            return False

        natural_blackjack = hands_count == 1 and len(hand.cards) == 2 and hand.score == 21

        if natural_blackjack:
            if dealer_blackjack:
                self._player.add_coins(hand.bet)

                print(f'{Colors.yellow}{tr("blackjack_both_blackjack")}{Colors.reset}\n')
                return False

            profit = int(hand.bet * BLACKJACK_PAYOUT)

            # Return bet without multipliers; profit goes through multipliers.
            self._player.add_coins(hand.bet, False)

            print(
                f'{Colors.green}{tr("blackjack_natural_win")}{Colors.reset}',
                f'{self._player.add_coins_and_xp(coins=profit, xp=WIN_XP)}\n',
                sep='\n',
            )
            return True

        if bot_score > 21 or hand.score > bot_score:
            # Return bet without multipliers; profit goes through multipliers.
            self._player.add_coins(hand.bet, False)

            result_message = (
                tr('blackjack_dealer_busted').format(score=bot_score)
                if bot_score > 21
                else tr('blackjack_player_won').format(
                    player_score=hand.score,
                    dealer_score=bot_score,
                )
            )

            print(
                f'{Colors.green}{result_message}{Colors.reset}',
                f'{self._player.add_coins_and_xp(coins=hand.bet, xp=WIN_XP)}\n',
                sep='\n',
            )
            return True

        elif hand.score == bot_score:
            self._player.add_coins(hand.bet)

            print(
                f'{Colors.yellow}'
                f'{tr("blackjack_draw").format(player_score=hand.score, dealer_score=bot_score)}'
                f'{Colors.reset}\n'
            )
            return False

        else:
            print(
                f'{Colors.red}{tr("blackjack_dealer_won").format(score=bot_score)}{Colors.reset}\n'
            )
            return False

    def _apply_bank_interest(self) -> None:
        if self._player.bank_deposit <= 0:
            return

        self._player.bank_turns += 1

        if self._player.bank_turns >= BANK_TURNS:
            bank_rate = BANK_BONUS_RATE * (
                1.05 if 'stranger_key_achievement' in self._player.achievements else 1.0
            )
            bonus = int(self._player.bank_deposit * bank_rate)

            self._player.bank_deposit += bonus
            self._player.bank_turns = 0

            print(f'{Colors.blue}{tr("blackjack_bank_profit")}{Colors.reset}')

            print(
                f'{
                    tr("blackjack_bank_increased").format(
                        bonus=f"{Colors.green}+{fmt(bonus)}{Colors.reset}",
                        balance=f"{Colors.yellow}{fmt(self._player.bank_deposit)}{Colors.reset}",
                    )
                }\n'
            )

        else:
            turns_left = BANK_TURNS - self._player.bank_turns

            print(
                f'{tr("blackjack_bank_turns_left").format(turns=f"{Colors.yellow}{turns_left}{Colors.reset}")}\n'
            )
