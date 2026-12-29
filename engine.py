import random
from dataclasses import dataclass, field
from typing import Optional


COLORS = ("red", "yellow", "green", "blue")
ACTIONS = ("skip", "reverse", "draw2")


@dataclass(frozen=True)
class Card:
    color: Optional[str]
    value: str

    @property
    def is_wild(self) -> bool:
        return self.color is None or self.value in ("wild", "draw4")

    def label(self) -> str:
        if self.value == "draw4":
            return "Wild Draw 4"
        if self.value == "wild":
            return "Wild"
        return f"{self.color.title()} {self.value.title()}"

    def matches(self, top: "Card") -> bool:
        if self.is_wild:
            return True
        if top.is_wild:
            return True
        return self.color == top.color or self.value == top.value


@dataclass
class Player:
    user_id: int
    name: str
    hand: list[Card] = field(default_factory=list)


class UnoError(ValueError):
    pass


class UnoGame:
    def __init__(self, chat_id: int, host_id: int, host_name: str = "Host"):
        self.chat_id = chat_id
        self.players: list[Player] = []
        self.current = 0
        self.direction = 1
        self.started = False
        self.finished = False
        self.winner: Optional[Player] = None
        self.deck: list[Card] = []
        self.discard: list[Card] = []
        self.add_player(host_id, host_name)

    def add_player(self, user_id: int, name: str) -> bool:
        if self.started:
            raise UnoError("The game has already started.")
        if any(player.user_id == user_id for player in self.players):
            return False
        self.players.append(Player(user_id=user_id, name=name))
        return True

    def player(self, user_id: int) -> Player:
        for player in self.players:
            if player.user_id == user_id:
                return player
        raise UnoError("You are not in this game.")

    def start(self) -> None:
        if self.started:
            raise UnoError("The game has already started.")
        if len(self.players) < 2:
            raise UnoError("At least 2 players are required.")

        self.deck = build_deck()
        random.shuffle(self.deck)
        for _ in range(7):
            for player in self.players:
                player.hand.append(self.draw_card())

        first = self.draw_card()
        while first.is_wild or first.value in ACTIONS:
            self.deck.append(first)
            random.shuffle(self.deck)
            first = self.draw_card()
        self.discard.append(first)
        self.started = True

    def draw_card(self) -> Card:
        if not self.deck:
            if len(self.discard) <= 1:
                self.deck = build_deck()
                random.shuffle(self.deck)
            else:
                top = self.discard.pop()
                self.deck = self.discard
                self.discard = [top]
                random.shuffle(self.deck)
        return self.deck.pop()

    @property
    def top(self) -> Card:
        return self.discard[-1]

    @property
    def current_player(self) -> Player:
        return self.players[self.current]

    def draw_for_current(self) -> Card:
        card = self.draw_card()
        self.current_player.hand.append(card)
        self.advance_turn()
        return card

    def can_play(self, player: Player, card: Card) -> bool:
        if self.finished:
            return False
        if player.user_id != self.current_player.user_id:
            return False
        return card.matches(self.top)

    def play_card(self, user_id: int, card_index: int, chosen_color: Optional[str] = None) -> Card:
        player = self.player(user_id)
        if player.user_id != self.current_player.user_id:
            raise UnoError("It is not your turn.")
        if card_index < 0 or card_index >= len(player.hand):
            raise UnoError("That card is not in your hand.")

        card = player.hand[card_index]
        if not card.matches(self.top):
            raise UnoError(f"{card.label()} cannot be played on {self.top.label()}.")

        if card.is_wild and chosen_color not in COLORS:
            raise UnoError("Choose a color for the wild card.")
        player.hand.pop(card_index)

        if card.is_wild:
            played = Card(chosen_color, card.value)
        else:
            played = card
        self.discard.append(played)

        if not player.hand:
            self.finished = True
            self.winner = player
            return played

        if played.value == "skip":
            self.advance_turn()
            self.advance_turn()
        elif played.value == "reverse":
            self.direction *= -1
            if len(self.players) == 2:
                self.advance_turn()
                self.advance_turn()
            else:
                self.advance_turn()
        elif played.value == "draw2":
            next_player = self.next_player()
            next_player.hand.extend(self.draw_card() for _ in range(2))
            self.advance_turn()
            self.advance_turn()
        elif played.value == "draw4":
            next_player = self.next_player()
            next_player.hand.extend(self.draw_card() for _ in range(4))
            self.advance_turn()
            self.advance_turn()
        else:
            self.advance_turn()
        return played

    def next_player(self) -> Player:
        index = (self.current + self.direction) % len(self.players)
        return self.players[index]

    def advance_turn(self) -> None:
        self.current = (self.current + self.direction) % len(self.players)


def build_deck() -> list[Card]:
    deck: list[Card] = []
    for color in COLORS:
        deck.append(Card(color, "0"))
        for value in ["1", "2", "3", "4", "5", "6", "7", "8", "9",
                       "skip", "reverse", "draw2"]:
            deck.extend((Card(color, value), Card(color, value)))
    deck.extend(Card(None, "wild") for _ in range(4))
    deck.extend(Card(None, "draw4") for _ in range(4))
    return deck
