import random
import string
import time
from dataclasses import dataclass, field

from .engine import Game, GameError

QUICK_SIZE = 5     # "Tez o'yin" xonasi shuncha kishi yig'ilganda o'zi boshlanadi
MAX_PLAYERS = 6


@dataclass(eq=False)
class Room:
    code: str
    host: str
    public: bool = False
    names: dict = field(default_factory=dict)    # id -> ism
    order: list = field(default_factory=list)
    sockets: dict = field(default_factory=dict)  # id -> websocket
    away: set = field(default_factory=set)       # chiqib ketgan / javob bermayotganlar (avto-yurish)
    game: Game | None = None
    task: object = None
    deadline: float = 0.0
    turn_total: float = 0.0

    def snapshot(self, pid: str) -> dict:
        data = {
            "code": self.code,
            "host": self.host,
            "me": pid,
            "public": self.public,
            "size": QUICK_SIZE if self.public else MAX_PLAYERS,
            "players": [{"id": p, "name": self.names[p]} for p in self.order],
            "started": self.game is not None,
        }
        if self.game:
            data["game"] = self.game.view(pid)
            running = not self.game.winner and self.deadline > 0
            data["turn_left"] = max(0.0, self.deadline - time.time()) if running else 0
            data["turn_total"] = self.turn_total if running else 0
        return data


class RoomManager:
    def __init__(self):
        self.rooms: dict[str, Room] = {}
        self.by_player: dict[str, str] = {}   # o'yinchi -> xona kodi (qayta ulanish uchun)
        self.waiting: Room | None = None      # hozir to'lib borayotgan "Tez o'yin" xonasi
        self.dirty: set[str] = set()          # holati o'zgargan xonalar (server tarqatadi)

    # --- qidirish ---
    def current(self, pid: str) -> Room | None:
        code = self.by_player.get(pid)
        room = self.rooms.get(code) if code else None
        if code and not room:
            self.by_player.pop(pid, None)
        return room

    def drain(self) -> list[Room]:
        out = [self.rooms[c] for c in self.dirty if c in self.rooms]
        self.dirty.clear()
        return out

    # --- ichki ---
    def _new(self, host: str, public: bool = False) -> Room:
        while True:
            code = "".join(random.choices(string.ascii_uppercase, k=5))
            if code not in self.rooms:
                break
        room = Room(code=code, host=host, public=public)
        self.rooms[code] = room
        return room

    def _enter(self, room: Room, pid: str, name: str):
        if pid not in room.order:
            if room.game:
                raise GameError("o'yin boshlangan")
            if len(room.order) >= MAX_PLAYERS:
                raise GameError("xona to'la")
            room.order.append(pid)
        room.names[pid] = name
        room.away.discard(pid)
        self.by_player[pid] = room.code
        self.dirty.add(room.code)

    def _free(self, pid: str, target: Room | None = None):
        """Foydalanuvchi boshqa xonada bo'lsa, undan chiqaradi."""
        cur = self.current(pid)
        if cur and cur is not target:
            g = cur.game
            if g and not g.winner and pid in cur.order and pid not in cur.away:
                raise GameError("siz boshqa o'yindasiz, avval undan chiqing")
            self.leave_room(cur, pid)

    def _drop(self, room: Room, pid: str):
        if pid in room.order:
            room.order.remove(pid)
        if room.host == pid and room.order:
            room.host = room.order[0]

    def _after(self, room: Room):
        g = room.game
        idle = g is None or g.winner
        if idle and (not room.sockets or not room.order):
            self.destroy(room)
        else:
            self.dirty.add(room.code)

    def destroy(self, room: Room):
        if room.task:
            room.task.cancel()
            room.task = None
        self.rooms.pop(room.code, None)
        self.dirty.discard(room.code)
        for p in list(room.order):
            if self.by_player.get(p) == room.code:
                self.by_player.pop(p)
        if self.waiting is room:
            self.waiting = None

    # --- ochiq amallar ---
    def create(self, pid: str, name: str) -> Room:
        self._free(pid)
        room = self._new(pid)
        self._enter(room, pid, name)
        return room

    def join(self, code: str, pid: str, name: str) -> Room:
        room = self.rooms.get(code.upper())
        if not room:
            raise GameError("xona topilmadi")
        self._free(pid, room)
        self._enter(room, pid, name)
        return room

    def quick(self, pid: str, name: str) -> Room:
        """Tez o'yin: bo'sh joyi bor xonaga qo'shadi, to'lsa (5 kishi) o'zi boshlaydi."""
        room = self.waiting
        if room and (room.game or room.code not in self.rooms or len(room.order) >= QUICK_SIZE):
            room = self.waiting = None
        self._free(pid, room)
        if room is None:
            room = self.waiting = self._new(pid, public=True)
        self._enter(room, pid, name)
        if len(room.order) >= QUICK_SIZE:
            self._begin(room)
        return room

    def _begin(self, room: Room):
        room.away.clear()
        room.game = Game(list(room.order))
        if self.waiting is room:
            self.waiting = None
        self.dirty.add(room.code)

    def start(self, room: Room, pid: str):
        if pid != room.host:
            raise GameError("faqat xona egasi boshlaydi")
        if room.game:
            raise GameError("o'yin allaqachon boshlangan")
        if len(room.order) < 2:
            raise GameError("kamida 2 o'yinchi kerak")
        self._begin(room)

    def rematch(self, room: Room, pid: str):
        if pid != room.host:
            raise GameError("faqat xona egasi boshlaydi")
        if not room.game or not room.game.winner:
            raise GameError("o'yin tugamagan")
        room.order = [p for p in room.order if p not in room.away and p in room.sockets]
        if room.host not in room.order:
            raise GameError("xona egasi chiqib ketgan")
        room.game = None
        self.start(room, pid)

    def leave_room(self, room: Room, pid: str):
        """O'yinchi o'zi chiqdi. O'yin davom etayotgan bo'lsa, o'rniga avto-yurish ishlaydi."""
        if self.by_player.get(pid) == room.code:
            self.by_player.pop(pid)
        room.sockets.pop(pid, None)
        g = room.game
        if g is None or g.winner:
            self._drop(room, pid)
        else:
            room.away.add(pid)
        self._after(room)

    def disconnect(self, room: Room, pid: str):
        """Ulanish uzildi. O'yin davomida o'rni saqlanadi (qaytib kirishi mumkin)."""
        g = room.game
        if g is None or g.winner:
            self.leave_room(room, pid)
        else:
            room.sockets.pop(pid, None)
            self._after(room)
