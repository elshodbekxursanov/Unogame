import random
import string
from dataclasses import dataclass, field

from .engine import Game, GameError


@dataclass
class Room:
    code: str
    host: str
    names: dict = field(default_factory=dict)  # id -> ism
    order: list = field(default_factory=list)
    sockets: dict = field(default_factory=dict)  # id -> websocket
    game: Game | None = None

    def snapshot(self, pid: str) -> dict:
        data = {
            "code": self.code,
            "host": self.host,
            "me": pid,
            "players": [{"id": p, "name": self.names[p]} for p in self.order],
            "started": self.game is not None,
        }
        if self.game:
            data["game"] = self.game.view(pid)
        return data


class RoomManager:
    def __init__(self):
        self.rooms: dict[str, Room] = {}

    def create(self, pid: str, name: str) -> Room:
        while True:
            code = "".join(random.choices(string.ascii_uppercase, k=5))
            if code not in self.rooms:
                break
        room = Room(code=code, host=pid)
        self.rooms[code] = room
        self.join(code, pid, name)
        return room

    def join(self, code: str, pid: str, name: str) -> Room:
        room = self.rooms.get(code.upper())
        if not room:
            raise GameError("xona topilmadi")
        if pid not in room.order:
            if room.game:
                raise GameError("o'yin boshlangan")
            if len(room.order) >= 8:
                raise GameError("xona to'la")
            room.order.append(pid)
        room.names[pid] = name
        return room

    def leave(self, room: Room, pid: str):
        room.sockets.pop(pid, None)
        if not room.game and pid in room.order:
            room.order.remove(pid)
            if room.host == pid and room.order:
                room.host = room.order[0]
        if not room.sockets and (not room.game or room.game.winner):
            self.rooms.pop(room.code, None)

    def start(self, room: Room, pid: str):
        if pid != room.host:
            raise GameError("faqat xona egasi boshlaydi")
        if len(room.order) < 2:
            raise GameError("kamida 2 o'yinchi kerak")
        room.game = Game(list(room.order))

    def rematch(self, room: Room, pid: str):
        if pid != room.host:
            raise GameError("faqat xona egasi boshlaydi")
        if not room.game or not room.game.winner:
            raise GameError("o'yin tugamagan")
        room.game = None
        self.start(room, pid)
