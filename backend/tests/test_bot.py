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
