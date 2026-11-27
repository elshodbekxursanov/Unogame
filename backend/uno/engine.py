"""Uno o'yin mantiqi (tarmoqdan mustaqil)."""
import random
from dataclasses import dataclass, field

COLORS = ["R", "Y", "G", "B"]
ACTIONS = ["skip", "reverse", "+2"]


def build_deck() -> list[dict]:
    deck = []
    for c in COLORS:
        deck.append({"c": c, "v": "0"})
        for v in [str(i) for i in range(1, 10)] + ACTIONS:
            deck += [{"c": c, "v": v}, {"c": c, "v": v}]
    for _ in range(4):
        deck.append({"c": "W", "v": "wild"})
        deck.append({"c": "W", "v": "+4"})
    return deck


class GameError(Exception):
    pass


@dataclass
class Game:
    players: list[str]
    rng: random.Random = field(default_factory=random.Random)
    hands: dict = field(default_factory=dict)
    draw_pile: list = field(default_factory=list)
    discard: list = field(default_factory=list)
    turn: int = 0
    direction: int = 1
    color: str = "R"
    winner: str | None = None
    drawn: dict | None = None  # shu yurishda tortilgan karta (o'ynash yoki pass)
    log: list = field(default_factory=list)

    def __post_init__(self):
        if not 2 <= len(self.players) <= 6:
            raise GameError("2-6 o'yinchi kerak")
        self.draw_pile = build_deck()
        self.rng.shuffle(self.draw_pile)
        self.hands = {p: [self._take() for _ in range(7)] for p in self.players}
        # boshlang'ich karta: oddiy raqamli bo'lsin
        while True:
            top = self._take()
            if top["v"].isdigit():
                break
            self.draw_pile.insert(0, top)
        self.discard = [top]
        self.color = top["c"]

    # --- yordamchi ---
    @property
    def current(self) -> str:
        return self.players[self.turn]

    @property
    def top(self) -> dict:
        return self.discard[-1]

    def _take(self) -> dict:
        if not self.draw_pile:
            if len(self.discard) <= 1:
                raise GameError("karta qolmadi")
            keep = self.discard.pop()
            self.draw_pile = self.discard
            self.discard = [keep]
            self.rng.shuffle(self.draw_pile)
        return self.draw_pile.pop()

    def _next(self, steps: int = 1) -> int:
        return (self.turn + self.direction * steps) % len(self.players)

    def playable(self, card: dict) -> bool:
        return card["c"] == "W" or card["c"] == self.color or card["v"] == self.top["v"]

    def _check_turn(self, pid: str):
        if self.winner:
            raise GameError("o'yin tugagan")
        if pid != self.current:
            raise GameError("sizning yuringiz emas")

    def _draw(self, pid: str, n: int) -> list[dict]:
        cards = []
        for _ in range(n):
            try:
                cards.append(self._take())
            except GameError:
                break
        self.hands[pid] += cards
        return cards

    # --- harakatlar ---
    def play(self, pid: str, index: int, color: str | None = None, uno: bool = False):
        self._check_turn(pid)
        hand = self.hands[pid]
        if not 0 <= index < len(hand):
            raise GameError("noto'g'ri karta")
        card = hand[index]
        if self.drawn is not None and card is not self.drawn:
            raise GameError("faqat tortilgan kartani o'ynash mumkin")
        if not self.playable(card):
            raise GameError("bu kartani o'ynab bo'lmaydi")
        if card["c"] == "W" and color not in COLORS:
            raise GameError("rang tanlang")

        hand.pop(index)
        self.discard.append(card)
        self.color = color if card["c"] == "W" else card["c"]
        self.drawn = None
        self.log.append({"p": pid, "a": "play", "card": card})

        if not hand:
            self.winner = pid
            return
        if len(hand) == 1 and not uno:
            self._draw(pid, 2)
            self.log.append({"p": pid, "a": "uno_penalty"})

        v = card["v"]
        n = len(self.players)
        if v == "reverse":
            self.direction *= -1
            self.turn = self._next(2 if n == 2 else 1)
        elif v == "skip":
            self.turn = self._next(2)
        elif v == "+2":
            victim = self.players[self._next()]
            self._draw(victim, 2)
            self.turn = self._next(2)
        elif v == "+4":
            victim = self.players[self._next()]
            self._draw(victim, 4)
            self.turn = self._next(2)
        else:
            self.turn = self._next()

    def draw(self, pid: str):
        """Karta olish. Mos kelsa o'ynash yoki pass qilish mumkin."""
        self._check_turn(pid)
        if self.drawn is not None:
            raise GameError("allaqachon karta oldingiz")
        cards = self._draw(pid, 1)
        self.log.append({"p": pid, "a": "draw"})
        if cards and self.playable(cards[0]):
            self.drawn = cards[0]
        else:
            self.turn = self._next()

    def pass_turn(self, pid: str):
        self._check_turn(pid)
        if self.drawn is None:
            raise GameError("avval karta oling")
        self.drawn = None
        self.turn = self._next()

    def view(self, pid: str) -> dict:
        """Berilgan o'yinchi uchun holat (boshqalarning kartalari yashirin)."""
        hand = self.hands.get(pid, [])
        drawn_idx = next((i for i, c in enumerate(hand) if c is self.drawn), None)
        return {
            "hand": hand,
            "playable": [self.playable(c) and (self.drawn is None or c is self.drawn) for c in hand],
            "top": self.top,
            "color": self.color,
            "turn": self.current,
            "direction": self.direction,
            "counts": {p: len(h) for p, h in self.hands.items()},
            "drawn": drawn_idx,
            "winner": self.winner,
            "draw_left": len(self.draw_pile),
        }
