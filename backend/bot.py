import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (BotCommand, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           MenuButtonWebApp, Message, WebAppInfo)

log = logging.getLogger("uno.bot")
dp = Dispatcher()

RULES = (
    "<b>UNO qoidalari</b>\n"
    "• Maqsad: qo'lingizdagi barcha kartalardan birinchi bo'lib qutulish.\n"
    "• Karta rangi, raqami yoki belgisi ochiq karta bilan mos kelishi kerak. Mos karta bo'lmasa, to'plamdan bittasini olasiz.\n"
    "• <b>Skip</b> keyingi o'yinchini o'tkazadi, <b>Reverse</b> yo'nalishni almashtiradi, <b>+2</b> keyingisiga 2 karta beradi.\n"
    "• <b>Wild</b> rangni o'zgartiradi. <b>+4</b> keyingisiga 4 karta beradi, uni faqat qo'lingizda hozirgi rangdagi karta bo'lmaganda tashlash mumkin.\n"
    "• Bitta karta qolganda <b>UNO!</b> tugmasini bosing. Aytmasangiz, raqib sizni ushlab olsa, 2 karta olasiz.\n"
    "• Har yurishga 40 soniya. Kechiksangiz, sizning o'rningizga avtomatik yuriladi."
)
HELP = (
    "Men <b>UNO</b> botman 🎴\n\n"
    "/start: o'yinni boshlash\n"
    "/play: boshqa odamlar bilan tez o'yin (5 kishi yig'ilganda boshlanadi)\n"
    "/bots: kompyuter raqiblar bilan o'ynash\n"
    "/rules: o'yin qoidalari\n\n"
    "Do'stlar bilan o'ynash uchun: «O'ynash» → «Xona yaratish» → kodni yoki havolani yuboring."
)


def base_url() -> str:
    return os.environ["WEBAPP_URL"].rstrip("/")


def _btn(text: str, path: str = "") -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=f"{base_url()}{path}"))


def webapp_kb(room: str | None = None) -> InlineKeyboardMarkup:
    if room:
        return InlineKeyboardMarkup(inline_keyboard=[[_btn("🎴 O'ynash", f"/?room={room}")]])
    return InlineKeyboardMarkup(inline_keyboard=[
        [_btn("🎴 O'ynash")],
        [_btn("⚡ Tez o'yin", "/?quick=1"), _btn("🤖 Botlar bilan", "/?solo=1")],
    ])


SUB_TEXT = "O'ynash uchun avval quyidagi kanallarga obuna bo'ling, so'ng «✅ Tekshirish» tugmasini bosing 👇"


def sub_kb(missing: list[dict], payload: str = "") -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"📢 {c['name']}", url=c["url"])] for c in missing]
    rows.append([InlineKeyboardButton(text="✅ Tekshirish", callback_data=f"chk:{payload}"[:64])])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def blocked(msg: Message, subs, payload: str = "") -> bool:
    """Obuna bo'lmagan bo'lsa, so'rovni to'xtatib, obuna tugmalarini ko'rsatadi."""
    missing = await subs.missing(msg.from_user.id) if subs and msg.from_user else []
    if missing:
        await msg.answer(SUB_TEXT, reply_markup=sub_kb(missing, payload))
        return True
    return False


@dp.callback_query(F.data.startswith("chk:"))
async def check_sub(cb: CallbackQuery, subs=None):
    missing = await subs.missing(cb.from_user.id, fresh=True) if subs else []
    if missing:
        await cb.answer("Hali hamma kanalga obuna bo'lmagansiz", show_alert=True)
        return
    room = cb.data[4:] or None
    if cb.message:
        await cb.message.edit_text("✅ Rahmat! Endi o'ynashingiz mumkin 👇", reply_markup=webapp_kb(room))
    await cb.answer()


@dp.message(CommandStart())
async def start(msg: Message, command: CommandObject, subs=None):
    room = (command.args or "").strip().upper()[:5] or None
    if await blocked(msg, subs, room or ""):
        return
    text = (f"Xona <b>{room}</b> ga qo'shilish uchun tugmani bosing 👇" if room
            else "Salom! Men <b>UNO</b> botman 🎴\nO'ynash, tez o'yin yoki botlar bilan mashq qilish uchun tugmani bosing.\nQoidalar: /rules")
    await msg.answer(text, reply_markup=webapp_kb(room), parse_mode="HTML")


@dp.message(Command("play"))
async def play(msg: Message, subs=None):
    if await blocked(msg, subs):
        return
    await msg.answer("Tez o'yin: 5 kishi yig'ilishi bilan boshlanadi 👇",
                     reply_markup=InlineKeyboardMarkup(inline_keyboard=[[_btn("⚡ Tez o'yin", "/?quick=1")]]))


@dp.message(Command("bots"))
async def bots(msg: Message, subs=None):
    if await blocked(msg, subs):
        return
    await msg.answer("Kompyuter raqiblar bilan o'ynang 👇",
                     reply_markup=InlineKeyboardMarkup(inline_keyboard=[[_btn("🤖 Botlar bilan", "/?solo=1")]]))


@dp.message(Command("rules"))
async def rules(msg: Message):
    await msg.answer(RULES, parse_mode="HTML")


@dp.message(Command("help"))
async def help_(msg: Message):
    await msg.answer(HELP, reply_markup=webapp_kb(), parse_mode="HTML")


@dp.message()
async def fallback(msg: Message, subs=None):
    if await blocked(msg, subs):
        return
    await msg.answer("O'ynash uchun tugmani bosing 👇 (yordam: /help)", reply_markup=webapp_kb())


async def setup(bot: Bot):
    """Buyruqlar ro'yxati va chat menyusidagi «O'ynash» tugmasi. Xato bo'lsa, bot baribir ishlaydi."""
    try:
        await bot.set_my_commands([
            BotCommand(command="start", description="O'yinni boshlash"),
            BotCommand(command="play", description="Tez o'yin (odamlar bilan)"),
            BotCommand(command="bots", description="Botlar bilan o'ynash"),
            BotCommand(command="rules", description="O'yin qoidalari"),
            BotCommand(command="help", description="Yordam"),
        ])
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="🎴 O'ynash", web_app=WebAppInfo(url=base_url())))
    except Exception:
        log.exception("buyruqlar yoki menyu tugmasini sozlab bo'lmadi")


async def run_bot(bot: Bot, subs=None):
    await setup(bot)
    await dp.start_polling(bot, handle_signals=False, subs=subs)
