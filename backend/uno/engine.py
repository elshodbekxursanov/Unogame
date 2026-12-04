"""Karta o'yini mantiqi (tarmoqdan mustaqil)."""
import random
from collections import Counter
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
    drawn: dict | None = None        # shu yurishda tortilgan karta (o'ynash yoki pass)
    vulnerable: str | None = None    # bitta kartasi qolgan, UNO demagan o'yinchi (ushlash mumkin)
    log: list = field(default_factory=list)
    seq: int = 0

    def __post_init__(self):
        if not 2 <= len(self.players) <= 8:
            raise GameError("2-8 o'yinchi kerak")
        self.draw_pile = build_deck()
        self.rng.shuffle(self.draw_pile)
        self.hands = {p: [self._take() for _ in range(7)] for p in self.players}
        while True:  # boshlang'ich karta raqamli bo'lsin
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

    def _log(self, **kw):
        self.seq += 1
        self.log.append({"seq": self.seq, **kw})
        del self.log[:-50]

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

    def playable(self, card: dict, hand: list | None = None) -> bool:
        if card["c"] == "W":
            if card["v"] == "+4":
                # Rasmiy qoida: +4 faqat qo'lda hozirgi rangdagi karta bo'lmasa
                hand = self.hands[self.current] if hand is None else hand
                return not any(c["c"] == self.color for c in hand)
            return True
        return card["c"] == self.color or card["v"] == self.top["v"]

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
    def play(self, pid: str, index: int, color: str | None = None, uno: bool = False, more: list[int] | tuple = ()):
        """Karta tashlash. more: shu bilan birga tashlanadigan boshqa kartalar indekslari (qo'lda bir xil qiymatli kartalar:
        masalan 3 ta "7" yoki 2-3 ta "+2"/"+4"). Tashlangan `index` kartasi oxirgi bo'lib ustiga tushadi (rangi o'yin rangi bo'ladi)."""
        self._check_turn(pid)
        hand = self.hands[pid]
        extra_idx = list(more)
        idxs = extra_idx + [index]
        if len(set(idxs)) != len(idxs) or any(not 0 <= i < len(hand) for i in idxs):
            raise GameError("noto'g'ri karta")
        card = hand[index]
        if extra_idx:
            if self.drawn is not None:
                raise GameError("tortilgan kartani yolg'iz o'ynash mumkin")
            if any(hand[i]["v"] != card["v"] for i in extra_idx):
                raise GameError("faqat bir xil qiymatdagi kartalarni birga tashlash mumkin")
        if self.drawn is not None and card is not self.drawn:
            raise GameError("faqat tortilgan kartani o'ynash mumkin")
        # birinchi tashlanadigan karta ustki kartaga mos bo'lishi kerak; qolganlari bir xil qiymatli bo'lsa yetadi.
        # Bosilgan karta mos kelmasa, guruhdagi mos kartadan boshlanadi, bosilgan karta esa oxirgi (ustki) bo'ladi.
        first = next((i for i in ([index] + extra_idx) if self.playable(hand[i], hand)), None)
        if first is None:
            if card["v"] == "+4":
                raise GameError("+4 ni faqat hozirgi rangdagi karta bo'lmaganda o'ynash mumkin")
            raise GameError("bu kartani o'ynab bo'lmaydi")
        if card["c"] == "W" and color not in COLORS:
            raise GameError("rang tanlang")
        # o'yin tartibi: mos karta birinchi, bosilgan karta oxirgi
        rest = [i for i in extra_idx if i != first]
        idxs = ([first] if first != index else []) + rest + [index]

        self.vulnerable = None
        played = [hand[i] for i in idxs]                 # oxirgisi (bosilgan karta) ustiga tushadi
        for i in sorted(idxs, reverse=True):
            hand.pop(i)
        self.discard.extend(played)
        self.color = color if card["c"] == "W" else card["c"]
        self.drawn = None
        k = len(played)
        multi = {"count": k} if k > 1 else {}

        if not hand:
            self.winner = pid
            self._log(p=pid, a="play", card=card, color=self.color, **multi)
            return
        if len(hand) == 1 and not uno:
            self.vulnerable = pid  # boshqalar "ushlashi" mumkin

        v = card["v"]
        n = len(self.players)
        extra = dict(multi)
        if v == "reverse":
            if k % 2 == 1:
                self.direction *= -1
            self.turn = self._next(2 if n == 2 else 1)
        elif v == "skip":
            extra.update({"victim": self.players[self._next()], "n": 0})
            self.turn = self._next(k + 1)                # k ta o'yinchi o'tkazib yuboriladi
        elif v in ("+2", "+4"):
            drawn = (2 if v == "+2" else 4) * k
            victim = self.players[self._next()]
            self._draw(victim, drawn)
            extra.update({"victim": victim, "n": drawn})
            self.turn = self._next(2)
        else:
            self.turn = self._next()
        self._log(p=pid, a="play", card=card, color=self.color, **extra)

    def draw(self, pid: str):
        """Karta olish. Mos kelsa o'ynash yoki pass qilish mumkin."""
        self._check_turn(pid)
        if self.drawn is not None:
            raise GameError("allaqachon karta oldingiz")
        self.vulnerable = None
        cards = self._draw(pid, 1)
        self._log(p=pid, a="draw")
        if cards and self.playable(cards[0], self.hands[pid]):
            self.drawn = cards[0]
        else:
            self.turn = self._next()

    def pass_turn(self, pid: str):
        self._check_turn(pid)
        if self.drawn is None:
            raise GameError("avval karta oling")
        self.vulnerable = None
        self.drawn = None
        self.turn = self._next()

    def say_uno(self, pid: str):
        """Kechikib bo'lsa ham, ushlanishdan oldin UNO deyish."""
        if self.vulnerable != pid:
            raise GameError("hozir buni aytish shart emas")
        self.vulnerable = None

    def catch(self, pid: str):
        """Boshqa o'yinchi UNO demaganini ushlash: u 2 ta karta oladi."""
        if pid not in self.players:
            raise GameError("siz o'yinda emassiz")
        v = self.vulnerable
        if self.winner or v is None or v == pid:
            raise GameError("hozir hech kimni ushlab bo'lmaydi")
        self._draw(v, 2)
        self.vulnerable = None
        self._log(p=v, a="caught", by=pid)

    def _best_color(self, hand: list, card: dict) -> str:
        cnt = Counter(c["c"] for c in hand if c["c"] != "W" and c is not card)
        return cnt.most_common(1)[0][0] if cnt else self.rng.choice(COLORS)

    def auto_move(self, pid: str, uno: bool = True):
        """Vaqt tugaganda, o'yinchi uzilganda yoki bot navbatida: avtomatik yurish.
        uno=False: bitta karta qolganda UNO demaydi (raqib ushlab olishi mumkin)."""
        self._check_turn(pid)
        hand = self.hands[pid]

        def pick():
            if self.drawn is not None:
                return next(i for i, c in enumerate(hand) if c is self.drawn)
            ok = [i for i, c in enumerate(hand) if self.playable(c, hand)]
            plain = [i for i in ok if hand[i]["c"] != "W"]
            return (plain or ok or [None])[0]

        i = pick()
        if i is None:
            self.draw(pid)
            if self.drawn is None:
                return
            i = pick()
        card = hand[i]
        color = self._best_color(hand, card) if card["c"] == "W" else None
        self.play(pid, i, color, uno)

    def view(self, pid: str) -> dict:
        """Berilgan o'yinchi uchun holat (boshqalarning kartalari yashirin)."""
        hand = self.hands.get(pid, [])
        drawn_idx = next((i for i, c in enumerate(hand) if c is self.drawn), None)
        return {
            "hand": hand,
            "playable": [self.playable(c, hand) and (self.drawn is None or c is self.drawn) for c in hand],
            "top": self.top,
            "recent": self.discard[-3:],
            "discard_n": len(self.discard),
            "color": self.color,
            "turn": self.current,
            "direction": self.direction,
            "counts": {p: len(h) for p, h in self.hands.items()},
            "drawn": drawn_idx,
            "winner": self.winner,
            "draw_left": len(self.draw_pile),
            "vulnerable": self.vulnerable,
            "last": self.log[-1] if self.log else None,
        }
