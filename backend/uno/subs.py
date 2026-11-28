"""Majburiy kanal obunasi: foydalanuvchi kanallarga a'zomi, tekshiradi."""
import logging
import re
import time
from dataclasses import dataclass

log = logging.getLogger("uno.subs")
MEMBER_STATUSES = {"creator", "administrator", "member"}
USERNAME = re.compile(r"^@[A-Za-z][A-Za-z0-9_]{4,31}$")  # Telegram: 5-32 belgi


@dataclass(frozen=True)
class Channel:
    chat: str | int   # "@username" yoki -100... (yopiq kanal)
    url: str          # obuna bo'lish havolasi
    name: str         # tugmada ko'rinadigan nom


def parse_channels(spec: str) -> list[Channel]:
    """Format: `@kanal1,@kanal2` yoki yopiq kanal uchun `-1001234567890|https://t.me/+havola|Nomi` (nom ixtiyoriy)."""
    out = []
    for i, item in enumerate(x.strip() for x in (spec or "").split(",")):
        if not item:
            continue
        parts = [x.strip() for x in item.split("|")]
        chat, url, title = parts[0], (parts[1] if len(parts) > 1 else ""), (parts[2] if len(parts) > 2 else "")
        if chat.startswith("@"):
            if not USERNAME.match(chat):
                raise ValueError(f"noto'g'ri kanal nomi (5-32 belgi, harf/raqam/_): {item!r}")
            out.append(Channel(chat, url or f"https://t.me/{chat[1:]}", title or chat))
        else:
            try:
                chat_id = int(chat)
            except ValueError:
                raise ValueError(f"kanal @nom yoki -100... raqam bo'lishi kerak: {item!r}") from None
            if not url.startswith("https://"):
                raise ValueError(f"yopiq kanal uchun havola kerak: {chat}|https://t.me/+... ({item!r})")
            out.append(Channel(chat_id, url, title or f"Kanal {i + 1}"))
    return out


def _clean(text: str) -> str:
    return text.replace(",", " ").replace("|", " ").strip()


def format_channels(channels: list[Channel]) -> str:
    """parse_channels'ning teskarisi: bazada saqlash uchun matn."""
    items = []
    for c in channels:
        if isinstance(c.chat, str):  # oddiy ochiq kanal (standart havola va nom) qisqa yoziladi
            plain = c.url == f"https://t.me/{c.chat[1:]}" and c.name == c.chat
            items.append(c.chat if plain else f"{c.chat}|{c.url}|{_clean(c.name)}")
        else:
            items.append(f"{c.chat}|{c.url}|{_clean(c.name)}")
    return ",".join(items)


def load_channels(store, env_spec: str) -> list[Channel]:
    """Bot orqali saqlangan ro'yxat bo'lsa, o'sha; bo'lmasa .env dagi REQUIRED_CHANNELS."""
    saved = store.get_setting("required_channels") if store else None
    if saved is not None:
        try:
            return parse_channels(saved)
        except ValueError:
            log.error("bazadagi kanallar ro'yxati buzuq, .env dagisi ishlatiladi: %r", saved)
    return parse_channels(env_spec)


class Subscriptions:
    """`get_member(chat, user_id)` a'zolik holatini qaytaradi: creator/administrator/member/left/kicked."""

    def __init__(self, channels: list[Channel], get_member=None, ttl: float = 300.0, ttl_missing: float = 3.0, store=None):
        self.channels = channels
        self.store = store
        self.get_member = get_member
        self.ttl = ttl                  # obuna bo'lganlar natijasi shuncha saqlanadi
        self.ttl_missing = ttl_missing  # obuna bo'lmaganlar: qayta-qayta so'rovdan himoya
        self.cache: dict[int, tuple[float, list[dict]]] = {}

    def set_channels(self, channels: list[Channel]):
        """Ro'yxatni almashtiradi (darhol kuchga kiradi) va bazaga saqlaydi."""
        self.channels = list(channels)
        self.cache.clear()
        if self.store:
            self.store.set_setting("required_channels", format_channels(self.channels))

    @property
    def enabled(self) -> bool:
        return bool(self.channels) and self.get_member is not None

    async def missing(self, user_id: int, fresh: bool = False) -> list[dict]:
        """Foydalanuvchi obuna bo'lmagan kanallar [{name, url}]. Bo'sh ro'yxat: hammasi joyida."""
        if not self.enabled:
            return []
        hit = self.cache.get(user_id)
        if hit and not fresh:
            age = time.monotonic() - hit[0]
            if age < (self.ttl if not hit[1] else self.ttl_missing):
                return hit[1]
        miss = []
        for ch in self.channels:
            try:
                status = await self.get_member(ch.chat, user_id)
            except Exception:
                # Bot kanalda admin emas / kanal topilmadi / tarmoq xatosi: foydalanuvchilarni to'sib qo'ymaymiz
                log.exception("kanal tekshirib bo'lmadi: %s (bot kanalda admin bo'lishi kerak)", ch.chat)
                continue
            if status not in MEMBER_STATUSES:
                miss.append({"name": ch.name, "url": ch.url})
        self.cache[user_id] = (time.monotonic(), miss)
        if len(self.cache) > 20000:  # xotira cheklovi
            self.cache.clear()
        return miss
