"""To'lov boti: faqat adminlar uchun. Pul yechish so'rovlari soat oralig'i bo'yicha alohida saqlanadi (14:00–15:00 ...),
kunlik kirim-chiqim bazaga yoziladi, bazani botdan ko'rish va CSV qilib olish mumkin, foydalanuvchiga chek yuborish mumkin.
Botning o'zi yuborgan xabarlar har 24 soatda o'chiriladi (baza yozuvlari saqlanadi)."""
import asyncio
import contextlib
import csv
import io
import logging
import re
import time

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.types import (BotCommand, BufferedInputFile, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message)

from uno.botlang import tr

log = logging.getLogger("paybot")
pdp = Dispatcher()
S = {"bot": None, "main": None, "store": None, "admins": frozenset(), "awaiting": {}}   # umumiy holat
CLEAN_AFTER = 24 * 3600


COMMANDS = [
    ("menu", "Menyu"), ("soat", "So'rovlar soat oralig'i bo'yicha"), ("kunlik", "Kunlik kirim-chiqim"), ("hafta", "7 kunlik hisobot"),
    ("eksport", "Bazani CSV qilib olish"), ("userlar", "Hamma foydalanuvchilar (ID bilan)"), ("qidir", "Ism yoki ID bo'yicha qidirish"), ("user", "Foydalanuvchi ma'lumoti: ID"), ("chek", "Foydalanuvchiga chek yuborish: ID"),
    ("bekor", "Chek yuborishni bekor qilish"), ("tanga_ber", "Tanga berish: ID SON"), ("tanga_ol", "Tanga olish (ayirish): ID SON"), ("tanga_qoy", "Balansni aniq songa qo'yish: ID SON"), ("haftalik", "Haftalik g'oliblar"), ("sezon", "Joriy sezon reytingi"), ("sovrin", "Haftalik sovrin matni"), ("javob", "Foydalanuvchiga javob: ID matn"), ("aloqa", "Aloqa akkaunti: @username"), ("karta", "To'lov kartasi: raqam Ism"),
    ("ruxsat", "Do'st shartisiz yechish: ID"), ("ruxsat_ochir", "Ruxsatni bekor qilish: ID"), ("tozalash", "Eski xabarlarni o'chirish"),
]


def kb(*rows):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t, callback_data=d) for t, d in row] for row in rows])


def is_admin(uid) -> bool:
    return uid in S["admins"]


async def say(chat_id: int, text: str = "", *, photo=None, document=None, **kw):
    """Xabar yuboradi va uni 24 soatdan keyin o'chirish uchun eslab qoladi."""
    bot = S["bot"]
    if photo is not None:
        m = await bot.send_photo(chat_id, photo, caption=text, parse_mode="HTML", **kw)
    elif document is not None:
        m = await bot.send_document(chat_id, document, caption=text, parse_mode="HTML", **kw)
    else:
        m = await bot.send_message(chat_id, text, parse_mode="HTML", disable_web_page_preview=True, **kw)
    S["store"].remember_msg(chat_id, m.message_id)
    return m


def som(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def name_of(uid: str) -> str:
    p = S["store"].profile(uid)
    return (p.get("name") if p else None) or "?"


def wd_text(w: dict) -> str:
    q = S["store"].referral_quality(w["user_id"])
    qline = f"\nTakliflar: {len(q)} ta, ularning o'yinlari: {', '.join(str(n) for _, n in q) or '—'}" if q else ""
    st = {"pending": "⏳ kutilmoqda", "paid": "✅ to'langan", "rejected": "❌ rad etilgan"}[w["status"]]
    hh = time.gmtime(w["created_at"] + 5 * 3600)
    return (f"💸 <b>#{w['id']}</b> · {hh.tm_hour:02d}:{hh.tm_min:02d} · {st}\n{name_of(w['user_id'])} (ID <code>{w['user_id']}</code>)\n"
            f"{w['coins']:,} tanga → <b>{som(w['som'])} so'm</b>" + (f" (sotib olingan {w['paid_part']:,} komissiya bilan)" if w.get("paid_part") else "") + f"\nRekvizit: <code>{w['details']}</code>")


def wd_kb(w: dict):
    if w["status"] == "pending":
        return kb([("✅ To'landi", f"wd:ok:{w['id']}"), ("❌ Rad etish", f"wd:no:{w['id']}")])
    if w["status"] == "paid":
        return kb([("📎 Chek yuborish", f"rc:{w['id']}")])
    return None


MENU = kb([("📥 So'rovlar (soat bo'yicha)", "m:hours")], [("💰 Bugungi hisobot", "m:today"), ("📊 7 kun", "m:week")],
          [("📁 Bazani yuklab olish (CSV)", "m:csv")], [("👥 Hamma userlar", "u:new:0"), ("🔎 Foydalanuvchi", "m:user")], [("🧹 Tozalash", "m:clean")])
MENU_TEXT = ("<b>💳 To'lov boti</b>\nPul yechish so'rovlari soat oralig'i bo'yicha saqlanadi, kirim-chiqim bazada.\n\n"
             "Buyruqlar: /soat · /kunlik · /hafta · /eksport · /user ID · /chek ID · /tozalash\n/tanga_ber ID SON · /tanga_ol ID SON · /karta · /ruxsat ID · /ruxsat_ochir ID")


def report_text(r: dict) -> str:
    net = r["in"] - r["out"]
    return (f"📅 <b>{r['day']}</b>\n🟢 Kirdi (karta): <b>{som(r['in'])} so'm</b> ({r['n_in']} ta)\n"
            f"🔴 Chiqdi (yechish): <b>{som(r['out'])} so'm</b> ({r['n_out']} ta)\n"
            f"⭐ Stars: <b>{r['stars']}</b> ({r['n_stars']} ta)\n"
            f"{'📈' if net >= 0 else '📉'} Farq: <b>{som(net)} so'm</b>")


# ---------------- admin tekshiruvi ----------------
@pdp.message(~F.from_user.id.func(is_admin))
async def not_admin(msg: Message):
    await msg.answer("Bu bot faqat admin uchun.")


@pdp.callback_query(~F.from_user.id.func(is_admin))
async def not_admin_cb(cb: CallbackQuery):
    await cb.answer("Faqat admin uchun", show_alert=True)


# ---------------- menyu va hisobotlar ----------------
@pdp.message(Command("start", "menu"))
async def start(msg: Message):
    await say(msg.chat.id, MENU_TEXT, reply_markup=MENU)


async def send_hours(chat_id: int, day: str):
    store = S["store"]
    slots = store.withdrawals_by_hour(day)
    if not slots:
        await say(chat_id, f"📅 {day}: pul yechish so'rovi yo'q.", reply_markup=kb([("◀️ Kecha", f"hd:{store.day_str(store.day_bounds(day)[0] - 3600)}")]))
        return
    rows = [[(f"{s['hour']:02d}:00–{(s['hour'] + 1) % 24:02d}:00 · {s['total']} ta" + (f" · ⏳{s['pending']}" if s["pending"] else " · ✅"), f"h:{day}:{s['hour']}")] for s in slots]
    prev = store.day_str(store.day_bounds(day)[0] - 3600)
    rows.append([("◀️ Oldingi kun", f"hd:{prev}"), ("🏠 Menyu", "m:menu")])
    await say(chat_id, f"📥 <b>{day}</b>: pul yechish so'rovlari (soat oralig'i bo'yicha)", reply_markup=kb(*rows))


@pdp.message(Command("soat"))
async def hours_cmd(msg: Message, command: CommandObject):
    await send_hours(msg.chat.id, (command.args or "").strip() or S["store"].day_str())


@pdp.callback_query(F.data.startswith("hd:"))
async def hours_day(cb: CallbackQuery):
    await send_hours(cb.message.chat.id, cb.data[3:])
    await cb.answer()


@pdp.callback_query(F.data.startswith("h:"))
async def hour_requests(cb: CallbackQuery):
    _, day, hour = cb.data.split(":", 2)
    store = S["store"]
    for s in store.withdrawals_by_hour(day):
        if s["hour"] == int(hour):
            await say(cb.message.chat.id, f"🕒 <b>{day} · {s['hour']:02d}:00–{(s['hour'] + 1) % 24:02d}:00</b> ({s['total']} ta)")
            for wid in s["ids"]:
                w = store.get_withdrawal(wid)
                await say(cb.message.chat.id, wd_text(w), reply_markup=wd_kb(w))
    await cb.answer()


@pdp.message(Command("kunlik"))
async def daily(msg: Message, command: CommandObject):
    day = (command.args or "").strip() or S["store"].day_str()
    try:
        await say(msg.chat.id, report_text(S["store"].ledger_summary(day)), reply_markup=kb([("🏠 Menyu", "m:menu")]))
    except ValueError:
        await say(msg.chat.id, "Sana: <code>/kunlik 2026-12-01</code>")


@pdp.message(Command("hafta"))
async def week_cmd(msg: Message):
    await send_week(msg.chat.id)


async def send_week(chat_id: int):
    rows = S["store"].ledger_days(7)
    lines = [f"{r['day']}: 🟢 {som(r['in'])} · 🔴 {som(r['out'])} · ⭐ {r['stars']}" for r in rows]
    tin, tout = sum(r["in"] for r in rows), sum(r["out"] for r in rows)
    await say(chat_id, "📊 <b>Oxirgi 7 kun</b> (kirdi · chiqdi · Stars)\n" + "\n".join(lines) + f"\n\nJami: 🟢 {som(tin)} · 🔴 {som(tout)} · farq <b>{som(tin - tout)}</b> so'm",
              reply_markup=kb([("🏠 Menyu", "m:menu")]))


async def send_csv(chat_id: int, day_from=None, day_to=None):
    rows = S["store"].ledger_rows(day_from, day_to)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "vaqt (UTC+5)", "tur", "miqdor", "valyuta", "havola", "foydalanuvchi", "izoh"])
    for r in rows:
        w.writerow([r["id"], time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(r["ts"] + 5 * 3600)), "KIRDI" if r["kind"] == "in" else "CHIQDI",
                    r["amount"], r["currency"], r["ref"], r["user_id"], r["note"]])
    data = ("﻿" + buf.getvalue()).encode("utf-8")   # BOM: Excel o'zbekcha harflarni to'g'ri ochadi
    await say(chat_id, f"📁 Kirim-chiqim bazasi: {len(rows)} ta yozuv", document=BufferedInputFile(data, filename="kirim-chiqim.csv"))


@pdp.message(Command("eksport"))
async def export_cmd(msg: Message, command: CommandObject):
    a = (command.args or "").split()
    try:
        await send_csv(msg.chat.id, a[0] if a else None, a[1] if len(a) > 1 else (a[0] if a else None))
    except ValueError:
        await say(msg.chat.id, "Sana: <code>/eksport 2026-12-01 2026-12-31</code> (yoki bo'sh: hammasi)")


@pdp.message(Command("user"))
async def user_cmd(msg: Message, command: CommandObject):
    uid = (command.args or "").strip()
    if not uid.isdigit():
        await say(msg.chat.id, "Foydalanish: <code>/user 123456789</code>")
        return
    u = S["store"].user_summary(uid)
    if not u:
        await say(msg.chat.id, "Bunday foydalanuvchi topilmadi.")
        return
    wl = "\n".join(f"  #{w['id']} {som(w['som'])} so'm {w['status']}" for w in u["withdrawals"]) or "  —"
    tl = "\n".join(f"  #{t['id']} {som(t['som'])} so'm {t['status']}" for t in u["topups"]) or "  —"
    await say(msg.chat.id, f"👤 <b>{u['name']}</b> (ID <code>{uid}</code>)\n🪙 {u['coins']:,} (sotib olingan: {u['paid']:,}, bonus 🔒: {min(u['locked'], u['coins']):,})\n"
                           f"🏆 {u['wins']}/{u['games']} · taklif qilganlar: {u['referrals']} · daraja {u['level']}\n"
                           f"⚠️ Bugun bir xil raqib bilan eng ko'p: {S['store'].pair_max(uid)} o'yin (3 dan oshsa mukofot kamayadi)\n\n"
                           f"💸 Pul yechish:\n{wl}\n\n💳 Tanga to'lovlari:\n{tl}\n\nChek yuborish: <code>/chek {uid}</code>")


# ---------------- menyu tugmalari ----------------
@pdp.callback_query(F.data.startswith("m:"))
async def menu(cb: CallbackQuery):
    act, chat = cb.data[2:], cb.message.chat.id
    store = S["store"]
    if act == "menu":
        await say(chat, MENU_TEXT, reply_markup=MENU)
    elif act == "hours":
        await send_hours(chat, store.day_str())
    elif act == "today":
        await say(chat, report_text(store.ledger_summary(store.day_str())), reply_markup=kb([("🏠 Menyu", "m:menu")]))
    elif act == "week":
        await send_week(chat)
    elif act == "csv":
        await send_csv(chat)
    elif act == "user":
        await say(chat, "Foydalanuvchini ko'rish: <code>/user 123456789</code>")
    elif act == "clean":
        n = await cleanup(force=True)
        await say(chat, f"🧹 {n} ta eski xabar o'chirildi (baza yozuvlari saqlanadi).")
    await cb.answer()


# ---------------- to'lovlarni tasdiqlash ----------------
async def notify_user(uid: str, key: str, **kw):
    lang = S["store"].get_lang(uid) or "uz"
    with contextlib.suppress(Exception):
        await S["main"].send_message(int(uid), tr(key, lang, **kw), parse_mode="HTML")


@pdp.callback_query(F.data.startswith("wd:"))
async def wd_decide(cb: CallbackQuery):
    _, act, wid = cb.data.split(":")
    try:
        w = S["store"].decide_withdrawal(int(wid), act == "ok")
    except ValueError as e:
        await cb.answer(str(e), show_alert=True)
        return
    ok = w["status"] == "paid"
    with contextlib.suppress(Exception):
        await cb.message.edit_text(wd_text(w), parse_mode="HTML", reply_markup=wd_kb(w))
    if w["user_id"].isdigit():
        if ok:
            await notify_user(w["user_id"], "wd_paid", id=w["id"], som=f"{w['som']:,}")
        else:
            await notify_user(w["user_id"], "wd_rejected", id=w["id"], coins=f"{w['coins']:,}")
    await cb.answer("Bajarildi")
    if ok:
        await say(cb.message.chat.id, f"✅ #{w['id']} to'landi (kirim-chiqim bazasiga yozildi). Foydalanuvchiga chek yuborasizmi?",
                  reply_markup=kb([("📎 Chek yuborish", f"rc:{w['id']}"), ("Yo'q", "m:menu")]))


@pdp.callback_query(F.data.startswith("tp:"))
async def tp_decide(cb: CallbackQuery):
    _, act, tid = cb.data.split(":")
    try:
        tp = S["store"].decide_topup(int(tid), act == "ok")
    except ValueError as e:
        await cb.answer(str(e), show_alert=True)
        return
    ok = tp["status"] == "approved"
    with contextlib.suppress(Exception):
        await cb.message.edit_caption(caption=f"{cb.message.html_text}\n\n{'✅ TASDIQLANDI, tanga qo`shildi' if ok else '❌ RAD ETILDI'}", parse_mode="HTML")
    if tp["user_id"].isdigit():
        await notify_user(tp["user_id"], "tp_ok" if ok else "tp_no", id=tp["id"], coins=f"{tp['coins']:,}")
    await cb.answer("Bajarildi")


# ---------------- foydalanuvchiga chek yuborish ----------------
@pdp.callback_query(F.data.startswith("rc:"))
async def ask_receipt(cb: CallbackQuery):
    w = S["store"].get_withdrawal(int(cb.data[3:]))
    if not w:
        await cb.answer("Topilmadi", show_alert=True)
        return
    S["awaiting"][cb.from_user.id] = {"uid": w["user_id"], "wid": w["id"]}
    await say(cb.message.chat.id, f"📎 Endi chek rasmini (yoki faylni) shu yerga yuboring: u {name_of(w['user_id'])} (ID {w['user_id']}) ga boradi. Bekor qilish: /bekor")
    await cb.answer()


@pdp.message(Command("chek"))
async def receipt_cmd(msg: Message, command: CommandObject):
    uid = (command.args or "").strip()
    if not uid.isdigit():
        await say(msg.chat.id, "Foydalanish: <code>/chek 123456789</code>, so'ng chek rasmini yuboring.")
        return
    S["awaiting"][msg.from_user.id] = {"uid": uid, "wid": 0}
    await say(msg.chat.id, f"📎 Chek rasmini shu yerga yuboring: u ID {uid} ga boradi. Bekor qilish: /bekor")


@pdp.message(Command("bekor"))
async def cancel(msg: Message):
    S["awaiting"].pop(msg.from_user.id, None)
    await say(msg.chat.id, "Bekor qilindi.")


@pdp.message(F.photo | F.document)
async def got_file(msg: Message):
    target = S["awaiting"].get(msg.from_user.id)
    if not target:
        await say(msg.chat.id, "Chek yuborish uchun avval so'rov yonidagi «📎 Chek yuborish» tugmasini yoki <code>/chek ID</code> ni bosing.")
        return
    fid = msg.photo[-1].file_id if msg.photo else msg.document.file_id
    buf = io.BytesIO()
    await S["bot"].download(fid, destination=buf)
    data = BufferedInputFile(buf.getvalue(), filename="chek.jpg" if msg.photo else (msg.document.file_name or "chek"))
    lang = S["store"].get_lang(target["uid"]) or "uz"
    caption = tr("wd_receipt", lang, id=target["wid"]) if target["wid"] else "🧾"
    try:
        if msg.photo:
            await S["main"].send_photo(int(target["uid"]), data, caption=caption)
        else:
            await S["main"].send_document(int(target["uid"]), data, caption=caption)
    except Exception as e:
        await say(msg.chat.id, f"❌ Yuborib bo'lmadi: {e}\n(Foydalanuvchi asosiy botni to'xtatgan bo'lishi mumkin.)")
        return
    S["awaiting"].pop(msg.from_user.id, None)
    await say(msg.chat.id, f"✅ Chek ID {target['uid']} ga yuborildi.")


# ---------------- admin buyruqlari (asosiy botdan shu yerga ko'chirilgan) ----------------
@pdp.message(Command("karta"))
async def set_card(msg: Message, command: CommandObject):
    """To'lov kartasi: /karta 8600 1234 5678 9012 Ism Familiya"""
    store = S["store"]
    arg = (command.args or "").strip()
    if not arg:
        await say(msg.chat.id, f"Hozirgi karta: <code>{store.get_setting('pay_card') or '—'}</code> {store.get_setting('pay_owner') or ''}\n"
                               "O'zgartirish: <code>/karta 8600123456789012 Ism Familiya</code>")
        return
    tokens = arg.split()
    digits = []
    while tokens and tokens[0].isdigit():
        digits.append(tokens.pop(0))
    num, owner = "".join(digits), " ".join(tokens)
    if not 12 <= len(num) <= 19:
        await say(msg.chat.id, "Karta raqamini to'g'ri yozing: <code>/karta 8600 1234 5678 9012 Ism Familiya</code>")
        return
    store.set_setting("pay_card", num)
    store.set_setting("pay_owner", owner)
    await say(msg.chat.id, f"✅ Karta saqlandi: <code>{num}</code> {owner}")


@pdp.message(Command("tanga_ber"))
async def grant(msg: Message, command: CommandObject):
    """Qo'lda tanga berish yoki ayirish: /tanga_ber ID SON"""
    parts = (command.args or "").split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].lstrip("-").isdigit() or len(parts[1].lstrip("-")) > 9:
        await say(msg.chat.id, "Foydalanish: <code>/tanga_ber 123456789 500</code> (ayirish: <code>-500</code>)")
        return
    try:
        S["store"].grant_coins(parts[0], int(parts[1]))
    except ValueError as e:
        await say(msg.chat.id, f"Xato: {e}")
        return
    await say(msg.chat.id, f"✅ {parts[0]} ga {int(parts[1]):+,} 🪙 (balans: {S['store'].balance(parts[0]):,})")


@pdp.message(Command("aloqa"))
async def set_support(msg: Message, command: CommandObject):
    """Foydalanuvchilar sizga yoza oladigan akkaunt: /aloqa @username"""
    store = S["store"]
    arg = (command.args or "").strip().lstrip("@").replace("https://t.me/", "")
    if not arg:
        await say(msg.chat.id, f"Hozirgi aloqa: {('@' + store.get_setting('support')) if store.get_setting('support') else '—'}\nO'zgartirish: <code>/aloqa @username</code> (o'chirish: <code>/aloqa yoq</code>)")
        return
    if arg.lower() == "yoq":
        store.set_setting("support", "")
        await say(msg.chat.id, "Aloqa tugmasi o'chirildi.")
        return
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", arg):
        await say(msg.chat.id, "Username noto'g'ri. Misol: <code>/aloqa @mening_akkauntim</code>")
        return
    store.set_setting("support", arg)
    await say(msg.chat.id, f"✅ Aloqa saqlandi: @{arg}. Ilovada to'lov va pul yechish oynalarida «💬 Adminga yozish» tugmasi chiqadi.")


@pdp.message(Command("javob"))
async def reply_user(msg: Message, command: CommandObject):
    """Foydalanuvchi murojaatiga javob: /javob ID matn"""
    parts = (command.args or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[0].isdigit():
        await say(msg.chat.id, "Foydalanish: <code>/javob 123456789 Javob matni</code>")
        return
    lang = S["store"].get_lang(parts[0]) or "uz"
    try:
        await S["main"].send_message(int(parts[0]), tr("support_reply", lang, text=parts[1].replace("<", "&lt;")), parse_mode="HTML")
    except Exception as e:
        await say(msg.chat.id, f"❌ Yuborib bo'lmadi: {e}")
        return
    await say(msg.chat.id, f"✅ Javob {parts[0]} ga yuborildi.")


@pdp.callback_query(F.data.startswith("sz:"))
async def season_decide(cb: CallbackQuery):
    _, act, sid = cb.data.split(":")
    store = S["store"]
    paid = store.pay_season(int(sid), act == "ok")
    if act != "ok":
        await cb.answer("Bekor qilindi")
        return
    for pz in paid:
        if pz["user_id"].isdigit():
            await notify_user(pz["user_id"], "season_prize", place=pz["place"], coins=f"{pz['coins']:,}")
    await cb.answer("Sovrinlar berildi" if paid else "Allaqachon ko'rib chiqilgan", show_alert=not paid)
    with contextlib.suppress(Exception):
        await cb.message.edit_text(f"{cb.message.html_text}\n\n{'✅ SOVRINLAR BERILDI' if paid else 'ℹ️ allaqachon ko`rib chiqilgan'}", parse_mode="HTML")


@pdp.message(Command("sezon"))
async def season_cmd(msg: Message):
    """Joriy sezon reytingi: /sezon"""
    store = S["store"]
    rows = store.season_top(None, 10)
    lines = "\n".join(f"{i + 1}. {r['name']} (ID <code>{r['id']}</code>): {r['score']} ball ({r['wins']} g'alaba)" for i, r in enumerate(rows)) or "Hali ball yo'q."
    await say(msg.chat.id, f"🏆 <b>{store.season_id() + 1}-sezon</b> (tugashiga {store.season_left() // 86400} kun)\nSovrinlar: {', '.join(f'{c:,}' for c in __import__('uno.store', fromlist=['x']).SEASON_PRIZES)} 🪙\n\n{lines}")


SORTS = [("new", "🆕 Yangi"), ("coins", "🪙 Tanga"), ("wins", "🏆 G'alaba"), ("games", "🎮 O'yin")]


def user_line(u: dict) -> str:
    flags = ("👑" if u["vip_until"] > time.time() else "") + ("✅" if u["wd_free"] else "")
    return (f"<code>{u['id']}</code> · {u['name'][:18]} {flags}\n   🪙 {u['coins']:,} · 🏆 {u['wins']}/{u['games']} · 🤖 {u['bot_games']} · 👥 {u['refs']}")


async def send_users(chat_id: int, sort: str = "new", page: int = 0):
    store = S["store"]
    total = store.count_players()
    pages = max(1, -(-total // 15))
    page = max(0, min(page, pages - 1))
    rows = store.players_page(sort, page)
    text = (f"👥 <b>Foydalanuvchilar: {total}</b> · {page + 1}/{pages}-sahifa\n(ID ustiga bossangiz nusxalanadi. 👑 VIP, ✅ do'stsiz yechish ruxsati)\n\n"
            + ("\n".join(user_line(u) for u in rows) or "Hali hech kim yo'q.")
            + "\n\n<code>/user ID</code> batafsil · <code>/ruxsat ID</code> do'stsiz yechish")
    nav = []
    if page > 0:
        nav.append(("◀️", f"u:{sort}:{page - 1}"))
    if page < pages - 1:
        nav.append(("▶️", f"u:{sort}:{page + 1}"))
    await say(chat_id, text, reply_markup=kb([(("• " if k == sort else "") + name, f"u:{k}:0") for k, name in SORTS], nav or [("🏠 Menyu", "m:menu")]))


@pdp.message(Command("userlar"))
async def users_cmd(msg: Message, command: CommandObject):
    """Hamma foydalanuvchilar ro'yxati (ID bilan): /userlar"""
    await send_users(msg.chat.id)


@pdp.callback_query(F.data.startswith("u:"))
async def users_page(cb: CallbackQuery):
    _, sort, page = cb.data.split(":")
    await send_users(cb.message.chat.id, sort, int(page))
    await cb.answer()


@pdp.message(Command("qidir"))
async def search_cmd(msg: Message, command: CommandObject):
    """Ism yoki ID bo'yicha qidirish: /qidir Ali"""
    q = (command.args or "").strip()
    if len(q) < 2:
        await say(msg.chat.id, "Foydalanish: <code>/qidir Ali</code> (ism yoki ID)")
        return
    rows = S["store"].search_players(q)
    await say(msg.chat.id, ("🔎 " + f"<b>{q}</b>: {len(rows)} ta\n\n" + "\n".join(user_line(u) for u in rows)) if rows else "Hech narsa topilmadi.")


@pdp.message(Command("sovrin"))
async def set_prize(msg: Message, command: CommandObject):
    """Haftalik reyting sovrini (ilovada ko'rinadi): /sovrin Telegram Premium 1 oy. O'chirish: /sovrin yoq"""
    store = S["store"]
    arg = (command.args or "").strip()
    if not arg:
        await say(msg.chat.id, f"Hozirgi sovrin: {store.get_setting('prize') or '—'}\nO'zgartirish: <code>/sovrin Telegram Premium 1 oy</code>")
        return
    store.set_setting("prize", "" if arg.lower() == "yoq" else arg[:120])
    await say(msg.chat.id, "✅ Sovrin saqlandi." if arg.lower() != "yoq" else "Sovrin o'chirildi.")


async def weekly_text(week: int) -> str:
    store = S["store"]
    rows = store.weekly_top(week, 3)
    if not rows:
        return "Bu haftada g'oliblar yo'q."
    medals = ["🥇", "🥈", "🥉"]
    return "\n".join(f"{medals[i]} {r['name']} (ID <code>{r['id']}</code>): {r['wins']} g'alaba" for i, r in enumerate(rows))


@pdp.message(Command("haftalik"))
async def weekly_cmd(msg: Message, command: CommandObject):
    """Haftalik g'oliblar: /haftalik (o'tgan hafta), /haftalik hozir (joriy hafta)"""
    store = S["store"]
    cur = (command.args or "").strip().lower() == "hozir"
    week = store.week_id() - (0 if cur else 1)
    await say(msg.chat.id, f"🏆 <b>{'Joriy' if cur else 'O`tgan'} hafta g'oliblari</b>\n{await weekly_text(week)}\nSovrin: {store.get_setting('prize') or '—'}")


@pdp.message(Command("tanga_qoy"))
async def set_balance(msg: Message, command: CommandObject):
    """Balansni aniq songa qo'yish: /tanga_qoy ID SON (masalan sinov tangalarini tozalash: /tanga_qoy 123456789 0)"""
    parts = (command.args or "").split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit() or len(parts[1]) > 12:
        await say(msg.chat.id, "Foydalanish: <code>/tanga_qoy 123456789 0</code> (balans aniq shu songa tushadi)")
        return
    store = S["store"]
    before = store.balance(parts[0])
    try:
        store.set_coins(parts[0], int(parts[1]))
    except ValueError as e:
        await say(msg.chat.id, f"Xato: {e}")
        return
    await say(msg.chat.id, f"✅ {parts[0]}: {before:,} → {int(parts[1]):,} 🪙")


@pdp.message(Command("tanga_ol"))
async def take(msg: Message, command: CommandObject):
    """Qo'lda tanga olib qo'yish (ayirish): /tanga_ol ID SON"""
    parts = (command.args or "").split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit() or len(parts[1]) > 9:
        await say(msg.chat.id, "Foydalanish: <code>/tanga_ol 123456789 500</code> (500 tanga ayiriladi)")
        return
    store = S["store"]
    before = store.balance(parts[0])
    try:
        store.grant_coins(parts[0], -int(parts[1]))
    except ValueError as e:
        await say(msg.chat.id, f"Xato: {e}")
        return
    now = store.balance(parts[0])
    await say(msg.chat.id, f"✅ {parts[0]} dan {before - now:,} 🪙 ayirildi (balans: {now:,})")


@pdp.message(Command("ruxsat", "ruxsat_ochir"))
async def wd_allow(msg: Message, command: CommandObject):
    """Odamga do'st taklif qilmasdan pul yechishga ruxsat: /ruxsat ID (bekor: /ruxsat_ochir ID)"""
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await say(msg.chat.id, "Foydalanish: <code>/ruxsat 123456789</code> (bekor: <code>/ruxsat_ochir 123456789</code>)")
        return
    on = command.command == "ruxsat"
    try:
        S["store"].set_wd_free(arg, on)
    except ValueError as e:
        await say(msg.chat.id, f"Xato: {e} (odam ilovani kamida bir marta ochgan bo'lishi kerak)")
        return
    await say(msg.chat.id, f"✅ {arg}: do'st taklif qilmasdan pul yechish {'ruxsat etildi' if on else 'bekor qilindi'}.")


@pdp.message(Command("tozalash"))
async def clean_cmd(msg: Message):
    n = await cleanup(force=True)
    await say(msg.chat.id, f"🧹 {n} ta eski xabar o'chirildi (baza yozuvlari saqlanadi).")


# ---------------- asosiy bot bilan aloqa ----------------
async def notify_withdrawal(w: dict, name: str):
    for admin in S["admins"]:
        with contextlib.suppress(Exception):
            await say(admin, "🔔 <b>Yangi pul yechish so'rovi</b>\n" + wd_text(w), reply_markup=wd_kb(w))


async def notify_support(uid: str, name: str, text: str):
    store = S["store"]
    pend = [f"💳 to'lov #{t['id']} ({som(t['som'])} so'm, {t['status']})" for t in store.topups(uid, limit=2)] + \
           [f"💸 yechish #{w['id']} ({som(w['som'])} so'm, {w['status']})" for w in store.withdrawals(uid, limit=2)]
    body = (f"🆘 <b>Murojaat</b>: {name} (ID <code>{uid}</code>)\n\n{text.replace('<', '&lt;')}\n\n" + ("\n".join(pend) or "—") +
            f"\n\nJavob: <code>/javob {uid} matn</code> · ma'lumot: <code>/user {uid}</code>")
    for admin in S["admins"]:
        with contextlib.suppress(Exception):
            await say(admin, body)


async def notify_topup(tp: dict, name: str, data: bytes, filename: str, as_photo: bool):
    caption = (f"💳 <b>Tanga to'lovi #{tp['id']}</b>\nFoydalanuvchi: {name} (ID <code>{tp['user_id']}</code>)\n"
               f"Paket: {tp['coins']:,} tanga → <b>{som(tp['som'])} so'm</b>\n\nKartangizga pul tushganini tekshirib, tasdiqlang.")
    markup = kb([("✅ Tasdiqlash", f"tp:ok:{tp['id']}"), ("❌ Rad etish", f"tp:no:{tp['id']}")])
    f = BufferedInputFile(data, filename=filename)
    for admin in S["admins"]:
        with contextlib.suppress(Exception):
            await say(admin, caption, photo=f if as_photo else None, document=None if as_photo else f, reply_markup=markup)


class Api:   # asosiy bot shu obyekt orqali ishlaydi
    notify_withdrawal = staticmethod(notify_withdrawal)
    notify_topup = staticmethod(notify_topup)
    notify_support = staticmethod(notify_support)


# ---------------- 24 soatlik tozalash va kunlik hisobot ----------------
async def cleanup(force: bool = False) -> int:
    store = S["store"]
    cutoff = int(time.time()) - (0 if force else CLEAN_AFTER)
    n = 0
    for chat_id, mid in store.old_msgs(cutoff):
        with contextlib.suppress(Exception):
            await S["bot"].delete_message(chat_id, mid)
            n += 1
    store.forget_msgs(cutoff)
    return n


async def maintenance_loop():
    """Har 10 daqiqada: yangi kun boshlansa, kechagi hisobotni adminlarga yuboradi; 24 soatdan eski xabarlarni o'chiradi."""
    store = S["store"]
    while True:
        try:
            today = store.day_str()
            if store.get_setting("paybot_day") not in (None, today):
                y = store.day_str(time.time() - 86400)
                for admin in S["admins"]:
                    with contextlib.suppress(Exception):
                        await say(admin, "🗓 <b>Kunlik hisobot</b>\n" + report_text(store.ledger_summary(y)))
            store.set_setting("paybot_day", today)
            for sid in store.finalize_due_seasons():       # sezon tugadi: g'oliblar adminlarga, tasdiqlansa sovrin beriladi
                prizes = store.season_prizes(sid, pending_only=True)
                if prizes:
                    lines = "\n".join(f"{['🥇','🥈','🥉'][p['place'] - 1]} {name_of(p['user_id'])} (ID <code>{p['user_id']}</code>): {p['coins']:,} 🪙" for p in prizes)
                    for admin in S["admins"]:
                        with contextlib.suppress(Exception):
                            await say(admin, f"🏆 <b>{sid + 1}-sezon tugadi!</b> G'oliblar:\n{lines}\n\nShubhali (soxta) o'yinlarni tekshirib, sovrinni bering.",
                                      reply_markup=kb([("✅ Sovrinlarni berish", f"sz:ok:{sid}"), ("❌ Bekor qilish", f"sz:no:{sid}")]))
            wk = str(store.week_id())
            if store.get_setting("paybot_week") not in (None, wk):   # yangi hafta: o'tgan hafta g'oliblari adminlarga
                text = f"🏆 <b>O'tgan hafta g'oliblari</b>\n{await weekly_text(store.week_id() - 1)}\nSovrin: {store.get_setting('prize') or '—'}\n\nSovrinni o'zingiz yuborasiz."
                for admin in S["admins"]:
                    with contextlib.suppress(Exception):
                        await say(admin, text)
            store.set_setting("paybot_week", wk)
            await cleanup()
        except Exception:
            log.exception("to'lov botining tozalash sikli")
        await asyncio.sleep(600)


async def run_paybot(pay_bot: Bot, main_bot: Bot, store, admins):
    S.update(bot=pay_bot, main=main_bot, store=store, admins=frozenset(admins))
    with contextlib.suppress(Exception):
        await pay_bot.set_my_commands([BotCommand(command=c, description=d) for c, d in COMMANDS])
    task = asyncio.create_task(maintenance_loop())
    try:
        await pdp.start_polling(pay_bot, handle_signals=False)
    finally:
        task.cancel()
