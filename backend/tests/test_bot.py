import os

os.environ["WEBAPP_URL"] = "https://uno.example.com/"
from uno.store import WELCOME_COINS
import bot  # noqa: E402


def urls(kb):
    return [b.web_app.url for row in kb.inline_keyboard for b in row]


def test_main_keyboard_has_play_quick_and_bots():
    assert urls(bot.webapp_kb()) == [
        "https://uno.example.com", "https://uno.example.com/?quick=1", "https://uno.example.com/?solo=1",
        "https://uno.example.com/?pushup=1",
    ]


def test_room_invite_keyboard_opens_that_room():
    assert urls(bot.webapp_kb("ABCDE")) == ["https://uno.example.com/?room=ABCDE"]


def test_texts_cover_commands_and_rules():
    for cmd in ("/start", "/play", "/bots", "/pushup", "/rules"):
        assert cmd in bot.HELP
    assert "+4" in bot.RULES and bot.CALL in bot.RULES and bot.BRAND in bot.RULES


import asyncio  # noqa: E402

from uno.subs import Channel, Subscriptions, parse_channels  # noqa: E402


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


from aiogram.filters import CommandObject  # noqa: E402

from uno.store import Store  # noqa: E402


class FakeChat:
    def __init__(self, id=-100555, title="Yangi Kanal", username=None):
        self.id, self.title, self.username, self.type = id, title, username, "channel"


class FakeBot:
    id = 4242

    def __init__(self, status="administrator", exists=True, link_ok=True):
        self.status, self.exists, self.link_ok, self.asked = status, exists, link_ok, []

    async def get_chat(self, ref):
        self.asked.append(ref)
        if not self.exists:
            raise RuntimeError("chat not found")
        return FakeChat(title="Yangi Kanal")

    async def get_chat_member(self, ref, uid):
        assert uid == self.id
        return type("M", (), {"status": self.status})()

    async def create_chat_invite_link(self, ref):
        if not self.link_ok:
            raise RuntimeError("no rights")
        return type("L", (), {"invite_link": "https://t.me/+auto"})()


def cmd(name, args=None):
    return CommandObject(prefix="/", command=name, args=args)


def last(m):
    return m.sent[-1][0]


def setup_admin():
    st = Store(":memory:")
    s = Subscriptions([], lambda *a: None, store=st)
    s.get_member = lambda *a: None  # yoqilgan holat
    return st, s


def test_non_admin_cannot_change_channels():
    st, s = setup_admin()
    m = FakeMsg(5)
    asyncio.run(bot.channel_add(m, cmd("kanal_qosh", "@kanal_x"), bot=FakeBot(), subs=s, admins={1}))
    assert "faqat admin" in last(m) and s.channels == []
    m2 = FakeMsg(5)
    asyncio.run(bot.channel_add(m2, cmd("kanal_qosh", "@kanal_x"), bot=FakeBot(), subs=s, admins=frozenset()))
    assert "sozlanmagan" in last(m2) and "/id" in last(m2)
    assert st.get_setting("required_channels") is None


def test_admin_adds_public_channel_which_is_verified_saved_and_listed():
    st, s = setup_admin()
    fb = FakeBot()
    m = FakeMsg(1)
    asyncio.run(bot.channel_add(m, cmd("kanal_qosh", "@kanal_x"), bot=fb, subs=s, admins={1}))
    assert fb.asked == ["@kanal_x"] and "✅" in last(m)
    assert [(c.chat, c.url) for c in s.channels] == [("@kanal_x", "https://t.me/kanal_x")]
    assert st.get_setting("required_channels") == "@kanal_x|https://t.me/kanal_x|Yangi Kanal"
    m2 = FakeMsg(1)
    asyncio.run(bot.channel_add(m2, cmd("kanal_qosh", "@kanal_x"), bot=fb, subs=s, admins={1}))
    assert "allaqachon" in last(m2) and len(s.channels) == 1


def test_bad_inputs_and_unverified_channels_are_rejected():
    st, s = setup_admin()
    for args, bad in [("", None), ("kanal", None), ("@ab", None)]:
        m = FakeMsg(1)
        asyncio.run(bot.channel_add(m, cmd("kanal_qosh", args or None), bot=FakeBot(), subs=s, admins={1}))
        assert s.channels == [], args
    m = FakeMsg(1)  # bot kanalda admin emas
    asyncio.run(bot.channel_add(m, cmd("kanal_qosh", "@kanal_x"), bot=FakeBot(status="member"), subs=s, admins={1}))
    assert "administrator emas" in last(m) and s.channels == []
    m = FakeMsg(1)  # kanal topilmadi
    asyncio.run(bot.channel_add(m, cmd("kanal_qosh", "@kanal_x"), bot=FakeBot(exists=False), subs=s, admins={1}))
    assert "topilmadi" in last(m) and s.channels == []
    assert st.get_setting("required_channels") is None   # hech narsa saqlanmadi


def test_private_channel_uses_given_or_auto_invite_link():
    st, s = setup_admin()
    asyncio.run(bot.channel_add(FakeMsg(1), cmd("kanal_qosh", "-100555 https://t.me/+given"), bot=FakeBot(), subs=s, admins={1}))
    assert s.channels[0].url == "https://t.me/+given" and s.channels[0].chat == -100555
    st2, s2 = setup_admin()
    asyncio.run(bot.channel_add(FakeMsg(1), cmd("kanal_qosh", "-100555"), bot=FakeBot(), subs=s2, admins={1}))
    assert s2.channels[0].url == "https://t.me/+auto"
    st3, s3 = setup_admin()
    m = FakeMsg(1)
    asyncio.run(bot.channel_add(m, cmd("kanal_qosh", "-100555"), bot=FakeBot(link_ok=False), subs=s3, admins={1}))
    assert "taklif havolasi kerak" in last(m) and s3.channels == []


def test_remove_by_name_or_number_and_channel_limit():
    st, s = setup_admin()
    for n in ("kanal_a", "kanal_b", "kanal_c"):
        asyncio.run(bot.channel_add(FakeMsg(1), cmd("kanal_qosh", "@" + n), bot=FakeBot(), subs=s, admins={1}))
    assert len(s.channels) == 3
    m = FakeMsg(1)
    asyncio.run(bot.channel_remove(m, cmd("kanal_ochir", "2"), subs=s, admins={1}))
    assert [c.chat for c in s.channels] == ["@kanal_a", "@kanal_c"] and "O'chirildi" in last(m)
    asyncio.run(bot.channel_remove(FakeMsg(1), cmd("kanal_ochir", "@KANAL_A"), subs=s, admins={1}))
    assert [c.chat for c in s.channels] == ["@kanal_c"]
    m = FakeMsg(1)
    asyncio.run(bot.channel_remove(m, cmd("kanal_ochir", "@yoq_kanal"), subs=s, admins={1}))
    assert "yo'q" in last(m) and len(s.channels) == 1
    asyncio.run(bot.channel_remove(FakeMsg(2), cmd("kanal_ochir", "1"), subs=s, admins={1}))   # admin emas
    assert len(s.channels) == 1
    for n in ("kanal_d", "kanal_e", "kanal_f", "kanal_g"):
        asyncio.run(bot.channel_add(FakeMsg(1), cmd("kanal_qosh", "@" + n), bot=FakeBot(), subs=s, admins={1}))
    m = FakeMsg(1)
    asyncio.run(bot.channel_add(m, cmd("kanal_qosh", "@kanal_h"), bot=FakeBot(), subs=s, admins={1}))
    assert len(s.channels) == bot.MAX_CHANNELS and "Ko'pi bilan" in last(m)


def test_admin_panel_shows_counts_and_id_command_works_for_anyone():
    st, s = setup_admin()
    st.touch("1", "A"); st.touch("2", "B")
    m = FakeMsg(1)
    asyncio.run(bot.admin_panel(m, subs=s, store=st, admins={1}, stats=lambda: {"online": 7, "playing": 3, "open_rooms": 2}))
    t = last(m)
    assert "Jami foydalanuvchilar: <b>2</b>" in t and "onlayn: <b>7</b>" in t and "/kanal_qosh" in t
    m = FakeMsg(777)
    asyncio.run(bot.my_id(m))
    assert "777" in last(m)
    m = FakeMsg(9)
    asyncio.run(bot.admin_panel(m, subs=s, store=st, admins={1}))
    assert "faqat admin" in last(m)


def test_normalize_chat_turns_public_links_into_usernames():
    n = bot.normalize_chat
    assert n("https://t.me/KOSMOS_Akkount_savdo") == "@KOSMOS_Akkount_savdo"
    assert n("t.me/kanal_nomi") == "@kanal_nomi"
    assert n("http://telegram.me/kanal_nomi/") == "@kanal_nomi"
    assert n("https://t.me/kanal_nomi?start=1") == "@kanal_nomi"
    assert n("@kanal_nomi") == "@kanal_nomi" and n("-100123") == "-100123"
    assert n("https://t.me/+AbCd") == "https://t.me/+AbCd"        # yopiq havola: o'zgarmaydi
    assert n("https://t.me/ab") == "https://t.me/ab"             # 5 belgidan qisqa: nom emas


def test_admin_can_paste_a_channel_link_in_the_command():
    st, s = setup_admin()
    fb = FakeBot()
    asyncio.run(bot.channel_add(FakeMsg(1), cmd("kanal_qosh", "https://t.me/KOSMOS_Akkount_savdo"), bot=fb, subs=s, admins={1}))
    assert fb.asked == ["@KOSMOS_Akkount_savdo"]
    assert s.channels[0].chat == "@KOSMOS_Akkount_savdo" and s.channels[0].url == "https://t.me/KOSMOS_Akkount_savdo"


def test_private_invite_link_in_command_explains_what_to_do():
    st, s = setup_admin()
    m = FakeMsg(1)
    asyncio.run(bot.channel_add(m, cmd("kanal_qosh", "https://t.me/+AbCdEf"), bot=FakeBot(), subs=s, admins={1}))
    assert "forward" in last(m) and s.channels == []


class TextMsg(FakeMsg):
    def __init__(self, uid, text):
        super().__init__(uid)
        self.text = text


def test_link_sent_as_plain_text_gets_a_ready_command_for_admin_only():
    st, s = setup_admin()
    m = TextMsg(1, "https://t.me/KOSMOS_Akkount_savdo")
    asyncio.run(bot.link_message(m, admins={1}, subs=s))
    assert "/kanal_qosh @KOSMOS_Akkount_savdo" in last(m)
    m = TextMsg(1, "mana https://t.me/+AbCdEf")
    asyncio.run(bot.link_message(m, admins={1}, subs=s))
    assert "forward" in last(m)
    m = TextMsg(99, "https://t.me/KOSMOS_Akkount_savdo")      # admin emas: oddiy javob
    asyncio.run(bot.link_message(m, admins={1}, subs=s))
    assert "/kanal_qosh" not in last(m) and "tugmani" in last(m)


def test_tekshir_shows_member_not_member_and_errors_to_admin_only():
    async def get(chat, uid):
        if chat == "@kanal_err":
            raise RuntimeError("Bad Request: member list is inaccessible")
        return {1: "creator", 2: "member"}.get(uid, "left")
    s = Subscriptions(parse_channels("@kanal_a,@kanal_err"), get)
    m = FakeMsg(1)
    asyncio.run(bot.check_user(m, cmd("tekshir", "99"), subs=s, admins={1}))
    t = last(m)
    assert "<code>99</code>" in t and "left" in t and "to'siladi" in t
    assert "XATO" in t and "member list is inaccessible" in t
    m = FakeMsg(1)
    asyncio.run(bot.check_user(m, cmd("tekshir", "2"), subs=s, admins={1}))
    assert "member" in last(m) and "o'tkaziladi" in last(m)
    m = FakeMsg(1)
    asyncio.run(bot.check_user(m, cmd("tekshir", None), subs=s, admins={1}))      # o'zi
    assert "<code>1</code>" in last(m) and "creator" in last(m)
    m = FakeMsg(5)
    asyncio.run(bot.check_user(m, cmd("tekshir", "2"), subs=s, admins={1}))
    assert "faqat admin" in last(m)
    m = FakeMsg(1)
    asyncio.run(bot.check_user(m, cmd("tekshir", "2"), subs=Subscriptions([], None), admins={1}))
    assert "o'chiq" in last(m)


def test_parse_start_variants():
    p = bot.parse_start
    assert p("src_ig_bio") == (None, "ig_bio", None)
    assert p("ref_5328735431") == (None, None, "5328735431")
    assert p("abcde") == ("ABCDE", None, None)
    assert p("ABCDE") == ("ABCDE", None, None)
    for junk in (None, "", "ab", "abcdef", "src_", "ref_abc", "src_a b"):
        assert p(junk) == (None, None, None), junk


def test_start_records_source_even_if_user_is_blocked_by_subscription():
    st = Store(":memory:")
    s = make_subs(set())                                   # hech kim obuna emas
    m = FakeMsg(77)
    asyncio.run(bot.start(m, cmd("start", "src_ig_reel2"), subs=s, store=st))
    assert st.source_stats() == [{"source": "ig_reel2", "users": 1, "played": 0}]
    assert "obuna" in last(m)


def test_start_with_referral_shows_bonus_and_remembers_referrer():
    st = Store(":memory:")
    m = FakeMsg(77)
    asyncio.run(bot.start(m, cmd("start", "ref_555"), subs=None, store=st))
    assert "bonus" in last(m) and str(WELCOME_COINS) in last(m)
    assert st.attribute("77", referrer="999") is False     # allaqachon yozilgan: birinchisi qoladi


def test_admin_panel_lists_sources():
    st, s = setup_admin()
    st.attribute("1", "ig_bio"); st.attribute("2", "ig_bio"); st.touch("1", "A")
    m = FakeMsg(1)
    asyncio.run(bot.admin_panel(m, subs=s, store=st, admins={1}))
    assert "ig_bio: 2 / 0" in last(m)


def test_privacy_command_and_user_data_deletion_by_admin_only():
    m = FakeMsg(9)
    asyncio.run(bot.privacy(m))
    assert "maxfiylik" in last(m) and "o'chirish" in last(m)
    st, s = setup_admin()
    st.touch("555", "Odam")
    m = FakeMsg(1)
    asyncio.run(bot.delete_user(m, cmd("ochir_foydalanuvchi", "555"), store=st, admins={1}))
    assert "o'chirildi" in last(m) and st.profile("555") == {}
    m = FakeMsg(1)
    asyncio.run(bot.delete_user(m, cmd("ochir_foydalanuvchi", "555"), store=st, admins={1}))
    assert "topilmadi" in last(m)
    m = FakeMsg(1)
    asyncio.run(bot.delete_user(m, cmd("ochir_foydalanuvchi", "abc"), store=st, admins={1}))
    assert "ID" in last(m)
    st.touch("777", "Boshqa")
    m = FakeMsg(5)
    asyncio.run(bot.delete_user(m, cmd("ochir_foydalanuvchi", "777"), store=st, admins={1}))
    assert "faqat admin" in last(m) and st.profile("777")
