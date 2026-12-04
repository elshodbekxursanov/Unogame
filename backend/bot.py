import logging
import os
import re
import time

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (BotCommand, CallbackQuery, PreCheckoutQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           MenuButtonWebApp, Message, WebAppInfo)

from uno.store import WELCOME_COINS
from uno.botlang import tr, lang_of
from uno.subs import MEMBER_STATUSES, Channel, parse_channels

log = logging.getLogger("uno.bot")
BRAND = os.getenv("BRAND_NAME", "Karta Jangi")   # ilova nomi (matnlarda)
CALL = os.getenv("BRAND_CALL", "OXIRGI!")        # bitta karta qolganda aytiladigan so'z
MAX_CHANNELS = 5
# t.me/kanal_nomi havolasi (ochiq kanal); t.me/+xxx va joinchat yopiq kanal havolasi
TME_PUBLIC = re.compile(r"^(?:https?://)?(?:t\.me|telegram\.me)/([A-Za-z][A-Za-z0-9_]{4,31})/?(?:\?.*)?$")
TME_ANY = re.compile(r"(?:t\.me|telegram\.me)/")
PRIVATE_LINK = re.compile(r"(?:t\.me|telegram\.me)/(?:\+|joinchat/)")


def normalize_chat(arg: str) -> str:
    """https://t.me/kanal_nomi -> @kanal_nomi (boshqa qiymatlar o'zgarmaydi)."""
    m = TME_PUBLIC.match(arg.strip())
    return "@" + m.group(1) if m else arg

dp = Dispatcher()
PAYBOT = None   # to'lov boti ulangan bo'lsa (paybot.Api), cheklar va so'rovlar o'sha yerga boradi

RULES = (
    f"<b>{BRAND} qoidalari</b>\n"
    "• Maqsad: qo'lingizdagi barcha kartalardan birinchi bo'lib qutulish.\n"
    "• Karta rangi, raqami yoki belgisi ochiq karta bilan mos kelishi kerak. Mos karta bo'lmasa, to'plamdan bittasini olasiz.\n"
    "• <b>Skip</b> keyingi o'yinchini o'tkazadi, <b>Reverse</b> yo'nalishni almashtiradi, <b>+2</b> keyingisiga 2 karta beradi.\n"
    "• <b>Wild</b> rangni o'zgartiradi. <b>+4</b> keyingisiga 4 karta beradi, uni faqat qo'lingizda hozirgi rangdagi karta bo'lmaganda tashlash mumkin.\n"
    f"• Bitta karta qolganda <b>{CALL}</b> tugmasini bosing. Aytmasangiz, raqib sizni ushlab olsa, 2 karta olasiz.\n"
    "• Qo'lingizda bir xil qiymatdagi (masalan, 3 ta «7», 2 ta «+2» yoki «+4») kartalar bo'lsa, hammasini bir yurishda tashlashingiz mumkin: 2 ta Skip ikki o'yinchini o'tkazadi, 3 ta +2 keyingisiga 6 karta beradi.\n"
    "• Har yurishga 40 soniya. Kechiksangiz, sizning o'rningizga avtomatik yuriladi."
)
HELP = (
    f"Men <b>{BRAND}</b> botman 🎴\n\n"
    "/start: o'yinni boshlash\n"
    "/play: boshqa odamlar bilan tez o'yin (5 kishi yig'ilganda boshlanadi)\n"
    "/bots: kompyuter raqiblar bilan o'ynash\n"
    "/pushup: surilish dueli, Boss yoki 1vs1 (kamera sanaydi)\n"
    "/rules: o'yin qoidalari\n"
    "/maxfiylik: ma'lumotlaringiz haqida\n\n"
    "Do'stlar bilan o'ynash uchun: «O'ynash» → «Xona yaratish» → kodni yoki havolani yuboring."
)


PRIVACY = (
    f"<b>{BRAND}: maxfiylik</b>\n"
    "• Biz saqlaymiz: Telegram ID, ismingiz, profil rasmingiz havolasi, o'yin statistikasi (g'alabalar, tanga, daraja) "
    "va qaysi havola orqali kelganingiz.\n"
    "• Maqsad: o'yinni ishlatish, reyting va mukofotlar, botni yaxshilash. Ma'lumotlar sotilmaydi va reklama uchun uchinchi tomonga berilmaydi.\n"
    "• Ma'lumotlar bizning serverda saqlanadi (Telegram va hosting provayderi orqali o'tadi).\n"
    "• O'chirish: ma'lumotlaringizni o'chirishni so'rang, admin 7 kun ichida o'chiradi (ID'ingiz: /id).\n"
    "• O'yin xonalarida ismingiz va rasmingiz o'sha xonadagi boshqa o'yinchilarga ko'rinadi."
)


def base_url() -> str:
    return os.environ["WEBAPP_URL"].rstrip("/")


def _btn(text: str, path: str = "") -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=f"{base_url()}{path}"))


def webapp_kb(room: str | None = None, lang: str = "uz") -> InlineKeyboardMarkup:
    if room:
        return InlineKeyboardMarkup(inline_keyboard=[[_btn(tr("btn_play", lang), f"/?room={room}")]])
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn(tr("btn_play", lang))],
        [_btn(tr("btn_quick", lang), "/?quick=1"), _btn(tr("btn_classic", lang), "/?solo=1")],
        [_btn(tr("btn_pushup", lang), "/?pushup=1")],
    ])


SUB_TEXT = "O'ynash uchun avval quyidagi kanallarga obuna bo'ling, so'ng «✅ Tekshirish» tugmasini bosing 👇"


def sub_kb(missing: list[dict], payload: str = "", lang: str = "uz") -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"📢 {c['name']}", url=c["url"])] for c in missing]
    rows.append([InlineKeyboardButton(text=tr("btn_check", lang), callback_data=f"chk:{payload}"[:64])])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def blocked(msg: Message, subs, payload: str = "", lang: str = "uz") -> bool:
    """Obuna bo'lmagan bo'lsa, so'rovni to'xtatib, obuna tugmalarini ko'rsatadi."""
    missing = await subs.missing(msg.from_user.id) if subs and msg.from_user else []
    if missing:
        await msg.answer(tr("sub_text", lang), reply_markup=sub_kb(missing, payload, lang))
        return True
    return False


@dp.pre_checkout_query()
async def pre_checkout(q: PreCheckoutQuery):
    await q.answer(ok=True)


@dp.message(F.successful_payment)
async def paid(msg: Message, store=None):
    """Telegram Stars to'lovi o'tdi: tanga beramiz (bir xil to'lov ikki marta hisoblanmaydi)."""
    sp = msg.successful_payment
    try:
        kind, pack_id, uid = sp.invoice_payload.split(":")
        if kind == "vip":
            until = store.grant_vip(uid, sp.total_amount, sp.telegram_payment_charge_id)
            if until:
                await msg.answer(tr("vip_ok", lang_of(msg.from_user, store)), parse_mode="HTML")
            return
        got = store.add_purchase(uid, pack_id, sp.total_amount, sp.telegram_payment_charge_id)
    except Exception:
        logging.exception("to'lovni qayta ishlashda xato")
        await msg.answer(tr("paid_err", lang_of(msg.from_user, store)))
        return
    if got:
        await msg.answer(tr("paid_ok", lang_of(msg.from_user, store), coins=f"{got:,}"), parse_mode="HTML")


@dp.message(F.photo | F.document)
async def receipt(msg: Message, bot: Bot, subs=None, store=None, admins=None):
    """Foydalanuvchi to'lov chekini yubordi: adminlarga tugmalar bilan uzatamiz."""
    if not store or not msg.from_user:
        return
    lang = lang_of(msg.from_user, store)
    fid = msg.photo[-1].file_id if msg.photo else (msg.document.file_id if msg.document else None)
    tp = store.attach_receipt(str(msg.from_user.id), fid) if fid else None
    if not tp:
        await msg.answer(tr("tp_none", lang))
        return
    if PAYBOT:   # to'lov boti ulangan: chek o'sha botga uzatiladi
        import io
        buf = io.BytesIO()
        await bot.download(fid, destination=buf)
        await PAYBOT.notify_topup(tp, msg.from_user.full_name, buf.getvalue(), "chek.jpg" if msg.photo else (msg.document.file_name or "chek"), bool(msg.photo))
        await msg.answer(tr("tp_got", lang, id=tp["id"]))
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"tp:ok:{tp['id']}"),
                                                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"tp:no:{tp['id']}")]])
    caption = (f"💳 <b>Tanga to'lovi #{tp['id']}</b>\nFoydalanuvchi: {msg.from_user.full_name} (ID {tp['user_id']})\n"
               f"Paket: {tp['coins']:,} tanga → <b>{tp['som']:,} so'm</b>\n\nKartangizga pul tushganini tekshirib, tasdiqlang.")
    for admin in admins or ():
        try:
            if msg.photo:
                await bot.send_photo(admin, fid, caption=caption, reply_markup=kb, parse_mode="HTML")
            else:
                await bot.send_document(admin, fid, caption=caption, reply_markup=kb, parse_mode="HTML")
        except Exception:
            log.exception("adminga chek yuborib bo'lmadi")
    await msg.answer(tr("tp_got", lang, id=tp["id"]))


@dp.callback_query(F.data.startswith("tp:"))
async def topup_decision(cb: CallbackQuery, bot: Bot, store=None, admins=None):
    if not is_admin(cb.from_user.id, admins) or not store:
        await cb.answer("Faqat admin uchun", show_alert=True)
        return
    _, act, tid = cb.data.split(":")
    try:
        tp = store.decide_topup(int(tid), act == "ok")
    except ValueError as e:
        await cb.answer(str(e), show_alert=True)
        return
    ok = tp["status"] == "approved"
    if cb.message:
        mark = "✅ TASDIQLANDI, tanga qo'shildi" if ok else "❌ RAD ETILDI"
        try:
            await cb.message.edit_caption(caption=f"{cb.message.html_text}\n\n{mark}", parse_mode="HTML")
        except Exception:
            pass
    if tp["user_id"].isdigit():
        try:
            ulang = store.get_lang(tp["user_id"]) or "uz"
            await bot.send_message(int(tp["user_id"]), tr("tp_ok", ulang, id=tp["id"], coins=f"{tp['coins']:,}") if ok else tr("tp_no", ulang, id=tp["id"]), parse_mode="HTML")
        except Exception:
            pass
    await cb.answer("Bajarildi")


@dp.message(Command("karta"))
async def set_card(msg: Message, command: CommandObject, store=None, admins=None):
    """Admin: to'lov kartasi. /karta 8600123456789012 Ism Familiya"""
    if not await admin_only(msg, admins):
        return
    if PAYBOT:
        await msg.answer("Bu buyruq to'lov botiga ko'chirilgan: o'sha botda yozing.")
        return
    arg = (command.args or "").strip()
    if not arg:
        await msg.answer(f"Hozirgi karta: <code>{store.get_setting('pay_card') or '—'}</code> {store.get_setting('pay_owner') or ''}\n"
                         "O'zgartirish: <code>/karta 8600123456789012 Ism Familiya</code>", parse_mode="HTML")
        return
    tokens = arg.split()
    digits = []
    while tokens and tokens[0].isdigit():
        digits.append(tokens.pop(0))
    num, owner = "".join(digits), " ".join(tokens)
    if not 12 <= len(num) <= 19:
        await msg.answer("Karta raqamini to'g'ri yozing: <code>/karta 8600 1234 5678 9012 Ism Familiya</code>", parse_mode="HTML")
        return
    store.set_setting("pay_card", num)
    store.set_setting("pay_owner", owner.strip())
    await msg.answer(f"✅ Karta saqlandi: <code>{num}</code> {owner.strip()}\nEndi ilovada «Tanga olish» da «Kartaga o'tkazish» tugmasi chiqadi.", parse_mode="HTML")


@dp.message(Command("ruxsat", "ruxsat_ochir"))
async def wd_allow(msg: Message, command: CommandObject, store=None, admins=None):
    """Admin: odamga do'st taklif qilmasdan pul yechishga ruxsat. /ruxsat ID, bekor qilish: /ruxsat_ochir ID"""
    if not await admin_only(msg, admins):
        return
    if PAYBOT:
        await msg.answer("Bu buyruq to'lov botiga ko'chirilgan: o'sha botda yozing.")
        return
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await msg.answer("Foydalanish: <code>/ruxsat ID</code> (bekor qilish: <code>/ruxsat_ochir ID</code>). Adminlar uchun shart avtomatik olib tashlangan.", parse_mode="HTML")
        return
    on = command.command == "ruxsat"
    try:
        store.set_wd_free(arg, on)
    except ValueError as e:
        await msg.answer(f"Xato: {e} (odam ilovani kamida bir marta ochgan bo'lishi kerak)")
        return
    await msg.answer(f"✅ {arg}: do'st taklif qilmasdan pul yechish {'ruxsat etildi' if on else 'bekor qilindi'}.")


@dp.message(Command("tanga_ol"))
async def take(msg: Message, command: CommandObject, store=None, admins=None):
    """Admin: qo'lda tanga ayirish. /tanga_ol ID SON"""
    if not await admin_only(msg, admins):
        return
    if PAYBOT:
        await msg.answer("Bu buyruq to'lov botiga ko'chirilgan: o'sha botda yozing.")
        return
    parts = (command.args or "").split()
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit() or len(parts[1]) > 9:
        await msg.answer("Foydalanish: <code>/tanga_ol ID SON</code> (masalan <code>/tanga_ol 123456789 500</code>)", parse_mode="HTML")
        return
    before = store.balance(parts[0])
    try:
        store.grant_coins(parts[0], -int(parts[1]))
    except ValueError as e:
        await msg.answer(f"Xato: {e}")
        return
    await msg.answer(f"✅ {parts[0]} dan {before - store.balance(parts[0]):,} 🪙 ayirildi (balans: {store.balance(parts[0]):,})")


@dp.message(Command("tanga_ber"))
async def grant(msg: Message, command: CommandObject, store=None, admins=None):
    """Admin: qo'lda tanga berish. /tanga_ber ID SON"""
    if not await admin_only(msg, admins):
        return
    if PAYBOT:
        await msg.answer("Bu buyruq to'lov botiga ko'chirilgan: o'sha botda yozing.")
        return
    parts = (command.args or "").split()
    if len(parts) != 2 or not parts[0].isdigit() or not re.fullmatch(r"-?\d{1,9}", parts[1]):
        await msg.answer("Foydalanish: <code>/tanga_ber ID SON</code> (masalan <code>/tanga_ber 123456789 500</code>)", parse_mode="HTML")
        return
    try:
        store.grant_coins(parts[0], int(parts[1]))
    except ValueError as e:
        await msg.answer(f"Xato: {e}")
        return
    await msg.answer(f"✅ {parts[0]} ga {int(parts[1]):+,} 🪙")


@dp.callback_query(F.data.startswith("wd:"))
async def withdraw_decision(cb: CallbackQuery, bot: Bot, store=None, admins=None):
    if not is_admin(cb.from_user.id, admins) or not store:
        await cb.answer("Faqat admin uchun", show_alert=True)
        return
    _, act, wid = cb.data.split(":")
    try:
        w = store.decide_withdrawal(int(wid), act == "ok")
    except ValueError as e:
        await cb.answer(str(e), show_alert=True)
        return
    ok = w["status"] == "paid"
    if cb.message:
        await cb.message.edit_text(f"{cb.message.html_text}\n\n{'✅ TO\'LANDI' if ok else '❌ RAD ETILDI (tanga qaytarildi)'}", parse_mode="HTML")
    if w["user_id"].isdigit():
        try:
            ulang = store.get_lang(w["user_id"]) or "uz"
            await bot.send_message(int(w["user_id"]), tr("wd_paid", ulang, id=w["id"], som=f"{w['som']:,}") if ok
                                   else tr("wd_rejected", ulang, id=w["id"], coins=f"{w['coins']:,}"), parse_mode="HTML")
        except Exception:
            pass
    await cb.answer("Bajarildi")


@dp.message(Command("yechish"))
async def withdraw_list(msg: Message, store=None, admins=None):
    if not await admin_only(msg, admins):
        return
    rows = store.withdrawals(pending_only=True, limit=20) if store else []
    if not rows:
        await msg.answer("Kutilayotgan so'rov yo'q.")
        return
    for w in rows:
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ To'landi", callback_data=f"wd:ok:{w['id']}"),
                                                    InlineKeyboardButton(text="❌ Rad etish", callback_data=f"wd:no:{w['id']}")]])
        await msg.answer(f"💸 #{w['id']} · ID {w['user_id']}\n{w['coins']:,} tanga → <b>{w['som']:,} so'm</b>\n<code>{w['details']}</code>",
                         reply_markup=kb, parse_mode="HTML")


@dp.callback_query(F.data.startswith("chk:"))
async def check_sub(cb: CallbackQuery, subs=None, store=None):
    lang = lang_of(cb.from_user, store)
    missing = await subs.missing(cb.from_user.id, fresh=True) if subs else []
    if missing:
        await cb.answer(tr("sub_missing", lang), show_alert=True)
        return
    room = cb.data[4:] or None
    if cb.message:
        await cb.message.edit_text(tr("sub_ok", lang), reply_markup=webapp_kb(room, lang))
    await cb.answer()


def parse_start(args: str | None):
    """/start parametri: xona kodi (5 harf), reklama manbasi (src_nom) yoki do'st taklifi (ref_ID). -> (room, source, referrer)"""
    a = (args or "").strip()
    if re.fullmatch(r"src_[A-Za-z0-9_-]{1,40}", a):
        return None, a[4:], None
    if re.fullmatch(r"ref_\d{1,15}", a):
        return None, None, a[4:]
    if re.fullmatch(r"[A-Za-z]{5}", a):
        return a.upper(), None, None
    return None, None, None


@dp.message(CommandStart())
async def start(msg: Message, command: CommandObject, subs=None, store=None):
    room, source, referrer = parse_start(command.args)
    if store and msg.from_user:
        store.record_start(str(msg.from_user.id))   # /start statistikasi
    if store and msg.from_user:  # obunadan oldin yozamiz: obuna bo'lgach manba yo'qolmasin
        store.attribute(str(msg.from_user.id), source, referrer)
    lang = lang_of(msg.from_user, store)
    if await blocked(msg, subs, room or "", lang):
        return
    if room:
        text = tr("start_room", lang, room=room)
    elif referrer:
        text = tr("start_ref", lang, coins=WELCOME_COINS)
    else:
        text = tr("start", lang)
    await msg.answer(text, reply_markup=webapp_kb(room, lang), parse_mode="HTML")


_help_last: dict = {}


@dp.message(Command("yordam"))
async def help_request(msg: Message, command: CommandObject, bot: Bot, store=None, admins=None):
    """Foydalanuvchi adminga murojaat yozadi: /yordam matn. Admin uni to'lov botida ko'radi va /javob bilan javob beradi."""
    lang = lang_of(msg.from_user, store)
    text = (command.args or "").strip()
    if not text:
        await msg.answer(tr("help_prompt", lang), parse_mode="HTML")
        return
    now = time.time()
    if now - _help_last.get(msg.from_user.id, 0) < 30:
        await msg.answer(tr("help_wait", lang))
        return
    _help_last[msg.from_user.id] = now
    text = text[:1000]
    if PAYBOT:
        await PAYBOT.notify_support(str(msg.from_user.id), msg.from_user.full_name, text)
    else:
        for admin in admins or ():
            try:
                await bot.send_message(admin, f"🆘 Murojaat: {msg.from_user.full_name} (ID {msg.from_user.id})\n\n{text}")
            except Exception:
                log.exception("adminga murojaat yuborib bo'lmadi")
    await msg.answer(tr("help_sent", lang))


@dp.message(Command("eslatma"))
async def toggle_remind(msg: Message, store=None):
    """Kunlik bonus eslatmasini yoqish/o'chirish."""
    if not store or not msg.from_user:
        return
    lang = lang_of(msg.from_user, store)
    p = store.profile(str(msg.from_user.id))
    if not p:
        await msg.answer(tr("fallback", lang), reply_markup=webapp_kb(lang=lang))
        return
    on = not p.get("remind", 1)
    store.set_remind(str(msg.from_user.id), on)
    await msg.answer(tr("remind_on" if on else "remind_off", lang))


@dp.message(Command("play"))
async def play(msg: Message, subs=None, store=None):
    lang = lang_of(msg.from_user, store)
    if await blocked(msg, subs, "", lang):
        return
    await msg.answer(tr("play", lang),
                     reply_markup=InlineKeyboardMarkup(inline_keyboard=[[_btn(tr("btn_quick", lang), "/?quick=1")]]))


@dp.message(Command("bots"))
async def bots(msg: Message, subs=None, store=None):
    lang = lang_of(msg.from_user, store)
    if await blocked(msg, subs, "", lang):
        return
    await msg.answer(tr("bots", lang),
                     reply_markup=InlineKeyboardMarkup(inline_keyboard=[[_btn(tr("btn_classic", lang), "/?solo=1")]]))


@dp.message(Command("pushup", "duel"))
async def pushup(msg: Message, subs=None, store=None):
    lang = lang_of(msg.from_user, store)
    if await blocked(msg, subs, "", lang):
        return
    await msg.answer(tr("pushup", lang), parse_mode="HTML",
                     reply_markup=InlineKeyboardMarkup(inline_keyboard=[[_btn(tr("btn_pushup", lang), "/?pushup=1")]]))


@dp.message(Command("rules"))
async def rules(msg: Message, store=None):
    from uno.botlang import T
    lang = lang_of(msg.from_user, store)
    await msg.answer(T["rules"].get(lang) or RULES, parse_mode="HTML")


@dp.message(Command("maxfiylik"))
async def privacy(msg: Message, store=None):
    from uno.botlang import T
    lang = lang_of(msg.from_user, store)
    await msg.answer(T["privacy"].get(lang) or PRIVACY, parse_mode="HTML")


@dp.message(Command("help"))
async def help_(msg: Message, store=None):
    from uno.botlang import T
    lang = lang_of(msg.from_user, store)
    await msg.answer(T["help"].get(lang) or HELP, reply_markup=webapp_kb(lang=lang), parse_mode="HTML")


# ---------------- Admin buyruqlari (faqat ADMIN_IDS dagi Telegram ID'lar) ----------------
ADMIN_HELP = (
    "<b>Admin buyruqlari</b>\n"
    "/kanallar: majburiy obuna kanallari\n"
    "/kanal_qosh <code>@kanal</code>: kanal qo'shish (yopiq kanal: <code>/kanal_qosh -100123… https://t.me/+havola</code>)\n"
    "/kanal_ochir <code>@kanal</code> yoki tartib raqami: o'chirish\n"
    "/tekshir <code>ID</code>: shu foydalanuvchi kanallarga obuna ekanini tekshirish (ID'ni u botga /id yozib bilib beradi)\n"
    "/ochir_foydalanuvchi <code>ID</code>: foydalanuvchi so'rovi bo'yicha uning ma'lumotini o'chirish\n"
    "/yechish: kutilayotgan pul yechish so'rovlari\n"
    "/karta <code>8600… Ism</code>: tanga sotib olish uchun karta (chek shu kartaga)\n"
    "/tanga_ber <code>ID SON</code>: qo'lda tanga berish\n"
    "/ruxsat <code>ID</code>: do'st taklif qilmasdan pul yechishga ruxsat (/ruxsat_ochir ID: bekor qilish)\n"
    "/statistika (yoki /stat): statistika — /start bosganlar, onlayn, manbalar\n"
    "/admin: shu panel\n\n"
    "Muhim: bot kanalda <b>administrator</b> bo'lishi shart. Kanal ID'sini bilish uchun kanaldan biror postni shu botga yo'llang (forward)."
)


def is_admin(user_id: int, admins) -> bool:
    return user_id in (admins or ())


async def admin_only(msg: Message, admins) -> bool:
    if msg.from_user and is_admin(msg.from_user.id, admins):
        return True
    if not admins:
        await msg.answer("Admin hali sozlanmagan. Telegram ID'ingizni /id bilan bilib, serverda "
                         "<code>bash deploy/set-admin.sh ID</code> buyrug'ini bajaring.", parse_mode="HTML")
    else:
        await msg.answer("Bu buyruq faqat admin uchun.")
    return False


def channels_text(subs) -> str:
    chans = subs.channels if subs else []
    if not chans:
        return "📢 Majburiy obuna: <b>o'chiq</b>"
    lines = [f"{i}. {c.name}  {c.url}" for i, c in enumerate(chans, 1)]
    return "📢 Majburiy obuna kanallari:\n" + "\n".join(lines)


@dp.message(Command("id"))
async def my_id(msg: Message):
    await msg.answer(f"Sizning Telegram ID'ingiz: <code>{msg.from_user.id}</code>", parse_mode="HTML")


@dp.message(Command("admin", "statistika", "stat"))
async def admin_panel(msg: Message, subs=None, store=None, admins=None, stats=None):
    if not await admin_only(msg, admins):
        return
    s = stats() if stats else {}
    total = store.count_players() if store else "?"
    src = store.source_stats(8) if store else []
    st = store.start_stats() if store else None
    st_text = (f"▶️ /start bosganlar: <b>{st['total']}</b> (bugun +{st['today']}, 7 kunda +{st['week']})\n"
               f"📱 Mini App'ni ochgan: <b>{st['opened']}</b> · o'ynagan: <b>{st['played']}</b>\n") if st else ""
    src_text = ("📈 Manbalar (kirgan / o'ynagan):\n" + "\n".join(f"• {r['source']}: {r['users']} / {r['played']}" for r in src) + "\n\n") if src else ""
    await msg.answer(
        "<b>👑 Admin paneli</b>\n"
        f"Jami foydalanuvchilar: <b>{total}</b>\n{st_text}"
        f"Hozir onlayn: <b>{s.get('online', '?')}</b> · o'yinda: <b>{s.get('playing', '?')}</b> · "
        f"ochiq xonalar: <b>{s.get('open_rooms', '?')}</b>\n\n{src_text}{channels_text(subs)}\n\n{ADMIN_HELP}",
        parse_mode="HTML", disable_web_page_preview=True)


@dp.message(Command("kanallar"))
async def channels_list(msg: Message, subs=None, admins=None):
    if await admin_only(msg, admins):
        await msg.answer(channels_text(subs), parse_mode="HTML", disable_web_page_preview=True)


@dp.message(Command("ochir_foydalanuvchi"))
async def delete_user(msg: Message, command: CommandObject, store=None, admins=None):
    """Foydalanuvchi o'z ma'lumotini o'chirishni so'raganda: admin shu buyruq bilan o'chiradi."""
    if not await admin_only(msg, admins):
        return
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await msg.answer("Foydalanuvchi Telegram ID'sini yozing: <code>/ochir_foydalanuvchi 123456789</code>", parse_mode="HTML")
        return
    ok = store.delete_player(arg) if store else False
    await msg.answer(f"🗑 <code>{arg}</code> ma'lumotlari o'chirildi." if ok else f"<code>{arg}</code> bo'yicha ma'lumot topilmadi.", parse_mode="HTML")


@dp.message(Command("tekshir"))
async def check_user(msg: Message, command: CommandObject, subs=None, admins=None):
    """Diagnostika: berilgan foydalanuvchi har bir kanalda qanday holatda ekanini ko'rsatadi."""
    if not await admin_only(msg, admins):
        return
    arg = (command.args or "").strip()
    uid = int(arg) if arg.isdigit() else msg.from_user.id
    lines = [f"🔎 Foydalanuvchi <code>{uid}</code>"]
    if not subs or not subs.channels:
        lines.append("Majburiy obuna o'chiq: ro'yxatda kanal yo'q (/kanal_qosh).")
    elif subs.get_member is None:
        lines.append("Tekshirib bo'lmaydi: server BOT_TOKEN siz ishga tushgan.")
    else:
        for ch in subs.channels:
            try:
                st = await subs.get_member(ch.chat, uid)
                ok = st in MEMBER_STATUSES
                lines.append(f"{ch.name}: <b>{st}</b> → " + ("obuna ✅ (o'tkaziladi)" if ok else "obuna emas ❌ (to'siladi)"))
            except Exception as e:
                lines.append(f"{ch.name}: ⚠️ XATO: {str(e)[:150]}\n(shu sababli bu kanal bo'yicha hamma o'tkaziladi; botni kanalda admin qiling)")
    if not arg:
        lines.append("\nBoshqa odamni tekshirish: <code>/tekshir ID</code>")
    await msg.answer("\n".join(lines), parse_mode="HTML", disable_web_page_preview=True)


@dp.message(Command("kanal_qosh"))
async def channel_add(msg: Message, command: CommandObject, bot: Bot, subs=None, admins=None):
    if not await admin_only(msg, admins):
        return
    args = (command.args or "").split()
    if not args:
        await msg.answer("Kanalni yozing: <code>/kanal_qosh @kanal_nomi</code>\nYopiq kanal: "
                         "<code>/kanal_qosh -1001234567890 https://t.me/+havola</code>", parse_mode="HTML")
        return
    if len(subs.channels) >= MAX_CHANNELS:
        await msg.answer(f"❌ Ko'pi bilan {MAX_CHANNELS} ta kanal qo'shish mumkin. Avval /kanal_ochir bilan olib tashlang.")
        return
    first = normalize_chat(args[0])
    if PRIVATE_LINK.search(args[0]):
        await msg.answer("Yopiq kanal havolasidan kanal ID'sini aniqlab bo'lmaydi. Kanaldan biror postni shu botga yo'llang "
                         "(forward): bot ID'ni va tayyor buyruqni ko'rsatadi.")
        return
    try:
        chat_ref = first if first.startswith("@") else int(first)
        if isinstance(chat_ref, str):
            parse_channels(chat_ref)  # nom qoidasini tekshiradi
    except ValueError as e:
        await msg.answer(f"❌ Kanal @nom yoki -100… raqam bo'lishi kerak. {e}" if first.startswith("@") else
                         "❌ Kanal @nom yoki -100… raqam bo'lishi kerak.")
        return
    try:  # kanal bormi va bot unda adminmi
        chat = await bot.get_chat(chat_ref)
        me = await bot.get_chat_member(chat_ref, bot.id)
    except Exception:
        await msg.answer("❌ Kanal topilmadi yoki bot kanalda yo'q. Avval botni kanalga administrator qilib qo'shing.")
        return
    if me.status not in ("administrator", "creator"):
        await msg.answer("❌ Bot kanalda administrator emas. Kanal → Administratorlar → botni qo'shing, so'ng qayta urining.")
        return
    title = (getattr(chat, "title", "") or str(first)).replace(",", " ").replace("|", " ").strip()
    if isinstance(chat_ref, str):
        url = args[1] if len(args) > 1 else f"https://t.me/{chat_ref[1:]}"
    else:
        url = args[1] if len(args) > 1 else ""
        if not url:
            try:
                url = (await bot.create_chat_invite_link(chat_ref)).invite_link
            except Exception:
                await msg.answer("❌ Yopiq kanal uchun taklif havolasi kerak: <code>/kanal_qosh -100… https://t.me/+havola</code>", parse_mode="HTML")
                return
    if not url.startswith("https://"):
        await msg.answer("❌ Havola https:// bilan boshlanishi kerak.")
        return
    new = Channel(chat_ref, url, title)
    if any(str(c.chat).lower() == str(chat_ref).lower() for c in subs.channels):
        await msg.answer("Bu kanal ro'yxatda allaqachon bor.")
        return
    subs.set_channels([*subs.channels, new])
    await msg.answer(f"✅ Qo'shildi: <b>{title}</b>\n\n{channels_text(subs)}", parse_mode="HTML", disable_web_page_preview=True)


@dp.message(Command("kanal_ochir"))
async def channel_remove(msg: Message, command: CommandObject, subs=None, admins=None):
    if not await admin_only(msg, admins):
        return
    arg = (command.args or "").strip()
    chans = list(subs.channels)
    if not arg:
        await msg.answer("Qaysi kanalni? <code>/kanal_ochir @kanal</code> yoki tartib raqami.\n\n" + channels_text(subs),
                         parse_mode="HTML", disable_web_page_preview=True)
        return
    idx = None
    if arg.isdigit() and 1 <= int(arg) <= len(chans):
        idx = int(arg) - 1
    else:
        idx = next((i for i, c in enumerate(chans) if str(c.chat).lower() == arg.lower()), None)
    if idx is None:
        await msg.answer("❌ Bunday kanal ro'yxatda yo'q.\n\n" + channels_text(subs), parse_mode="HTML", disable_web_page_preview=True)
        return
    removed = chans.pop(idx)
    subs.set_channels(chans)
    await msg.answer(f"🗑 O'chirildi: <b>{removed.name}</b>\n\n{channels_text(subs)}", parse_mode="HTML", disable_web_page_preview=True)


@dp.message(F.text.regexp(TME_ANY))
async def link_message(msg: Message, admins=None, subs=None):
    """Admin kanal havolasini oddiy xabar qilib yuborsa: tayyor buyruqni ko'rsatamiz."""
    if not (msg.from_user and is_admin(msg.from_user.id, admins)):
        return await fallback(msg, subs=subs)
    text = msg.text or ""
    if PRIVATE_LINK.search(text):
        await msg.answer("Bu yopiq kanal havolasi. Kanal ID'sini bilish uchun kanaldan biror postni shu botga yo'llang (forward).")
        return
    for word in text.split():
        chat = normalize_chat(word)
        if chat.startswith("@"):
            await msg.answer(f"Kanalni majburiy obunaga qo'shish uchun (bot kanalda admin bo'lsin):\n<code>/kanal_qosh {chat}</code>", parse_mode="HTML")
            return
    await fallback(msg, subs=subs)


@dp.message(F.forward_origin.chat.type == "channel")
async def forwarded_channel_post(msg: Message, admins=None, subs=None):
    """Admin kanaldan post yo'llasa: kanal ID'si va qo'shish buyrug'ini ko'rsatamiz."""
    if not (msg.from_user and is_admin(msg.from_user.id, admins)):
        return await fallback(msg, subs=subs)
    chat = msg.forward_origin.chat
    uname = f"@{chat.username}" if getattr(chat, "username", None) else None
    cmd = f"/kanal_qosh {uname}" if uname else f"/kanal_qosh {chat.id} https://t.me/+TAKLIF_HAVOLASI"
    await msg.answer(f"📢 <b>{chat.title}</b>\nID: <code>{chat.id}</code>\n"
                     f"{'Nom: ' + uname if uname else 'Yopiq kanal'}\n\nQo'shish:\n<code>{cmd}</code>", parse_mode="HTML")


@dp.message()
async def fallback(msg: Message, subs=None, store=None):
    lang = lang_of(msg.from_user, store)
    if await blocked(msg, subs, "", lang):
        return
    await msg.answer(tr("fallback", lang), reply_markup=webapp_kb(lang=lang))


USER_COMMANDS = {
    "uz": [("start", "O'yinni boshlash"), ("play", "Tez o'yin (odamlar bilan)"), ("bots", "Klassik: kompyuterga qarshi"), ("pushup", "Surilish dueli: Boss yoki 1vs1"),
           ("rules", "O'yin qoidalari"), ("help", "Yordam"), ("maxfiylik", "Ma'lumotlar haqida"), ("yordam", "Adminga yozish"), ("eslatma", "Eslatmalarni yoqish/o'chirish"), ("id", "Mening Telegram ID'im")],
    "ru": [("start", "Начать игру"), ("play", "Быстрая игра (с людьми)"), ("bots", "Классика: против компьютера"), ("pushup", "Дуэль отжиманий: Босс или 1 на 1"),
           ("rules", "Правила игры"), ("help", "Помощь"), ("maxfiylik", "О ваших данных"), ("yordam", "Написать администратору"), ("eslatma", "Напоминания вкл/выкл"), ("id", "Мой Telegram ID")],
    "en": [("start", "Start the game"), ("play", "Quick match (with people)"), ("bots", "Classic: versus the computer"), ("pushup", "Push-up duel: Boss or 1vs1"),
           ("rules", "Game rules"), ("help", "Help"), ("maxfiylik", "About your data"), ("yordam", "Contact the admin"), ("eslatma", "Reminders on/off"), ("id", "My Telegram ID")],
}
# faqat adminlarga ko'rinadigan qo'shimcha buyruqlar ("/" bosganda ro'yxatda chiqadi)
ADMIN_COMMANDS = [
    ("admin", "Admin paneli"), ("statistika", "Statistika"), ("kanallar", "Majburiy obuna kanallari"),
    ("kanal_qosh", "Kanal qo'shish: @kanal"), ("kanal_ochir", "Kanalni o'chirish"), ("tekshir", "Obunani tekshirish: ID"),
    ("yechish", "Kutilayotgan pul yechish so'rovlari"), ("karta", "To'lov kartasi: raqam Ism"), ("tanga_ber", "Tanga berish: ID SON"), ("tanga_ol", "Tanga olish (ayirish): ID SON"),
    ("ruxsat", "Do'st shartisiz yechish: ID"), ("ruxsat_ochir", "Ruxsatni bekor qilish: ID"), ("ochir_foydalanuvchi", "Foydalanuvchini o'chirish: ID"),
]


async def setup(bot: Bot, admins=frozenset()):
    """Buyruqlar ro'yxati ("/" bosganda), adminlarga to'liq ro'yxat va chat menyusidagi «O'ynash» tugmasi. Xato bo'lsa, bot baribir ishlaydi."""
    from aiogram.types import BotCommandScopeChat
    try:
        for lang, cmds in USER_COMMANDS.items():
            await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in cmds], language_code=None if lang == "uz" else lang)
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="🎴 O'ynash", web_app=WebAppInfo(url=base_url())))
    except Exception as e:
        log.warning("buyruqlar yoki menyu tugmasini sozlab bo'lmadi: %s: %s", type(e).__name__, e)
    for admin in admins or ():   # adminga: o'yinchi buyruqlari + hamma admin buyruqlari (admin botni /start qilgan bo'lishi kerak)
        try:
            await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in ADMIN_COMMANDS + USER_COMMANDS["uz"]], scope=BotCommandScopeChat(chat_id=admin))
        except Exception as e:
            log.warning("admin %s uchun buyruqlar menyusi o'rnatilmadi: %s: %s", admin, type(e).__name__, e)


async def run_bot(bot: Bot, subs=None, store=None, admins=frozenset(), stats=None):
    await setup(bot, admins)
    await dp.start_polling(bot, handle_signals=False, subs=subs, store=store, admins=admins, stats=stats)
