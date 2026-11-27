import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup,
                           Message, WebAppInfo)

dp = Dispatcher()


def webapp_kb(room: str | None = None) -> InlineKeyboardMarkup:
    url = os.environ["WEBAPP_URL"].rstrip("/")
    if room:
        url += f"/?room={room}"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎴 O'ynash", web_app=WebAppInfo(url=url))]
    ])


@dp.message(CommandStart())
async def start(msg: Message, command: CommandObject):
    room = (command.args or "").strip().upper()[:5] or None
    text = (f"Xona <b>{room}</b> ga qo'shilish uchun tugmani bosing 👇" if room
            else "Salom! Men <b>UNO</b> botman 🎴\nYangi o'yin boshlash yoki do'stlaringiz xonasiga qo'shilish uchun tugmani bosing.")
    await msg.answer(text, reply_markup=webapp_kb(room), parse_mode="HTML")


@dp.message()
async def fallback(msg: Message):
    await msg.answer("O'ynash uchun tugmani bosing 👇", reply_markup=webapp_kb())


async def run_bot(token: str):
    bot = Bot(token)
    await dp.start_polling(bot, handle_signals=False)
