import random
import string
import time
from dataclasses import dataclass, field

from .engine import Game, GameError

QUICK_SIZE = 5     # "Tez o'yin" xonasi shuncha kishi yig'ilganda o'zi boshlanadi
MAX_PLAYERS = 8
STAKES = (0, 100, 400, 800, 2000)   # tikish miqdorlari (tanga). 0 = bepul o'yin
MAX_ROOMS = 300    # server xotirasini suiiste'moldan himoya
BOT_NAMES = ["Ali", "Vali", "Sardor", "Bobur", "Jasur", "Dilnoza", "Aziz", "Madina", "Otabek", "Zilola", "Sherzod", "Nigora", "Javohir", "Malika", "Doston", "Shahzod", "Gulnora", "Behzod", "Kamola", "Rustam", "Nodira", "Umid", "Sevara", "Anvar", "Lola", "Farrux", "Muhlisa", "Temur", "Dildora", "Akmal", "Sitora", "Islom", "Mohira", "Jahongir", "Barno", "Eldor", "Zarina", "Sanjar", "Shahlo", "Abbos", "Laylo", "Ulug'bek", "Feruza", "Hamid", "Aziza", "Bekzod", "Munisa", "Nodir", "Ra'no", "Oybek"]


@dataclass(eq=False)
class Room:
    code: str
    host: str
    name: str = ""
    size: int = MAX_PLAYERS
    listed: bool = False        # ochiq xonalar ro'yxatida ko'rinadimi
    quick: bool = False         # "Tez o'yin" xonasi
    solo: bool = False          # "Botlar bilan" xonasi (bitta odam + botlar)
    stake: int = 0              # har bir o'yinchi tikadigan tanga (g'olib yutuqni oladi)
    bots: dict = field(default_factory=dict)     # bot id -> ism
    names: dict = field(default_factory=dict)    # id -> ism
    photos: dict = field(default_factory=dict)   # id -> rasm havolasi
    deco: dict = field(default_factory=dict)     # id -> {"frame", "title"} (do'kondan olingan bezaklar)
    order: list = field(default_factory=list)
    sockets: dict = field(default_factory=dict)  # id -> websocket
    away: set = field(default_factory=set)       # chiqib ketgan / javob bermayotganlar (avto-yurish)
    game: Game | None = None
    task: object = None
    deadline: float = 0.0
    turn_total: float = 0.0
    recorded: bool = False      # natija statistikaga yozilganmi
    rewards: dict = field(default_factory=dict)

    def snapshot(self, pid: str) -> dict:
        data = {
            "code": self.code,
            "host": self.host,
            "me": pid,
            "name": self.name,
            "size": self.size,
            "quick": self.quick,
            "listed": self.listed,
            "solo": self.solo,
            "stake": self.stake,
            "canBots": pid == self.host and self.game is None and not self.quick,
            "players": [{"id": p, "name": self.names[p], "photo": self.photos.get(p), "bot": p in self.bots,
                         **{k: self.deco.get(p, {}).get(k) for k in ("frame", "title", "nfx", "aura", "fx")}} for p in self.order],
            "started": self.game is not None,
        }
        if self.game:
            data["game"] = self.game.view(pid)
            running = not self.game.winner and self.deadline > 0
            data["turn_left"] = max(0.0, self.deadline - time.time()) if running else 0
            data["turn_total"] = self.turn_total if running else 0
            if self.game.winner:
                data["reward"] = self.rewards.get(pid)
        return data


class RoomManager:
    def __init__(self):
        self.wallet = None                    # Store: tikish uchun tangani tekshiradi/yechadi (None: tikish tekshirilmaydi)
        self.rooms: dict[str, Room] = {}
        self.by_player: dict[str, str] = {}   # o'yinchi -> xona kodi (qayta ulanish uchun)
        self.waiting: dict[int, Room] = {}    # hozir to'lib borayotgan "Tez o'yin" xonalari (tikish miqdori bo'yicha alohida)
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

    def listing(self) -> list[dict]:
        """Ochiq xonalar: boshlanmagan va joyi bor."""
        out = [
            {"code": r.code, "name": r.name, "count": len(r.order), "size": r.size,
             "quick": r.quick, "stake": r.stake, "host": r.names.get(r.host, ""),
             "players": [{"name": r.names[p], "photo": r.photos.get(p)} for p in r.order[:4]]}
            for r in self.rooms.values()
            if r.listed and r.game is None and len(r.order) < r.size
        ]
        out.sort(key=lambda x: (-x["count"], x["name"]))
        return out[:30]

    # --- ichki ---
    def _new(self, host: str, **kw) -> Room:
        if len(self.rooms) >= MAX_ROOMS:
            raise GameError("Server hozir band, birozdan keyin urinib ko'ring")
        while True:
            code = "".join(random.choices(string.ascii_uppercase, k=5))
            if code not in self.rooms:
                break
        room = Room(code=code, host=host, **kw)
        self.rooms[code] = room
        return room

    def _enter(self, room: Room, user: dict):
        pid = user["id"]
        if pid not in room.order:
            if room.game:
                raise GameError("o'yin boshlangan")
            if len(room.order) >= room.size:
                raise GameError("xona to'la")
            room.order.append(pid)
        room.names[pid] = user["name"]
        room.photos[pid] = user.get("photo")
        room.deco[pid] = user.get("deco") or {}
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

    def humans(self, room: Room) -> list[str]:
        return [p for p in room.order if p not in room.bots]

    def _after(self, room: Room):
        g = room.game
        idle = g is None or g.winner
        humans = self.humans(room)
        if idle and (not room.sockets or not humans):
            self.destroy(room)
        elif g and not g.winner and humans and all(p in room.away for p in humans):
            self.destroy(room)  # hamma odam chiqib ketdi: botlar o'zicha o'ynab yotmasin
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
        if self.waiting.get(room.stake) is room:
            self.waiting.pop(room.stake, None)

    # --- ochiq amallar ---
    def _stake(self, stake) -> int:
        stake = int(stake or 0)
        if stake not in STAKES:
            raise GameError("noto'g'ri tikish miqdori")
        return stake

    def _afford(self, pid: str, stake: int):
        if stake and self.wallet and self.wallet.balance(pid) < stake:
            raise GameError(f"tikish uchun tanga yetmaydi (kerak: {stake})")

    def create(self, user: dict, room_name: str = "", size: int = 4, listed: bool = False, stake: int = 0) -> Room:
        size = max(2, min(MAX_PLAYERS, int(size)))
        room_name = (room_name or "").strip()[:24] or f"{user['name']} xonasi"
        stake = self._stake(stake)
        self._afford(user["id"], stake)
        self._free(user["id"])
        room = self._new(user["id"], name=room_name, size=size, listed=bool(listed))
        room.stake = stake
        self._enter(room, user)
        return room

    def join(self, code: str, user: dict) -> Room:
        room = self.rooms.get(code.upper())
        if not room:
            raise GameError("xona topilmadi")
        if user["id"] not in room.order:
            self._afford(user["id"], room.stake)
        self._free(user["id"], room)
        self._enter(room, user)
        return room

    def quick(self, user: dict, stake: int = 0) -> Room:
        """Tez o'yin: tikish miqdori bir xil bo'sh joyi bor xonaga qo'shadi, to'lsa (5 kishi) o'zi boshlaydi."""
        stake = self._stake(stake)
        self._afford(user["id"], stake)
        room = self.waiting.get(stake)
        if room and (room.game or room.code not in self.rooms or len(room.order) >= room.size):
            room = None
            self.waiting.pop(stake, None)
        self._free(user["id"], room)
        if room is None:
            room = self._new(user["id"], name="Tez o'yin", size=QUICK_SIZE, listed=True, quick=True)
            room.stake = stake
            self.waiting[stake] = room
        self._enter(room, user)
        if len(room.order) >= room.size:
            if stake and self.wallet:   # kutib turganlardan kimningdir tangasi kamaygan bo'lishi mumkin: ularni chiqaramiz
                for p in [p for p in room.order if p not in room.bots and self.wallet.balance(p) < stake]:
                    self.by_player.pop(p, None)
                    self._drop(room, p)
                if len(room.order) < room.size:
                    if user["id"] not in room.order:
                        raise GameError(f"tikish uchun tanga yetmaydi (kerak: {stake})")
                    return room
            self._begin(room)
        return room

    def _add_bot(self, room: Room):
        used = set(room.bots.values())
        free = [n for n in BOT_NAMES if n not in used]   # har safar tasodifiy raqiblar
        name = random.choice(free) if free else f"Bot {len(used) + 1}"
        bid = f"bot-{len(room.bots) + 1}"
        room.bots[bid] = name
        room.order.append(bid)
        room.names[bid] = name
        room.photos[bid] = None

    def add_bot(self, room: Room, pid: str):
        if pid != room.host:
            raise GameError("faqat xona egasi bot qo'shadi")
        if room.game or room.quick:
            raise GameError("bot qo'shib bo'lmaydi")
        if len(room.order) >= room.size:
            raise GameError("xona to'la")
        self._add_bot(room)
        self.dirty.add(room.code)

    def solo(self, user: dict, bots: int = 3, stake: int = 0) -> Room:
        """Botlar bilan o'ynash: odam + 1..5 bot, darhol boshlanadi."""
        bots = max(1, min(5, int(bots)))
        stake = self._stake(stake)
        self._afford(user["id"], stake)
        self._free(user["id"])
        room = self._new(user["id"], name="Klassik", size=bots + 1, listed=False, solo=True)
        room.stake = stake
        self._enter(room, user)
        for _ in range(bots):
            self._add_bot(room)
        self._begin(room)
        return room

    def _begin(self, room: Room):
        humans = [p for p in room.order if p not in room.bots]
        if room.stake and self.wallet:   # hamma tikishga tanga yetishini tekshirib, keyin yechamiz
            for p in humans:
                if self.wallet.balance(p) < room.stake:
                    raise GameError(f"{room.names.get(p, p)}: tikish uchun tanga yetmaydi")
            for p in humans:
                self.wallet.charge_stake(p, room.stake)
        room.away.clear()
        room.recorded = False
        room.rewards = {}
        room.game = Game(list(room.order), ranked=not room.quick and not room.solo and not room.bots)   # do'stlar xonasi (botsiz): bir nechta o'rin
        if self.waiting.get(room.stake) is room:
            self.waiting.pop(room.stake, None)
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
        room.order = [p for p in room.order if p in room.bots or (p not in room.away and p in room.sockets)]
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
