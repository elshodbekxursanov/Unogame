"""Surilish dueli uchun alohida bot (PUSH_BOT_TOKEN). Mini-ilova faqat surilish dueli rejimida ochiladi (?pushup=1&only=1).
Hisob, tanga va reyting asosiy ilova bilan umumiy (bir xil baza)."""
import contextlib
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandObject
from aiogram.types import (BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp, Message, WebAppInfo)

from uno import pushup
from uno.botlang import lang_of

log = logging.getLogger("pushbot")
pdp = Dispatcher()
DEFAULT_LANG = "uz"

TX = {
    "start": {
        "uz": "💪 <b>Surilish dueli</b>\nKamera surilishlaringizni sanaydi. 30 soniyada «Boss»dan ko'proq qiling, ELO va ligangizni oshiring, tanga yuting!\n\nBoshlash uchun tugmani bosing 👇",
        "ru": "💪 <b>Дуэль отжиманий</b>\nКамера считает ваши отжимания. Сделайте за 30 секунд больше «Босса», растите ELO и лигу, выигрывайте монеты!\n\nНажмите кнопку, чтобы начать 👇",
        "en": "💪 <b>Push-up duel</b>\nThe camera counts your push-ups. Beat the Boss in 30 seconds, raise your ELO and league, win coins!\n\nTap the button to start 👇",
    },
    "btn": {"uz": "💪 Duelni boshlash", "ru": "💪 Начать дуэль", "en": "💪 Start duel"},
    "help": {
        "uz": "/start: duelni boshlash\n/me: mening ligam va natijalarim\n/top: eng kuchlilar\n/help: yordam\n\nTelefonni yerga qo'ying, yelka va qo'llaringiz kadrda ko'rinsin. Kamera video yuklamaydi, hammasi telefoningizda hisoblanadi.",
        "ru": "/start: начать дуэль\n/me: моя лига и результаты\n/top: сильнейшие\n/help: помощь\n\nПоложите телефон на пол, плечи и руки должны быть в кадре. Видео не загружается, всё считается на телефоне.",
        "en": "/start: start a duel\n/me: my league and stats\n/top: top players\n/help: help\n\nPut the phone on the floor with your shoulders and arms in frame. No video is uploaded, everything is computed on your phone.",
    },
    "me": {
        "uz": "{icon} <b>{league}</b> · {lp} LP\n{elo} elo · {wins} g'alaba / {games} o'yin · rekord {best}",
        "ru": "{icon} <b>{league}</b> · {lp} LP\n{elo} elo · {wins} побед / {games} игр · рекорд {best}",
        "en": "{icon} <b>{league}</b> · {lp} LP\n{elo} elo · {wins} wins / {games} games · best {best}",
    },
    "top": {"uz": "🏆 <b>Eng kuchlilar</b>", "ru": "🏆 <b>Сильнейшие</b>", "en": "🏆 <b>Top players</b>"},
    "empty": {"uz": "Hali hech kim o'ynamagan. Birinchi bo'ling!", "ru": "Пока никто не играл. Будьте первым!", "en": "Nobody has played yet. Be the first!"},
}
ICONS = ["🥉", "🛡", "⚔️", "👑", "🔥"]
COMMANDS = {
    "uz": [("start", "Duelni boshlash"), ("me", "Mening ligam"), ("top", "Eng kuchlilar"), ("help", "Yordam")],
    "ru": [("start", "Начать дуэль"), ("me", "Моя лига"), ("top", "Сильнейшие"), ("help", "Помощь")],
    "en": [("start", "Start duel"), ("me", "My league"), ("top", "Top players"), ("help", "Help")],
}


def x(key: str, lang: str, **kw) -> str:
    s = TX[key].get(lang) or TX[key]["uz"]
    return s.format(**kw) if kw else s


def url() -> str:
    return os.environ["WEBAPP_URL"].rstrip("/") + "/?pushup=1&only=1"


def kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=x("btn", lang), web_app=WebAppInfo(url=url()))]])


def esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@pdp.message(Command("start", "play"))
async def start(msg: Message, store=None):
    lang = lang_of(msg.from_user, store)
    if store and msg.from_user:
        store.touch(str(msg.from_user.id), (msg.from_user.first_name or "Player")[:24])
    await msg.answer(x("start", lang), reply_markup=kb(lang), parse_mode="HTML")


@pdp.message(Command("help"))
async def help_cmd(msg: Message, store=None):
    await msg.answer(x("help", lang_of(msg.from_user, store)), reply_markup=kb(lang_of(msg.from_user, store)))


@pdp.message(Command("me"))
async def me(msg: Message, store=None):
    lang = lang_of(msg.from_user, store)
    i = store.pushup_info(str(msg.from_user.id))
    lg = i["league"]
    await msg.answer(x("me", lang, icon=ICONS[lg["idx"]], league=lg["name"], lp=lg["lp"], elo=i["elo"], wins=i["wins"], games=i["games"], best=i["best"]),
                     reply_markup=kb(lang), parse_mode="HTML")


@pdp.message(Command("top"))
async def top(msg: Message, store=None):
    lang = lang_of(msg.from_user, store)
    rows = store.pushup_top(10)
    lines = [f"{n}. {esc(r['name'])}: {r['elo']} elo ({r['league']})" for n, r in enumerate(rows, 1)]
    await msg.answer(x("top", lang) + "\n\n" + ("\n".join(lines) if lines else x("empty", lang)), reply_markup=kb(lang), parse_mode="HTML")


@pdp.message()
async def fallback(msg: Message, store=None):
    lang = lang_of(msg.from_user, store)
    await msg.answer(x("start", lang), reply_markup=kb(lang), parse_mode="HTML")


async def run_pushbot(bot: Bot, store):
    with contextlib.suppress(Exception):
        await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in COMMANDS["en"]])
        for lg, cmds in COMMANDS.items():
            await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in cmds], language_code=lg)
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="💪 Duel", web_app=WebAppInfo(url=url())))
    await pdp.start_polling(bot, handle_signals=False, store=store)
