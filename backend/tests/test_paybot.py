import asyncio
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault("WEBAPP_URL", "https://uno.example.com")
import paybot  # noqa: E402
from uno import store as sm  # noqa: E402


class FakeBot:
    def __init__(self):
        self.sent, self.deleted = [], []
        self._id = 100

    async def _send(self, kind, chat, *a, **kw):
        self._id += 1
        self.sent.append((kind, chat, a, kw))
        return types.SimpleNamespace(message_id=self._id)

    async def send_message(self, chat, text, **kw): return await self._send("msg", chat, text, **kw)
    async def send_photo(self, chat, photo, **kw): return await self._send("photo", chat, photo, **kw)
    async def send_document(self, chat, doc, **kw): return await self._send("doc", chat, doc, **kw)
    async def delete_message(self, chat, mid): self.deleted.append((chat, mid))

    async def download(self, fid, destination):
        destination.write(b"IMG")


def setup():
    st = sm.Store(":memory:")
    st.touch("7", "Ali"); st.set_wd_free("7", True)
    st.db.execute("UPDATE players SET coins=? WHERE id='7'", (sm.WITHDRAW_MIN_COINS * 3,)); st.db.commit()
    pay, main = FakeBot(), FakeBot()
    paybot.S.update(bot=pay, main=main, store=st, admins=frozenset({1}), awaiting={})
    return st, pay, main


def test_admin_filter():
    from aiogram import F
    f = F.from_user.id.func(paybot.is_admin)
    paybot.S["admins"] = frozenset({1})
    assert f.resolve(types.SimpleNamespace(from_user=types.SimpleNamespace(id=1))) is True
    assert f.resolve(types.SimpleNamespace(from_user=types.SimpleNamespace(id=2))) is False


def test_request_notification_hours_decide_and_receipt():
    st, pay, main = setup()
    w = st.request_withdrawal("7", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")
    asyncio.run(paybot.notify_withdrawal(w, "Ali"))
    assert pay.sent and "#" in pay.sent[0][2][0] and pay.sent[0][1] == 1
    asyncio.run(paybot.send_hours(1, st.day_str()))
    assert "so'rovlari" in pay.sent[-1][2][0]

    class CB:  # callback_query o'rnini bosuvchi
        def __init__(self, data):
            self.data, self.from_user = data, types.SimpleNamespace(id=1)
            self.message = types.SimpleNamespace(chat=types.SimpleNamespace(id=1), html_text="x", edit_text=self.edit)
            self.answered = None

        async def edit(self, *a, **k): pass
        async def answer(self, text="", **k): self.answered = text

    asyncio.run(paybot.wd_decide(CB(f"wd:ok:{w['id']}")))
    assert st.get_withdrawal(w["id"])["status"] == "paid"
    assert any("to'landi" in str(x[2]) or "выплачено" in str(x[2]) for x in main.sent)       # foydalanuvchiga xabar ketdi
    assert st.ledger_summary(st.day_str())["out"] == w["som"]                                # chiqim bazaga yozildi

    asyncio.run(paybot.ask_receipt(CB(f"rc:{w['id']}")))
    assert paybot.S["awaiting"][1]["uid"] == "7"
    msg = types.SimpleNamespace(from_user=types.SimpleNamespace(id=1), chat=types.SimpleNamespace(id=1),
                                photo=[types.SimpleNamespace(file_id="F")], document=None)
    asyncio.run(paybot.got_file(msg))
    assert main.sent[-1][0] == "photo" and main.sent[-1][1] == 7                              # chek foydalanuvchiga ketdi
    assert 1 not in paybot.S["awaiting"]


def test_cleanup_deletes_old_messages():
    st, pay, _ = setup()
    st.remember_msg(1, 11, now=1); st.remember_msg(1, 12, now=2_000_000_000)
    n = asyncio.run(paybot.cleanup())
    assert n == 1 and pay.deleted == [(1, 11)] and st.old_msgs(10 ** 10) == [(1, 12)]


def test_admin_commands_in_paybot():
    st, pay, _ = setup()
    st.touch("9", "Vali")

    def M(text):
        return types.SimpleNamespace(chat=types.SimpleNamespace(id=1), from_user=types.SimpleNamespace(id=1)), types.SimpleNamespace(args=text, command=text and None)

    msg, cmd = M("9 500")
    asyncio.run(paybot.grant(msg, cmd))
    assert st.balance("9") == 500
    msg, cmd = M("5614681870613209 Dilnavoz Jurayeva")
    asyncio.run(paybot.set_card(msg, cmd))
    assert st.get_setting("pay_card") == "5614681870613209" and st.get_setting("pay_owner") == "Dilnavoz Jurayeva"
    msg, cmd = M("9"); cmd.command = "ruxsat"
    asyncio.run(paybot.wd_allow(msg, cmd))
    assert st.profile("9")["wd_free"] == 1


def test_take_coins_command():
    st, pay, _ = setup()
    st.touch("9", "Vali"); st.grant_coins("9", 300)
    msg = types.SimpleNamespace(chat=types.SimpleNamespace(id=1), from_user=types.SimpleNamespace(id=1))
    asyncio.run(paybot.take(msg, types.SimpleNamespace(args="9 200", command="tanga_ol")))
    assert st.balance("9") == 100
    asyncio.run(paybot.take(msg, types.SimpleNamespace(args="9 5000", command="tanga_ol")))
    assert st.balance("9") == 0                                       # manfiyga tushmaydi


def test_support_flow():
    st, pay, main = setup()
    st.touch("9", "Vali")
    msg = types.SimpleNamespace(chat=types.SimpleNamespace(id=1), from_user=types.SimpleNamespace(id=1))
    asyncio.run(paybot.set_support(msg, types.SimpleNamespace(args="@mening_akkaunt", command="aloqa")))
    assert st.get_setting("support") == "mening_akkaunt"
    asyncio.run(paybot.notify_support("9", "Vali", "tanga kelmadi"))
    assert "tanga kelmadi" in pay.sent[-1][2][0] and "/javob 9" in pay.sent[-1][2][0]
    asyncio.run(paybot.reply_user(msg, types.SimpleNamespace(args="9 Tekshiryapman", command="javob")))
    assert main.sent[-1][1] == 9 and "Tekshiryapman" in main.sent[-1][2][0]


def test_set_balance_command():
    st, pay, _ = setup()
    st.touch("9", "Vali"); st.grant_coins("9", 1_000_000_000)
    msg = types.SimpleNamespace(chat=types.SimpleNamespace(id=1), from_user=types.SimpleNamespace(id=1))
    asyncio.run(paybot.set_balance(msg, types.SimpleNamespace(args="9 250", command="tanga_qoy")))
    assert st.balance("9") == 250


def test_users_list_and_search():
    st, pay, _ = setup()
    for i in range(20):
        st.touch(f"1000{i:02d}", f"Foydalanuvchi{i}")
    st.touch("555", "Aziz"); st.grant_coins("555", 700)
    asyncio.run(paybot.send_users(1, "coins", 0))
    text = pay.sent[-1][2][0]
    assert "Foydalanuvchilar: 22" in text and "<code>555</code>" in text and "1/2-sahifa" in text     # tanga bo'yicha tartib: Aziz birinchi
    asyncio.run(paybot.send_users(1, "new", 1))
    assert "2/2-sahifa" in pay.sent[-1][2][0]
    assert [u["id"] for u in st.search_players("aziz")] == ["555"] and [u["id"] for u in st.search_players("555")] == ["555"]
