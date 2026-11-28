import os

os.environ["WEBAPP_URL"] = "https://uno.example.com/"
import bot  # noqa: E402


def urls(kb):
    return [b.web_app.url for row in kb.inline_keyboard for b in row]


def test_main_keyboard_has_play_quick_and_bots():
    assert urls(bot.webapp_kb()) == [
        "https://uno.example.com", "https://uno.example.com/?quick=1", "https://uno.example.com/?solo=1",
    ]


def test_room_invite_keyboard_opens_that_room():
    assert urls(bot.webapp_kb("ABCDE")) == ["https://uno.example.com/?room=ABCDE"]


def test_texts_cover_commands_and_rules():
    for cmd in ("/start", "/play", "/bots", "/rules"):
        assert cmd in bot.HELP
    assert "+4" in bot.RULES and "UNO" in bot.RULES


import asyncio  # noqa: E402

from uno.subs import Channel, Subscriptions  # noqa: E402


class FakeMsg:
    def __init__(self, uid):
        self.from_user = type("U", (), {"id": uid})()
        self.sent = []

    async def answer(self, text, reply_markup=None, **kw):
        self.sent.append((text, reply_markup))


def make_subs(members):
    async def get(chat, uid):
        return "member" if uid in members else "left"
    return Subscriptions([Channel("@kanalim", "https://t.me/kanalim", "@kanalim")], get, ttl_missing=0)


def test_sub_keyboard_has_channel_links_and_check_button():
    kb = bot.sub_kb([{"name": "@kanalim", "url": "https://t.me/kanalim"}], "ABCDE")
    assert kb.inline_keyboard[0][0].url == "https://t.me/kanalim"
    assert kb.inline_keyboard[1][0].callback_data == "chk:ABCDE"
    assert bot.sub_kb([], "").inline_keyboard[0][0].callback_data == "chk:"


def test_unsubscribed_user_is_blocked_with_sub_buttons_and_member_passes():
    s = make_subs({10})
    m = FakeMsg(99)
    assert asyncio.run(bot.blocked(m, s, "ROOM1")) is True
    text, kb = m.sent[0]
    assert "obuna" in text and kb.inline_keyboard[-1][0].callback_data == "chk:ROOM1"
    ok = FakeMsg(10)
    assert asyncio.run(bot.blocked(ok, s)) is False and ok.sent == []
    assert asyncio.run(bot.blocked(FakeMsg(99), None)) is False   # obuna yoqilmagan
