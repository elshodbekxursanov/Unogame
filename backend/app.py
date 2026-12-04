import asyncio
import contextlib
import json
import logging
import os
import random
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from uno.auth import validate_init_data
from uno.engine import GameError
from uno import pushup, shop
from uno.duel import DuelManager
from uno.rooms import RoomManager
from uno.store import AD_CAP, AD_COINS, SEASON_PRIZES, VIP_DAYS, VIP_STARS, Store, prune_backups
from uno.subs import Subscriptions, load_channels

load_dotenv()
log = logging.getLogger("uno")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
BRAND_NAME = "Karta Jangi"
ADSGRAM_BLOCK_ID = os.getenv("ADSGRAM_BLOCK_ID", "")     # Adsgram.ai: reklama bloki (bo'sh bo'lsa, reklama tugmasi chiqmaydi)
ADSGRAM_SECRET = os.getenv("ADSGRAM_SECRET", "")         # Adsgram mukofot havolasidagi maxfiy so'z
PAY_BOT_TOKEN = os.getenv("PAY_BOT_TOKEN", "")   # ikkinchi bot (to'lovlar uchun, faqat adminlar). Bo'sh bo'lsa, hammasi asosiy botda
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN", "")   # BotFather > Payments (Click/Payme): so'mda to'lov uchun. Bo'sh bo'lsa, faqat Stars
DEV = os.getenv("DEV") == "1"  # Telegramsiz brauzerda sinash uchun
TURN_SECONDS = float(os.getenv("TURN_SECONDS", "40"))              # bitta yurish uchun vaqt
DISCONNECT_SECONDS = float(os.getenv("DISCONNECT_SECONDS", "15"))  # aloqasi uzilgan o'yinchiga muhlat (qayta ulansin)
AWAY_SECONDS = float(os.getenv("AWAY_SECONDS", "2"))               # chiqib ketgan/javobsiz o'yinchi o'rniga avto-yurish
GRACE_SECONDS = float(os.getenv("GRACE_SECONDS", "120"))           # hamma uzilsa, xonani shuncha kutib turadi
BOT_DELAY = tuple(float(x) for x in os.getenv("BOT_DELAY", "1.8,2.8").split(","))  # botning o'ylash vaqti (soniya)
BACKUP_HOURS = float(os.getenv("BACKUP_HOURS", "6"))               # 0 bo'lsa, zaxira nusxa o'chiriladi
BACKUP_KEEP = int(os.getenv("BACKUP_KEEP", "20"))
MAX_MSG_BYTES = 4096
MAX_RECEIPT_BYTES = 1_500_000   # chek rasmi (base64) uchun alohida limit
RATE_LIMIT = (20.0, 40.0)  # bitta ulanish: sekundiga xabar, bir zumda ruxsat etilgan eng ko'pi
manager = RoomManager()
store = Store()
manager.wallet = store   # tikish: tanga tekshiruvi va yechilishi
BOT_NAME = ""  # botning username'i (Telegram o'zi aytadi)
tgbot = None  # Telegram Bot API (obunani tekshirish uchun), lifespan'da yaratiladi


async def _get_member(chat, user_id: int) -> str:
    m = await tgbot.get_chat_member(chat, user_id)
    if m.status == "restricted":
        return "member" if getattr(m, "is_member", False) else "left"
    return m.status


subs = Subscriptions(load_channels(store, os.getenv("REQUIRED_CHANNELS", "")), _get_member if BOT_TOKEN else None, store=store)
ADMIN_IDS = frozenset(int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x.strip().isdigit())
online: dict[str, int] = {}  # o'yinchi -> ochiq ulanishlar soni (onlayn hisobi uchun)


def run_backup():
    if store.path == ":memory:":
        return
    folder = Path(os.getenv("BACKUP_DIR", str(Path(store.path).parent / "backups")))
    store.backup(str(folder / time.strftime("uno-%Y%m%d-%H%M%S.db")))
    prune_backups(str(folder), BACKUP_KEEP)


async def backup_loop():
    while BACKUP_HOURS > 0:
        try:
            await asyncio.to_thread(run_backup)
        except Exception:
            log.exception("zaxira nusxa olinmadi")
        await asyncio.sleep(BACKUP_HOURS * 3600)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    global tgbot, BOT_NAME
    tasks = [asyncio.create_task(backup_loop())]
    if BOT_TOKEN:
        from aiogram import Bot
        from bot import run_bot
        tgbot = Bot(BOT_TOKEN)
        try:
            BOT_NAME = (await tgbot.get_me()).username or ""   # chek yuborish havolasi uchun
        except Exception:
            log.exception("bot username olinmadi")
        if subs.channels:
            log.info("majburiy obuna: %s", ", ".join(c.name for c in subs.channels))
        tasks.append(asyncio.create_task(run_bot(tgbot, subs, store, ADMIN_IDS, stats)))
        import reminders
        from bot import webapp_kb
        tasks.append(asyncio.create_task(reminders.reminder_loop(tgbot, store, webapp_kb)))
        if PAY_BOT_TOKEN and ADMIN_IDS:
            import bot as bot_module
            import paybot
            bot_module.PAYBOT = paybot.Api
            tasks.append(asyncio.create_task(paybot.run_paybot(Bot(PAY_BOT_TOKEN), tgbot, store, ADMIN_IDS)))
            log.info("to'lov boti ishga tushdi")
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(lifespan=lifespan)


class Bucket:
    """Bitta ulanish uchun so'rovlar tezligini cheklaydi (suiiste'moldan himoya)."""
    def __init__(self, rate: float = 20.0, burst: float = 40.0):
        self.rate, self.burst, self.tokens, self.t = rate, burst, burst, time.monotonic()

    def take(self) -> bool:
        now = time.monotonic()
        self.tokens = min(self.burst, self.tokens + (now - self.t) * self.rate)
        self.t = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


def stats() -> dict:
    """Onlayn ko'rsatkichlar: nechta o'yinchi kirgan, nechtasi o'ynayapti, nechta ochiq xona bor."""
    rooms = list(manager.rooms.values())
    playing = [r for r in rooms if r.game and not r.game.winner]
    return {
        "online": len(online),
        "playing": sum(len(manager.humans(r)) for r in playing),
        "games": len(playing),
        "open_rooms": sum(1 for r in rooms if r.listed and r.game is None and len(r.order) < r.size),
    }


async def notify_admins_withdrawal(w: dict, name: str):
    """Yangi pul yechish so'rovi: adminlarga tugmalar bilan xabar."""
    import bot as bot_module
    if bot_module.PAYBOT:   # to'lov boti ulangan: so'rov o'sha yerga
        await bot_module.PAYBOT.notify_withdrawal(w, name)
        return
    if not tgbot:
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ To'landi", callback_data=f"wd:ok:{w['id']}"),
                                                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"wd:no:{w['id']}")]])
    text = (f"💸 <b>Pul yechish so'rovi #{w['id']}</b>\nFoydalanuvchi: {name} (ID {w['user_id']})\n"
            f"Tanga: {w['coins']:,} → <b>{w['som']:,} so'm</b>\nRekvizit: <code>{w['details']}</code>\n\n"
            "To'lovni o'zingiz qilgach «To'landi» ni bosing. Rad etsangiz, tanga foydalanuvchiga qaytadi.")
    for admin in ADMIN_IDS:
        with contextlib.suppress(Exception):
            await tgbot.send_message(admin, text, reply_markup=kb, parse_mode="HTML")


async def deliver_receipt(tp: dict, name: str, raw: bytes):
    """Ilovadan yuklangan chek rasmini adminlarga (to'lov botiga yoki asosiy botga) tugmalar bilan uzatadi."""
    import bot as bot_module
    if bot_module.PAYBOT:
        await bot_module.PAYBOT.notify_topup(tp, name, raw, "chek.jpg", True)
        return
    if not tgbot:
        return
    from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"tp:ok:{tp['id']}"),
                                                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"tp:no:{tp['id']}")]])
    caption = (f"💳 <b>Tanga to'lovi #{tp['id']}</b>\nFoydalanuvchi: {name} (ID {tp['user_id']})\n"
               f"Paket: {tp['coins']:,} tanga → <b>{tp['som']:,} so'm</b>")
    for admin in ADMIN_IDS:
        with contextlib.suppress(Exception):
            await tgbot.send_photo(admin, BufferedInputFile(raw, filename="chek.jpg"), caption=caption, reply_markup=kb, parse_mode="HTML")


async def need_sub(pid: str, fresh: bool = False) -> list[dict]:
    """Obuna bo'lmagan kanallar (majburiy obuna yoqilmagan yoki dev rejimda: bo'sh)."""
    if not subs.enabled or not pid.isdigit():
        return []
    return await subs.missing(int(pid), fresh)


async def broadcast(room):
    for pid, ws in list(room.sockets.items()):
        with contextlib.suppress(Exception):
            await ws.send_json({"type": "state", **room.snapshot(pid)})


def schedule(room):
    """Navbat taymerini qayta o'rnatadi: bot, uzilgan va javobsiz o'yinchi uchun avto-yurish."""
    if room.task:
        room.task.cancel()
        room.task = None
    g = room.game
    if room.code not in manager.rooms or not g or g.winner:
        room.deadline = room.turn_total = 0
        return
    if not room.sockets:
        delay, room.deadline = GRACE_SECONDS, 0
    else:
        pid = g.current
        if pid in room.bots:
            delay = random.uniform(*BOT_DELAY)
        elif pid in room.away:
            delay = AWAY_SECONDS
        elif pid not in room.sockets:
            delay = DISCONNECT_SECONDS
        else:
            delay = TURN_SECONDS
        room.turn_total, room.deadline = delay, time.time() + delay
    room.task = asyncio.create_task(_watch(room, delay))


def bot_turn(room, g, pid):
    """Botning bitta harakati. UNO'ni ba'zan 'unutadi', odam UNO demasa ushlab oladi."""
    human_vulnerable = g.vulnerable and g.vulnerable not in room.bots
    if human_vulnerable and random.random() < 0.6:
        g.catch(pid)
        return
    hand = g.hands[pid]
    if g.drawn is None and not any(g.playable(c, hand) for c in hand):
        g.draw(pid)  # tortilgan karta mos kelsa, keyingi qadamda o'ynaydi
    else:
        g.auto_move(pid, uno=random.random() < 0.8)


async def _watch(room, delay):
    try:
        await asyncio.sleep(delay)
    except asyncio.CancelledError:
        return
    room.task = None
    g = room.game
    if room.code not in manager.rooms or not g or g.winner:
        return
    if not room.sockets:
        manager.destroy(room)
        return
    pid = g.current
    with contextlib.suppress(GameError):
        if pid in room.bots:
            bot_turn(room, g, pid)
        else:
            room.away.add(pid)  # vaqtida yurmadi: qaytguncha tez avto-yurish
            g.auto_move(pid)
    await flush(room)


def finish(room):
    """O'yin tugaganda natijani bir marta statistikaga yozadi (faqat odamlar). Taklif mukofotlari ro'yxatini qaytaradi."""
    g = room.game
    if not g or not g.winner or room.recorded:
        return []
    room.recorded = True
    humans = [p for p in g.players if p not in room.bots]
    away = [p for p in humans if p in room.away and p != g.winner]
    players = [p for p in humans if p not in away]
    room.rewards = store.record_game(g.winner, players, away, vs_bots=bool(room.bots), stake=room.stake,
                                      placing=[p for p in g.out if p not in room.bots] if g.ranked else None)
    notes = []
    for pid in players:  # do'st taklifi bilan kelgan odam birinchi o'yinini tugatdi: mukofot
        bonus = store.settle_referral(pid)
        if bonus:
            room.rewards[pid]["bonus"] = bonus["coins_invited"]
            notes.append(bonus)
    return notes


bg_tasks: set = set()


async def notify_referrer(note: dict):
    """Do'sti birinchi o'yinini tugatganda taklif qilganga botdan xabar (muvaffaqiyatsiz bo'lsa, jim)."""
    if not tgbot or not str(note["referrer"]).isdigit():
        return
    try:
        await tgbot.send_message(int(note["referrer"]),
                                 f"🎁 Do'stingiz o'yin o'ynadi! Sizga +{note['coins_referrer']} 🪙 tanga qo'shildi.")
    except Exception:
        log.info("taklif xabari yuborilmadi: %s", note["referrer"])


async def flush(room=None):
    """Holati o'zgargan xonalarga yangilanishni yuboradi va taymerlarni o'rnatadi."""
    rooms = manager.drain()
    if room is not None and room.code in manager.rooms and room not in rooms:
        rooms.append(room)
    for r in rooms:
        for note in finish(r):
            task = asyncio.create_task(notify_referrer(note))
            bg_tasks.add(task)
            task.add_done_callback(bg_tasks.discard)
        await broadcast(r)
        schedule(r)


async def attach(room, pid, ws):
    old = room.sockets.get(pid)
    room.sockets[pid] = ws
    room.away.discard(pid)
    if old is not None and old is not ws:
        with contextlib.suppress(Exception):
            await old.close()


async def authenticate(msg: dict) -> dict | None:
    if DEV and msg.get("dev"):
        return {"id": str(msg["dev"]["id"]), "name": str(msg["dev"]["name"])[:24], "photo": None}
    return validate_init_data(msg.get("initData", ""), BOT_TOKEN)


@app.get("/adsgram/reward")
async def adsgram_reward(userid: str = "", secret: str = ""):
    """Adsgram reklama ko'rilgach shu havolani o'zi chaqiradi (server-server): foydalanuvchiga tanga beriladi."""
    import hmac
    if not ADSGRAM_SECRET or not hmac.compare_digest(secret, ADSGRAM_SECRET) or not userid.isdigit():
        return {"ok": False}
    try:
        store.ad_reward(userid)
    except ValueError:
        return {"ok": False}
    return {"ok": True}


duels = DuelManager(store)           # 1vs1 surilish duellari
duel_socks: dict[str, WebSocket] = {}    # pid -> oxirgi ulanish
duel_timers: dict[str, asyncio.Task] = {}


async def duel_send(pid: str, msg: dict):
    ws = duel_socks.get(pid)
    if ws:
        with contextlib.suppress(Exception):
            await ws.send_json({"type": "duel", **msg})


async def duel_push(d):
    for p in d.players:
        await duel_send(p["id"], {"kind": "state", "duel": d.view()})


async def duel_finish(d):
    res = duels.finish(d)
    tm = duel_timers.pop(d.code, None)
    if tm and tm is not asyncio.current_task():
        tm.cancel()
    for pid, r in (res or {}).items():
        await duel_send(pid, {"kind": "result", "res": r, "profile": store.profile(pid), "me": store.pushup_info(pid)})


async def duel_timer(d):
    await asyncio.sleep(max(0.0, duels.deadline(d) - time.monotonic()))
    await duel_finish(d)


async def duel_after_ready(d):
    await duel_push(d)
    if d.state == "run" and d.code not in duel_timers:
        duel_timers[d.code] = asyncio.create_task(duel_timer(d))


async def duel_leave(pid: str):
    d, cancelled = duels.leave(pid)
    if d and d.state != "run":
        if cancelled:
            for p in d.players:
                await duel_send(p["id"], {"kind": "left"})
        else:
            await duel_push(d)


pushup_games: dict[str, dict] = {}   # pid -> davom etayotgan surilish dueli


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    room = None
    user = None
    counted = False
    last_react = 0.0
    bucket = Bucket(*RATE_LIMIT)
    try:
        text = await ws.receive_text()
        try:
            user = await authenticate(json.loads(text[:MAX_MSG_BYTES]))
        except ValueError:
            user = None
        if not user:
            await ws.send_json({"type": "error", "code": "auth",
                                "message": "Sessiya eskirgan yoki noto'g'ri. Ilovani Telegram'dan qayta oching"})
            return await ws.close()
        pid = user["id"]
        online[pid] = online.get(pid, 0) + 1
        counted = True
        store.touch(pid, user["name"], user.get("photo"))
        user["deco"] = store.deco(pid)
        room = manager.current(pid)  # sahifa qayta ochilsa yoki aloqa tiklansa, o'yinga qaytadi
        await ws.send_json({"type": "hello", "profile": store.profile(pid), "in_room": bool(room), "stats": stats(),
                            "admin": pid.isdigit() and int(pid) in ADMIN_IDS, "need_sub": await need_sub(pid)})
        duel_socks[pid] = ws
        if (cd := duels.current(pid)) and cd.state == "run":     # aloqa tiklandi: davom etayotgan duelga qaytadi
            await duel_send(pid, {"kind": "state", "duel": cd.view()})
        if room:
            await attach(room, pid, ws)
            await flush(room)
        while True:
            text = await ws.receive_text()
            if not bucket.take():
                await ws.send_json({"type": "error", "message": "Juda tez, sekinroq"})
                continue
            if len(text) > (MAX_RECEIPT_BYTES if text.startswith('{"type":"receipt"') else MAX_MSG_BYTES):
                await ws.send_json({"type": "error", "message": "Xabar juda katta"})
                continue
            try:
                msg = json.loads(text)
                t = msg.get("type")
                if t == "check_sub":
                    await ws.send_json({"type": "sub", "need_sub": await need_sub(pid, fresh=True)})
                    continue
                if t == "join" and str(msg.get("code", "")).upper() in duels.duels and str(msg.get("code", "")).upper() not in manager.rooms:
                    t = "duel_join"     # taklif havolasi duel kodini «join» sifatida yuboradi
                if t in ("create", "join", "quick", "solo"):
                    missing = await need_sub(pid)
                    if missing:  # obuna bo'lmaguncha o'yinga kirib bo'lmaydi
                        await ws.send_json({"type": "sub", "need_sub": missing})
                        continue
                    if t == "create":
                        room = manager.create(user, str(msg.get("name", "")), int(msg.get("size", 4)), bool(msg.get("listed")), int(msg.get("stake", 0)))
                    elif t == "join":
                        room = manager.join(str(msg["code"]), user)
                    elif t == "solo":
                        room = manager.solo(user, int(msg.get("bots", 3)), int(msg.get("stake", 0)))
                    else:
                        room = manager.quick(user, int(msg.get("stake", 0)))
                    await attach(room, pid, ws)
                elif t == "leave":
                    if room:
                        manager.leave_room(room, pid)
                        room = None
                    await ws.send_json({"type": "left"})
                elif t == "rooms":
                    await ws.send_json({"type": "rooms", "rooms": manager.listing(), "stats": stats()})
                    continue
                elif t == "stats":
                    await ws.send_json({"type": "stats", "stats": stats()})
                    continue
                elif t == "admin_stats":   # faqat adminlarga: /start statistikasi va manbalar
                    if pid.isdigit() and int(pid) in ADMIN_IDS:
                        await ws.send_json({"type": "admin_stats", "stats": stats(), "starts": store.start_stats(),
                                            "players": store.count_players(), "sources": store.source_stats(10)})
                    continue
                elif t == "buy_coins":
                    pack = shop.PACKS.get(str(msg.get("pack", "")))
                    method = "som" if msg.get("method") == "som" else "stars"
                    if not pack or not tgbot or (method == "som" and not PAYMENT_TOKEN):
                        await ws.send_json({"type": "error", "message": "To'lov hozir mavjud emas"})
                        continue
                    from aiogram.types import LabeledPrice
                    kw = ({"currency": "UZS", "provider_token": PAYMENT_TOKEN, "prices": [LabeledPrice(label=f"{pack['coins']:,} tanga", amount=pack["som"] * 100)]}
                          if method == "som" else
                          {"currency": "XTR", "provider_token": "", "prices": [LabeledPrice(label=f"{pack['coins']:,} tanga", amount=pack["stars"])]})
                    url = await tgbot.create_invoice_link(title=f"{pack['coins']:,} tanga", description=f"{BRAND_NAME}: {pack['coins']:,} tanga",
                                                          payload=f"pack:{msg['pack']}:{pid}", **kw)
                    await ws.send_json({"type": "invoice", "url": url})
                    continue
                elif t == "lang":   # tanlangan til: bot xabarlari ham shu tilda keladi
                    with contextlib.suppress(ValueError):
                        store.set_lang(pid, str(msg.get("lang", "")))
                    continue
                elif t == "topup":
                    card = store.get_setting("pay_card")
                    if not card:
                        await ws.send_json({"type": "error", "message": "To'lov hozir mavjud emas"})
                        continue
                    try:
                        tp = store.create_topup(pid, str(msg.get("pack", "")))
                    except ValueError as e:
                        await ws.send_json({"type": "error", "message": str(e)})
                        continue
                    await ws.send_json({"type": "topup", "topup": tp, "bot": BOT_NAME, "support": store.get_setting("support") or "", "card": {"number": card, "owner": store.get_setting("pay_owner") or ""}})
                    continue
                elif t == "receipt":
                    import base64
                    pend = store.topups(pid, pending_only=True, limit=1)
                    if not pend:
                        await ws.send_json({"type": "error", "message": "avval paketni tanlang"})
                        continue
                    try:
                        raw = base64.b64decode(str(msg.get("image", "")).split(",")[-1], validate=False)
                    except Exception:
                        raw = b""
                    if not (1000 < len(raw) <= 1_100_000) or not (raw[:3] == b"\xff\xd8\xff" or raw[:8] == b"\x89PNG\r\n\x1a\n"):
                        await ws.send_json({"type": "error", "message": "chek rasmi noto'g'ri yoki juda katta"})
                        continue
                    tp = store.attach_receipt(pid, "app")
                    asyncio.create_task(deliver_receipt(tp, user["name"], raw))
                    await ws.send_json({"type": "topup", "pending": store.topups(pid, pending_only=True, limit=1), "bot": BOT_NAME, "support": store.get_setting("support") or "", "sent": True,
                                        "card": {"number": store.get_setting("pay_card") or "", "owner": store.get_setting("pay_owner") or ""}})
                    continue
                elif t == "topup_info":
                    card = store.get_setting("pay_card")
                    await ws.send_json({"type": "topup", "pending": store.topups(pid, pending_only=True, limit=1), "bot": BOT_NAME,
                                        "support": store.get_setting("support") or "", "card": {"number": card, "owner": store.get_setting("pay_owner") or ""} if card else None})
                    continue
                elif t == "withdraw_info":
                    prof = store.profile(pid)
                    await ws.send_json({"type": "withdraw", "config": store.withdraw_config(), "items": store.withdrawals(pid), "profile": prof,
                                        "support": store.get_setting("support") or "", "exempt": bool(prof.get("wd_free")) or (pid.isdigit() and int(pid) in ADMIN_IDS)})
                    continue
                elif t == "withdraw":
                    try:
                        w = store.request_withdrawal(pid, int(msg.get("coins", 0)), str(msg.get("details", "")),
                                                     exempt=pid.isdigit() and int(pid) in ADMIN_IDS)
                    except (ValueError, TypeError) as e:
                        await ws.send_json({"type": "error", "message": str(e) if isinstance(e, ValueError) else "Noto'g'ri miqdor"})
                        continue
                    asyncio.create_task(notify_admins_withdrawal(w, user["name"]))
                    prof = store.profile(pid)
                    await ws.send_json({"type": "withdraw", "config": store.withdraw_config(), "items": store.withdrawals(pid), "profile": prof,
                                        "exempt": bool(prof.get("wd_free")) or (pid.isdigit() and int(pid) in ADMIN_IDS), "created": True})
                    continue
                elif t == "tasks":
                    prof = store.profile(pid)
                    await ws.send_json({"type": "tasks", "tasks": store.tasks_today(pid), "profile": prof, "vip_stars": VIP_STARS, "vip_days": VIP_DAYS,
                                        "ads": {"block": ADSGRAM_BLOCK_ID, "coins": AD_COINS, "left": max(0, AD_CAP - (prof["ad_n"] if prof["ad_day"] == store._day() else 0))} if ADSGRAM_BLOCK_ID else None,
                                        "prize": store.get_setting("prize") or ""})
                    continue
                elif t == "claim_task":
                    try:
                        got = store.claim_task(pid, str(msg.get("key", "")))
                    except ValueError as e:
                        await ws.send_json({"type": "error", "message": str(e)})
                        continue
                    prof = store.profile(pid)
                    await ws.send_json({"type": "tasks", "tasks": store.tasks_today(pid), "profile": prof, "got": got, "vip_stars": VIP_STARS, "vip_days": VIP_DAYS,
                                        "ads": None if not ADSGRAM_BLOCK_ID else {"block": ADSGRAM_BLOCK_ID, "coins": AD_COINS, "left": max(0, AD_CAP - (prof["ad_n"] if prof["ad_day"] == store._day() else 0))},
                                        "prize": store.get_setting("prize") or ""})
                    continue
                elif t == "spin":
                    try:
                        res = store.spin_wheel(pid)
                    except ValueError as e:
                        await ws.send_json({"type": "error", "message": str(e)})
                        continue
                    await ws.send_json({"type": "spin", "result": res, "profile": store.profile(pid)})
                    continue
                elif t == "weekly":
                    await ws.send_json({"type": "weekly", "rows": store.weekly_top(), "left": store.week_left(), "prize": store.get_setting("prize") or "", "me": store.profile(pid)})
                    continue
                elif t == "season":
                    await ws.send_json({"type": "season", "rows": store.season_top(), "me": store.season_me(pid), "left": store.season_left(),
                                        "number": store.season_id() + 1, "prizes": list(SEASON_PRIZES)})
                    continue
                elif t == "buy_vip":
                    if not tgbot:
                        await ws.send_json({"type": "error", "message": "To'lov hozir mavjud emas"})
                        continue
                    from aiogram.types import LabeledPrice
                    url = await tgbot.create_invoice_link(title=f"VIP {VIP_DAYS} kun", description=f"{BRAND_NAME}: VIP {VIP_DAYS} kun. Kunlik bonus x2, 2 ta g'ildirak urinishi, VIP belgisi",
                                                          payload=f"vip:vip30:{pid}", currency="XTR", provider_token="", prices=[LabeledPrice(label=f"VIP {VIP_DAYS} kun", amount=VIP_STARS)])
                    await ws.send_json({"type": "invoice", "url": url})
                    continue
                elif t == "daily":
                    try:
                        got = store.claim_daily(pid)
                    except ValueError as e:
                        await ws.send_json({"type": "error", "message": str(e)})
                        continue
                    await ws.send_json({"type": "profile", "profile": store.profile(pid), "daily": got})
                    continue
                elif t == "shop":
                    await ws.send_json({"type": "shop", "items": shop.ITEMS, "cats": shop.CATS, "fit_cats": shop.FIT_CATS, "sell_rate": shop.SELL_RATE, "packs": shop.PACKS, "som_pay": bool(PAYMENT_TOKEN), "support": store.get_setting("support") or "", "card_pay": bool(store.get_setting("pay_card")), "profile": store.profile(pid)})
                    continue
                elif t in ("buy", "equip", "sell"):
                    try:
                        {"buy": store.buy, "equip": store.equip, "sell": store.sell}[t](pid, str(msg.get("item", "")))
                    except ValueError as e:
                        await ws.send_json({"type": "error", "message": str(e)})
                        continue
                    user["deco"] = store.deco(pid)
                    if room:
                        room.deco[pid] = user["deco"]
                        manager.dirty.add(room.code)
                        await flush(room)
                    await ws.send_json({"type": "shop", "items": shop.ITEMS, "cats": shop.CATS, "sell_rate": shop.SELL_RATE, "packs": shop.PACKS, "som_pay": bool(PAYMENT_TOKEN), "card_pay": bool(store.get_setting("pay_card")), "profile": store.profile(pid)})
                    continue
                elif t.startswith("duel_"):
                    duel_socks[pid] = ws
                    if t in ("duel_create", "duel_quick", "duel_join"):
                        missing = await need_sub(pid)
                        if missing:
                            await ws.send_json({"type": "sub", "need_sub": missing})
                            continue
                        taken = manager.rooms.__contains__
                        if t == "duel_create":
                            d = duels.create(user, int(msg.get("stake", 0)), False, taken, pushup.ex_ok(msg.get("ex")), bool(msg.get("listed")))
                        elif t == "duel_quick":
                            d = duels.quick(user, int(msg.get("stake", 0)), taken, pushup.ex_ok(msg.get("ex")))
                        else:
                            d = duels.join(str(msg.get("code", "")), user)
                        await duel_push(d)
                    elif t == "duel_rooms":
                        await ws.send_json({"type": "duel", "kind": "rooms", "rooms": duels.listing()})
                    elif t == "duel_leave":
                        await duel_leave(pid)
                        await ws.send_json({"type": "duel", "kind": "left"})
                    elif t == "duel_ready":
                        await duel_after_ready(duels.set_ready(pid))
                    elif t == "duel_rep":
                        d = duels.current(pid)
                        if d and duels.rep(pid, int(msg.get("n", 0))):
                            for p in d.players:
                                if p["id"] != pid:
                                    await duel_send(p["id"], {"kind": "rep", "n": d.reps[pid]})
                    elif t == "duel_done":
                        d = duels.duels.get(duels.by_player.get(pid, ""))
                        if d and duels.done(pid, int(msg.get("n", 0))):
                            await duel_finish(d)
                    elif t == "duel_state":
                        d = duels.current(pid)
                        await ws.send_json({"type": "duel", "kind": "state" if d else "left", **({"duel": d.view()} if d else {})})
                    continue
                elif t == "pushup_info":
                    store.finalize_fit_weeks()
                    wk = store.pushup_weekly(10)
                    await ws.send_json({"type": "pushup", "kind": "info", "me": store.pushup_info(pid), "top": store.pushup_top(10), "weekly": wk, "week_left": store.week_left(),
                                        "prizes": list(pushup.PRIZES), "min_duels": pushup.MIN_DUELS, "last": store.fit_last_prizes(),
                                        "exercises": {k: v["max"] for k, v in pushup.EXERCISES.items()}, "duration": pushup.DURATION, "daily": pushup.DAILY_REWARDED})
                    continue
                elif t == "pushup_start":
                    missing = await need_sub(pid)
                    if missing:
                        await ws.send_json({"type": "sub", "need_sub": missing})
                        continue
                    ex = pushup.ex_ok(msg.get("ex"))
                    boss = pushup.make_boss(store.pushup_info(pid)["elo"], ex=ex)
                    pushup_games[pid] = {"boss": boss, "t0": time.monotonic(), "ex": ex}
                    await ws.send_json({"type": "pushup", "kind": "start", "boss": boss, "ex": ex, "duration": pushup.DURATION})
                    continue
                elif t == "pushup_done":
                    g = pushup_games.pop(pid, None)
                    if not g:
                        raise GameError("duel boshlanmagan")
                    if time.monotonic() - g["t0"] < pushup.DURATION - 2:   # 30 soniya o'tmay natija yuborib bo'lmaydi
                        raise GameError("duel hali tugamadi")
                    res = store.pushup_finish(pid, int(msg.get("reps", 0)), g["boss"], ex=g["ex"])
                    await ws.send_json({"type": "pushup", "kind": "result", "res": res, "me": store.pushup_info(pid), "profile": store.profile(pid)})
                    continue
                elif t == "profile":
                    await ws.send_json({"type": "profile", "profile": store.profile(pid)})
                    continue
                elif t == "rank":
                    await ws.send_json({"type": "rank", "rows": store.top(10), "me": store.profile(pid)})
                    continue
                elif room is None:
                    raise GameError("avval xonaga kiring")
                elif t == "react":   # o'yin paytida emoji-reaksiya (faqat sotib olingan to'plamlardan)
                    e = str(msg.get("e", ""))[:8]
                    if e not in store.profile(pid).get("emojis", []):
                        raise GameError("bu reaksiya sizda yo'q")
                    now = time.time()
                    if now - last_react < 1.2:
                        continue
                    last_react = now
                    for ws2 in list(room.sockets.values()):
                        with contextlib.suppress(Exception):
                            await ws2.send_json({"type": "react", "from": pid, "e": e})
                    continue
                elif t == "start":
                    manager.start(room, pid)
                elif t == "addbot":
                    manager.add_bot(room, pid)
                elif t == "rematch":
                    manager.rematch(room, pid)
                elif t in ("play", "draw", "pass", "uno", "catch"):
                    g = room.game
                    if not g:
                        raise GameError("o'yin boshlanmagan")
                    if t == "play":
                        g.play(pid, int(msg["index"]), msg.get("color"), bool(msg.get("uno")), [int(x) for x in (msg.get("more") or [])][:10])
                    elif t == "draw":
                        g.draw(pid)
                    elif t == "pass":
                        g.pass_turn(pid)
                    elif t == "uno":
                        g.say_uno(pid)
                    else:
                        g.catch(pid)
                    if t in ("play", "draw", "pass"):
                        room.away.discard(pid)
                else:
                    raise GameError("noma'lum buyruq")
                await flush(room)
            except GameError as e:
                await ws.send_json({"type": "error", "message": str(e)})
            except (KeyError, AttributeError, ValueError, TypeError):
                await ws.send_json({"type": "error", "message": "Noto'g'ri so'rov"})
    except (WebSocketDisconnect, RuntimeError):
        pass  # mijoz ketdi (RuntimeError: yopilgan ulanishga yozishga urinish)
    finally:
        if counted:
            n = online.get(user["id"], 1) - 1
            if n > 0:
                online[user["id"]] = n
            else:
                online.pop(user["id"], None)
        if user and duel_socks.get(user["id"]) is ws:
            duel_socks.pop(user["id"], None)
            with contextlib.suppress(Exception):
                await duel_leave(user["id"])      # kutish xonasidan chiqadi; boshlangan duel davom etadi (yutqazadi)
        if user and room and room.sockets.get(user["id"]) is ws:
            manager.disconnect(room, user["id"])
            await flush()


dist = Path(__file__).parent.parent / "frontend" / "dist"
if dist.exists():
    class WebFiles(StaticFiles):
        """index.html har safar qayta tekshiriladi (Telegram eski sahifani keshda ushlab qolmasin); /assets/* nomida hash bor: uzoq keshlanadi."""
        async def get_response(self, path, scope):
            resp = await super().get_response(path, scope)
            if path.startswith("assets/"):
                resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
            elif path in ("", ".", "index.html") or path.endswith((".html", ".task")):
                resp.headers["Cache-Control"] = "no-cache"
            return resp

    app.mount("/", WebFiles(directory=dist, html=True), name="web")
