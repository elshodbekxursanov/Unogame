"""Surilish dueli 1vs1 (odam bilan): xona kodi, tez topish, tikish. Server vaqtni nazorat qiladi:
ikkalasi «Tayyor» bosgach tikish yechiladi, sanoqdan keyin DURATION soniya, natija ikkala tomondan yoki muddat tugaganda hisoblanadi."""
import random
import string
import time
from dataclasses import dataclass, field

from . import pushup
from .engine import GameError

STAKES = (0, 100, 400, 800, 2000)   # Uno bilan bir xil
COUNTDOWN = 3.5                      # «Tayyor»dan keyin boshlanishgacha (soniya)
GRACE = 6.0                          # tugagach natija kutish muhlati


@dataclass
class Duel:
    code: str
    host: str
    stake: int = 0
    quick: bool = False
    ex: str = "pushup"                                # mashq turi
    listed: bool = False                              # ochiq xonalar ro'yxatida ko'rinadimi
    players: list = field(default_factory=list)       # [{id, name, photo}]
    state: str = "wait"                               # wait | run | done
    ready: set = field(default_factory=set)
    reps: dict = field(default_factory=dict)          # pid -> serverda kuzatilgan hisob
    final: dict = field(default_factory=dict)         # pid -> yuborgan yakuniy hisob
    t0: float = 0.0                                   # sanoq tugab, surilish boshlanadigan vaqt (monotonic)
    created: float = field(default_factory=time.monotonic)

    def view(self) -> dict:
        now = time.monotonic()
        return {"code": self.code, "stake": self.stake, "quick": self.quick, "state": self.state, "host": self.host,
                "ex": self.ex, "listed": self.listed,
                "players": [{k: p.get(k) for k in ("id", "name", "photo")} for p in self.players], "ready": sorted(self.ready),
                "go_in": round(max(0.0, self.t0 - now), 2) if self.state == "run" else None, "duration": pushup.DURATION}


class DuelManager:
    def __init__(self, wallet=None):
        self.wallet = wallet                 # Store
        self.duels: dict[str, Duel] = {}
        self.by_player: dict[str, str] = {}

    # --- yordamchi ---
    def _code(self, taken) -> str:
        while True:
            c = "".join(random.choices(string.ascii_uppercase, k=5))
            if c not in self.duels and not taken(c):
                return c

    def _afford(self, pid: str, stake: int):
        if stake not in STAKES:
            raise GameError("noto'g'ri tikish miqdori")
        if stake and self.wallet and self.wallet.balance(pid) < stake:
            raise GameError(f"tikish uchun tanga yetmaydi (kerak: {stake})")

    def current(self, pid: str) -> Duel | None:
        d = self.duels.get(self.by_player.get(pid, ""))
        return d if d and d.state != "done" else None

    # --- ochiq amallar ---
    def create(self, user: dict, stake: int = 0, quick: bool = False, taken=lambda c: False, ex: str = "pushup", listed: bool = False) -> Duel:
        stake = int(stake or 0)
        ex = pushup.ex_ok(ex)
        self._afford(user["id"], stake)
        self.leave(user["id"])
        d = Duel(self._code(taken), user["id"], stake, quick, ex=ex, listed=bool(listed) and not quick, players=[dict(user)])
        self.duels[d.code] = d
        self.by_player[user["id"]] = d.code
        return d

    def join(self, code: str, user: dict) -> Duel:
        d = self.duels.get((code or "").upper())
        if not d or d.state == "done":
            raise GameError("xona topilmadi")
        if user["id"] in self.by_player and self.by_player[user["id"]] == d.code:
            return d
        if d.state != "wait" or len(d.players) >= 2:
            raise GameError("duel allaqachon boshlangan")
        self._afford(user["id"], d.stake)
        self.leave(user["id"])
        d.players.append(dict(user))
        self.by_player[user["id"]] = d.code
        return d

    def quick(self, user: dict, stake: int = 0, taken=lambda c: False, ex: str = "pushup") -> Duel:
        stake = int(stake or 0)
        ex = pushup.ex_ok(ex)
        self._afford(user["id"], stake)
        for d in self.duels.values():
            if d.quick and d.state == "wait" and len(d.players) == 1 and d.stake == stake and d.ex == ex and d.host != user["id"]:
                return self.join(d.code, user)
        return self.create(user, stake, True, taken, ex)

    def listing(self) -> list[dict]:
        """Ochiq xonalar (kutayotganlar)."""
        return [{"code": d.code, "stake": d.stake, "ex": d.ex, "host": d.players[0]["name"]}
                for d in self.duels.values() if d.listed and d.state == "wait" and len(d.players) == 1][:20]

    def leave(self, pid: str) -> tuple[Duel | None, bool]:
        """Chiqish. (duel, bekor_qilindimi). Boshlangan duelda chiqish yutqazish hisoblanadi (duel davom etadi)."""
        d = self.duels.get(self.by_player.get(pid, ""))
        if not d:
            return None, False
        if d.state == "run":
            return d, False
        self.by_player.pop(pid, None)
        d.ready.discard(pid)
        d.players = [p for p in d.players if p["id"] != pid]
        if not d.players or d.state == "done":
            self.duels.pop(d.code, None)
            return d, True
        if d.host == pid:
            d.host = d.players[0]["id"]
        return d, False

    def set_ready(self, pid: str) -> Duel:
        d = self.current(pid)
        if not d or d.state != "wait":
            raise GameError("duel topilmadi")
        if len(d.players) < 2:
            raise GameError("raqib hali kirmadi")
        d.ready.add(pid)
        if len(d.ready) == 2:
            ids = [p["id"] for p in d.players]
            if d.stake and self.wallet:
                for p in ids:
                    if self.wallet.balance(p) < d.stake:
                        d.ready.clear()
                        raise GameError("raqibda tikish uchun tanga yetmaydi" if p != pid else f"tikish uchun tanga yetmaydi (kerak: {d.stake})")
                for p in ids:
                    self.wallet.charge_stake(p, d.stake)
            d.state = "run"
            d.t0 = time.monotonic() + COUNTDOWN
            d.reps = {p: 0 for p in ids}
        return d

    def rep(self, pid: str, n: int) -> bool:
        """Yangi hisob (faqat oshishi mumkin, vaqtga mos). Qabul qilinsa True."""
        d = self.current(pid)
        if not d or d.state != "run":
            return False
        el = time.monotonic() - d.t0
        n = int(n)
        if el < 0 or n <= d.reps.get(pid, 0) or n > min(pushup.max_reps(d.ex), el / pushup.EXERCISES[d.ex]["gap"] + 1):
            return False
        d.reps[pid] = n
        return True

    def done(self, pid: str, n: int) -> bool:
        """Yakuniy hisob. Ikkalasi yuborgan bo'lsa True (natijani hisoblash mumkin)."""
        d = self.duels.get(self.by_player.get(pid, ""))
        if not d or d.state != "run":
            return False
        if time.monotonic() < d.t0 + pushup.DURATION - 1.5:
            raise GameError("duel hali tugamadi")
        cap = min(pushup.max_reps(d.ex), int(pushup.DURATION / pushup.EXERCISES[d.ex]["gap"]) + 1)
        d.final[pid] = max(d.reps.get(pid, 0), min(max(0, int(n)), cap))
        return len(d.final) == len(d.players)

    def deadline(self, d: Duel) -> float:
        return d.t0 + pushup.DURATION + GRACE

    def finish(self, d: Duel) -> dict | None:
        """Natijani hisoblab bazaga yozadi. {pid: natija}"""
        if d.state == "done":
            return None
        d.state = "done"
        for p in d.players:
            self.by_player.pop(p["id"], None)
        self.duels.pop(d.code, None)
        a, b = d.players[0]["id"], d.players[1]["id"]
        ra, rb = d.final.get(a, d.reps.get(a, 0)), d.final.get(b, d.reps.get(b, 0))
        res = self.wallet.duel_settle(a, b, ra, rb, d.stake, ex=d.ex) if self.wallet else {}
        for p in d.players:
            res.setdefault(p["id"], {})["opp"] = next({k: q.get(k) for k in ("id", "name", "photo")} for q in d.players if q["id"] != p["id"])
        return res
