"""Haqiqiy serverga websocket orqali ulanib sinash."""
import asyncio
import json
import os
import socket
import threading

import pytest
import uvicorn
import websockets

os.environ["DEV"] = "1"
os.environ["DB_PATH"] = ":memory:"
import app as app_module
from uno.store import BOT_PLAY_COINS, BOT_WIN_COINS, REF_COINS, WELCOME_COINS  # noqa: E402
import uno.rooms as rooms_module  # noqa: E402
from uno.subs import Subscriptions, parse_channels  # noqa: E402

app_module.BOT_DELAY = (0.0, 0.01)  # testlarda botlar tez yuradi
app_module.RATE_LIMIT = (1000.0, 2000.0)  # tez o'ynaydigan testlar cheklovga tushmasin (cheklov alohida testda)


@pytest.fixture(scope="module")
def url():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    server = uvicorn.Server(uvicorn.Config(app_module.app, port=port, log_level="error"))
    t = threading.Thread(target=server.run, daemon=True); t.start()
    while not server.started:
        pass
    yield f"ws://127.0.0.1:{port}/ws"
    server.should_exit = True


async def send(ws, **m): await ws.send(json.dumps(m))
async def recv(ws, t=5): return json.loads(await asyncio.wait_for(ws.recv(), t))
def dev(i): return {"dev": {"id": i, "name": f"U{i}"}}


async def next_state(ws, t=5):
    while True:
        m = await recv(ws, t)
        if m["type"] == "state":
            return m


def test_full_flow(url):
    async def run():
        async with websockets.connect(url) as a, websockets.connect(url) as b:
            await send(a, **dev("f1")); await send(a, type="create")
            code = (await next_state(a))["code"]
            await send(b, **dev("f2")); await send(b, type="join", code=code)
            assert len((await next_state(b))["players"]) == 2
            await next_state(a)
            await send(a, type="start")
            sa, sb = await next_state(a), await next_state(b)
            assert len(sa["game"]["hand"]) == 7
            assert sa["game"]["hand"] != sb["game"]["hand"]
            other = b if sa["game"]["turn"] == "f1" else a
            await send(other, type="draw")
            assert (await recv(other))["type"] == "error"
    asyncio.run(run())


def test_bad_auth(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, initData="garbage")
            assert (await recv(a))["type"] == "error"
    asyncio.run(run())


async def drive(url, uid, log):
    """Oddiy bot: o'z navbatida birinchi mos kartani o'ynaydi, bo'lmasa karta oladi."""
    async with websockets.connect(url) as ws:
        await send(ws, **dev(uid)); await send(ws, type="quick")
        first = None
        while True:
            m = await recv(ws, 60)
            if m["type"] == "error":
                log["errors"].append(m["message"])
                continue
            if m["type"] != "state":
                continue
            if first is None and m["started"]:
                first = m
                log["rooms"].setdefault(m["code"], set()).add(uid)
            g = m.get("game")
            if not g:
                continue
            if g["winner"]:
                log["winners"].setdefault(m["code"], set()).add(g["winner"])
                return
            if g["turn"] != uid:
                continue
            ok = [i for i, p in enumerate(g["playable"]) if p]
            if ok:
                c = g["hand"][ok[0]]
                await send(ws, type="play", index=ok[0], color="R" if c["c"] == "W" else None, uno=True)
            elif g["drawn"] is not None:
                await send(ws, type="pass")
            else:
                await send(ws, type="draw")


def test_30_players_get_6_separate_rooms_of_5(url):
    async def run():
        log = {"rooms": {}, "winners": {}, "errors": []}
        await asyncio.wait_for(asyncio.gather(*[drive(url, f"q{i}", log) for i in range(30)]), 90)
        return log
    log = asyncio.run(run())
    assert len(log["rooms"]) == 6, log["rooms"]
    assert all(len(v) == 5 for v in log["rooms"].values())
    # hamma xona a'zolari bir xil g'olibni ko'rdi, xonalar aralashmadi
    assert all(len(v) == 1 for v in log["winners"].values()) and len(log["winners"]) == 6
    assert not log["errors"], log["errors"]
    # natija statistikaga yozildi: har kim 1 o'yin, 6 ta g'olib
    profiles = [app_module.store.profile(f"q{i}") for i in range(30)]
    assert all(p["games"] == 1 for p in profiles)
    assert sum(p["wins"] for p in profiles) == 6
    assert sum(p["coins"] for p in profiles) == 6 * 100 + 24 * 20
    # o'yin tugagach, chiqib ketganlar bilan xonalar tozalandi
    assert not set(log["rooms"]) & set(app_module.manager.rooms)
    assert not [p for p in app_module.manager.by_player if p.startswith("q")]


def test_disconnected_player_is_auto_played(url):
    app_module.DISCONNECT_SECONDS = 0.1
    app_module.AWAY_SECONDS = 0.1

    async def run():
        a = await websockets.connect(url); b = await websockets.connect(url)
        await send(a, **dev("d1")); await send(a, type="create")
        code = (await next_state(a))["code"]
        await send(b, **dev("d2")); await send(b, type="join", code=code)
        await next_state(a); await send(a, type="start")
        s = await next_state(b)
        # d1 uzilishi: agar uning navbati bo'lsa, o'rniga server yuradi
        await a.close()
        for _ in range(30):
            s = await next_state(b, 5)
            if s["game"]["turn"] == "d2":
                return s
        raise AssertionError("avto-yurish ishlamadi")
    s = asyncio.run(run())
    assert s["game"]["turn"] == "d2"
    app_module.DISCONNECT_SECONDS = 15
    app_module.AWAY_SECONDS = 2


def test_reconnect_resumes_game(url):
    async def run():
        a = await websockets.connect(url); b = await websockets.connect(url)
        await send(a, **dev("r1")); await send(a, type="create")
        code = (await next_state(a))["code"]
        await send(b, **dev("r2")); await send(b, type="join", code=code)
        await next_state(a); await send(a, type="start"); await next_state(a)
        await a.close()
        a2 = await websockets.connect(url)
        await send(a2, **dev("r1"))  # faqat ulandi, xona so'ramadi
        hello = await recv(a2)
        assert hello["type"] == "hello" and hello["in_room"] is True
        s = await next_state(a2)
        assert s["code"] == code and s["started"] and len(s["game"]["hand"]) >= 7
        await a2.close(); await b.close()
    asyncio.run(run())


def test_custom_room_listing_profile_and_rank(url):
    async def run():
        async with websockets.connect(url) as a, websockets.connect(url) as b:
            await send(a, **dev("c1")); assert (await recv(a))["type"] == "hello"
            await send(a, type="create", name="Do'stlar", size=2, listed=True)
            code = (await next_state(a))["code"]
            await send(b, **dev("c2")); await recv(b)
            await send(b, type="rooms")
            rooms = (await recv(b))["rooms"]
            mine = [r for r in rooms if r["code"] == code]
            assert mine and mine[0]["name"] == "Do'stlar" and mine[0]["count"] == 1 and mine[0]["size"] == 2
            await send(b, type="join", code=code)
            st = await next_state(b)
            assert st["name"] == "Do'stlar" and st["size"] == 2 and len(st["players"]) == 2
            # to'lgan xona ro'yxatdan chiqadi, uchinchi kishi kira olmaydi
            async with websockets.connect(url) as c:
                await send(c, **dev("c3")); await recv(c)
                await send(c, type="rooms")
                assert code not in [r["code"] for r in (await recv(c))["rooms"]]
                await send(c, type="join", code=code)
                assert (await recv(c))["message"] == "xona to'la"
            await send(b, type="profile")
            while (m := await recv(b))["type"] != "profile":
                pass
            assert m["profile"]["id"] == "c2" and m["profile"]["level"] == 1
            await send(b, type="rank")
            while (m := await recv(b))["type"] != "rank":
                pass
            assert isinstance(m["rows"], list) and m["me"]["id"] == "c2"
    asyncio.run(run())


def test_room_size_is_clamped(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("z1")); await recv(a)
            await send(a, type="create", name="", size=99)
            st = await next_state(a)
            assert st["size"] == 8 and st["name"] == "Uz1 xonasi"
    asyncio.run(run())


async def play_turn(ws, st, uid):
    """Navbat biznikida bo'lsa: mos karta o'ynaymiz, bo'lmasa olamiz / o'tkazamiz."""
    g = st["game"]
    ok = [i for i, p in enumerate(g["playable"]) if p]
    if ok:
        c = g["hand"][ok[0]]
        await send(ws, type="play", index=ok[0], color="R" if c["c"] == "W" else None, uno=True)
    elif g["drawn"] is not None:
        await send(ws, type="pass")
    else:
        await send(ws, type="draw")


def test_solo_game_vs_bots_runs_to_the_end_with_separate_stats(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("s1")); assert (await recv(a))["type"] == "hello"
            await send(a, type="solo", bots=3)
            st = await next_state(a)
            assert st["solo"] and st["started"] and len(st["players"]) == 4
            assert [p["bot"] for p in st["players"]].count(True) == 3
            assert all(p["name"] for p in st["players"])
            while not st["game"]["winner"]:
                if st["game"]["turn"] == "s1":
                    await play_turn(a, st, "s1")
                st = await next_state(a, 20)
            return st
    st = asyncio.run(run())
    assert st["reward"]["coins"] in (BOT_WIN_COINS, BOT_PLAY_COINS)
    p = app_module.store.profile("s1")
    assert (p["bot_games"], p["games"], p["wins"]) == (1, 0, 0)
    assert app_module.store.top() == [] or all(r["id"] != "s1" for r in app_module.store.top())


def test_leaving_a_solo_game_closes_the_room(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("s2")); await recv(a)
            await send(a, type="solo", bots=2)
            await next_state(a)
            assert any("s2" in r.order for r in app_module.manager.rooms.values())
            await send(a, type="leave")
            while (await recv(a))["type"] != "left":
                pass
            await asyncio.sleep(0.1)
    asyncio.run(run())
    assert not any("s2" in r.order for r in app_module.manager.rooms.values())
    assert "s2" not in app_module.manager.by_player


def test_host_can_add_bots_until_full_then_start(url):
    async def run():
        async with websockets.connect(url) as a, websockets.connect(url) as b:
            await send(a, **dev("h1")); await recv(a)
            await send(a, type="create", name="Botli", size=3)
            st = await next_state(a)
            assert st["canBots"] is True
            await send(a, type="addbot"); st = await next_state(a)
            await send(a, type="addbot"); st = await next_state(a)
            assert [p["bot"] for p in st["players"]] == [False, True, True]
            await send(a, type="addbot")
            assert (await recv(a))["message"] == "xona to'la"
            # boshqa o'yinchi bot qo'sha olmaydi va canBots ko'rmaydi
            await send(b, **dev("h2")); await recv(b)
            await send(b, type="join", code=st["code"])
            assert (await recv(b))["message"] == "xona to'la"
            await send(a, type="start")
            assert (await next_state(a))["started"] is True
    asyncio.run(run())


def test_stats_counts_online_players_and_games(url):
    async def run():
        async with websockets.connect(url) as a, websockets.connect(url) as b:
            await send(a, **dev("o1")); hello = await recv(a)
            assert hello["stats"]["online"] >= 1
            await send(b, **dev("o2")); await recv(b)
            await send(a, type="solo", bots=2); await next_state(a)
            await send(b, type="stats")
            m = await recv(b)
            assert m["type"] == "stats"
            s = m["stats"]
            assert s["online"] >= 2 and s["games"] >= 1 and s["playing"] >= 1 and "open_rooms" in s
    asyncio.run(run())


def test_online_counter_drops_after_disconnect(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("o3")); await recv(a)
            assert "o3" in app_module.online
        await asyncio.sleep(0.2)
    asyncio.run(run())
    assert "o3" not in app_module.online


def test_message_flood_is_rate_limited(url):
    app_module.RATE_LIMIT = (20.0, 40.0)   # haqiqiy qiymat

    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("f9")); await recv(a)
            for _ in range(200):
                await send(a, type="rooms")
            seen = set()
            for _ in range(200):
                try:
                    m = await recv(a, 2)
                except asyncio.TimeoutError:
                    break
                seen.add(m.get("message") or m["type"])
            return seen
    try:
        seen = asyncio.run(run())
    finally:
        app_module.RATE_LIMIT = (1000.0, 2000.0)
    assert "Juda tez, sekinroq" in seen


def test_garbage_messages_do_not_kill_the_connection(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("g1")); await recv(a)
            await a.send("bu json emas")
            assert (await recv(a))["message"] == "Noto'g'ri so'rov"
            await a.send(json.dumps({"type": "play"}))
            assert (await recv(a))["type"] == "error"
            await send(a, type="profile")
            assert (await recv(a))["type"] == "profile"  # ulanish tirik
    asyncio.run(run())


def test_bad_auth_reports_auth_code(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, initData="x")
            m = await recv(a)
            assert m["type"] == "error" and m["code"] == "auth"
    asyncio.run(run())


def test_room_limit_protects_the_server(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("l1")); await recv(a)
            old = rooms_module.MAX_ROOMS
            rooms_module.MAX_ROOMS = len(app_module.manager.rooms)
            try:
                await send(a, type="create", name="x", size=2)
                m = await recv(a)
            finally:
                rooms_module.MAX_ROOMS = old
            assert m["type"] == "error" and "band" in m["message"]
    asyncio.run(run())


def test_channel_subscription_gate_blocks_until_user_joins(url):
    members = set()

    async def fake_member(chat, uid):
        return "member" if uid in members else "left"

    old = app_module.subs
    app_module.subs = Subscriptions(parse_channels("@kanalim"), fake_member, ttl_missing=0)

    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("777001"))
            hello = await recv(a)
            assert hello["need_sub"] == [{"name": "@kanalim", "url": "https://t.me/kanalim"}]
            for t in ("create", "quick", "solo"):           # obuna bo'lmaguncha o'yinga kirib bo'lmaydi
                await send(a, type=t)
                m = await recv(a)
                assert m["type"] == "sub" and m["need_sub"], t
            await send(a, type="check_sub")
            assert (await recv(a))["need_sub"]              # hali obuna emas
            members.add(777001)                             # kanalga obuna bo'ldi
            await send(a, type="check_sub")
            m = await recv(a)
            assert m["type"] == "sub" and m["need_sub"] == []
            await send(a, type="solo", bots=2)
            assert (await next_state(a))["started"] is True  # endi o'ta oladi
            await send(a, type="leave")
    try:
        asyncio.run(run())
    finally:
        app_module.subs = old


def test_gate_is_off_by_default_and_for_non_telegram_ids(url):
    assert not app_module.subs.enabled

    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("dev-user"))
            assert (await recv(a))["need_sub"] == []
    asyncio.run(run())


def test_referral_bonus_paid_after_first_game_and_referrer_notified(url):
    sent = []

    class FakeTg:
        async def send_message(self, chat_id, text):
            sent.append((chat_id, text))

    app_module.store.touch("880001", "Taklif qiluvchi")
    app_module.store.attribute("880002", referrer="880001")
    old = app_module.tgbot
    app_module.tgbot = FakeTg()

    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("880002")); await recv(a)
            await send(a, type="solo", bots=1)
            st = await next_state(a)
            while not st["game"]["winner"]:
                if st["game"]["turn"] == "880002":
                    await play_turn(a, st, "880002")
                st = await next_state(a, 20)
            await asyncio.sleep(0.3)   # xabar yuborish vazifasi
            return st
    try:
        st = asyncio.run(run())
    finally:
        app_module.tgbot = old
    assert st["reward"]["bonus"] == WELCOME_COINS
    ref = app_module.store.profile("880001")
    assert ref["coins"] == REF_COINS and ref["referrals"] == 1
    assert sent and sent[0][0] == 880001 and f"+{REF_COINS}" in sent[0][1]


def test_stake_room_checks_and_charges(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("stk1")); await recv(a)
            await send(a, type="solo", bots=2, stake=400)                 # tanga yo'q
            m = await recv(a)
            assert m["type"] == "error" and "tanga" in m["message"]
            app_module.store.db.execute("UPDATE players SET coins=1000 WHERE id='stk1'"); app_module.store.db.commit()
            await send(a, type="solo", bots=2, stake=400)
            st = await next_state(a)
            assert st["stake"] == 400
            assert app_module.store.balance("stk1") == 600                # tikish yechildi
            await send(a, type="leave")
    asyncio.run(run())


def test_receipt_upload_from_app(url):
    import base64
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("rc1")); await recv(a)
            app_module.store.set_setting("pay_card", "5614681870613209")
            await send(a, type="receipt", image="data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"0" * 2000).decode())
            m = await recv(a)
            assert m["type"] == "error"                                   # paket tanlanmagan
            await send(a, type="topup", pack="p15"); m = await recv(a)
            assert m["type"] == "topup" and m["topup"]["status"] == "pending"
            await send(a, type="receipt", image="data:image/jpeg;base64," + base64.b64encode(b"hello").decode())
            assert (await recv(a))["type"] == "error"                     # rasm emas
            await send(a, type="receipt", image="data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff" + b"0" * 2000).decode())
            m = await recv(a)
            assert m["type"] == "topup" and m["sent"] and m["pending"][0]["receipt"] == "app"
    asyncio.run(run())


def test_tasks_spin_weekly_over_ws(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("tw1")); await recv(a)
            await send(a, type="tasks"); m = await recv(a)
            assert m["type"] == "tasks" and len(m["tasks"]) == 8
            await send(a, type="spin"); m = await recv(a)
            assert m["type"] == "spin" and m["result"]["coins"] > 0
            await send(a, type="spin"); m = await recv(a)
            assert m["type"] == "error"                                      # bugun tugadi
            await send(a, type="weekly"); m = await recv(a)
            assert m["type"] == "weekly" and "left" in m
    asyncio.run(run())


def test_adsgram_callback(url):
    from fastapi.testclient import TestClient
    old = (app_module.ADSGRAM_SECRET,)
    app_module.ADSGRAM_SECRET = "s3cret"
    try:
        app_module.store.touch("777", "Ad")
        c = TestClient(app_module.app)
        assert c.get("/adsgram/reward", params={"userid": "777", "secret": "bad"}).json() == {"ok": False}
        assert c.get("/adsgram/reward", params={"userid": "777", "secret": "s3cret"}).json() == {"ok": True}
        assert app_module.store.profile("777")["locked"] >= 25
    finally:
        app_module.ADSGRAM_SECRET = old[0]


def test_pushup_duel_flow(url):
    from uno import pushup

    async def run():
        async with websockets.connect(url) as a:
            await send(a, **dev("pu1"))
            while (await recv(a))["type"] != "hello":
                pass
            await send(a, type="pushup_done", reps=5)               # boshlanmagan duel
            assert (await recv(a))["type"] == "error"
            await send(a, type="pushup_start")
            m = await recv(a)
            assert m["kind"] == "start" and m["boss"]["reps"] == len(m["boss"]["times"])
            await send(a, type="pushup_done", reps=5)               # juda erta
            assert (await recv(a))["type"] == "error"
            await send(a, type="pushup_start")
            await recv(a)
            app_module.pushup_games["pu1"]["t0"] -= pushup.DURATION  # 30 soniya o'tdi deb olamiz
            await send(a, type="pushup_done", reps=99)
            r = await recv(a)
            assert r["kind"] == "result" and r["res"]["reps"] == pushup.MAX_REPS and r["res"]["result"] == "win"
            assert r["profile"]["coins"] == pushup.WIN_COINS
    asyncio.run(run())


def test_duel_1v1_with_stake(url):
    from uno import pushup
    from uno.duel import COUNTDOWN

    async def kinds(ws, kind, t=5):
        while True:
            m = await recv(ws, t)
            if m["type"] == "duel" and m["kind"] == kind:
                return m

    async def run():
        async with websockets.connect(url) as a, websockets.connect(url) as b:
            for ws, i in ((a, "da1"), (b, "db1")):
                await send(ws, **dev(i))
                while (await recv(ws))["type"] != "hello":
                    pass
            app_module.store.grant_coins("da1", 1000); app_module.store.grant_coins("db1", 1000)
            await send(a, type="duel_create", stake=100)
            code = (await kinds(a, "state"))["duel"]["code"]
            await send(b, type="join", code=code)                     # taklif havolasi: oddiy «join»
            assert len((await kinds(b, "state"))["duel"]["players"]) == 2
            await send(a, type="duel_ready"); await send(b, type="duel_ready")
            run_state = await kinds(a, "state")
            while run_state["duel"]["state"] != "run":
                run_state = await kinds(a, "state")
            assert app_module.store.balance("da1") == 900
            d = app_module.duels.duels[code]
            d.t0 -= 10                                                 # 10 soniya o'tdi deb olamiz
            await send(a, type="duel_rep", n=3)
            assert (await kinds(b, "rep"))["n"] == 3
            await send(a, type="duel_rep", n=500)                      # haddan tashqari: rad etiladi
            d.t0 -= pushup.DURATION
            await send(a, type="duel_done", n=12); await send(b, type="duel_done", n=5)
            ra, rb = (await kinds(a, "result"))["res"], (await kinds(b, "result"))["res"]
            assert ra["result"] == "win" and rb["result"] == "lose" and ra["payout"] == 200
            assert app_module.store.balance("da1") == 1100 and app_module.store.balance("db1") == 900
    asyncio.run(run())

def test_quick_match_with_stake_separate_pools():
    from uno.rooms import RoomManager
    from uno.engine import GameError
    import pytest

    class Wallet:
        def __init__(self): self.coins = {}; self.charged = []
        def balance(self, p): return self.coins.get(p, 0)
        def charge_stake(self, p, a): self.coins[p] -= a; self.charged.append((p, a))

    m = RoomManager(); w = Wallet(); m.wallet = w
    for i in range(5): w.coins[f"u{i}"] = 1000
    w.coins["poor"] = 50
    with pytest.raises(GameError):
        m.quick({"id": "poor", "name": "P"}, 400)                     # tanga yetmaydi
    free = m.quick({"id": "u0", "name": "A"}, 0)
    paid = m.quick({"id": "u1", "name": "B"}, 400)
    assert free is not paid and paid.stake == 400 and free.stake == 0   # tikish miqdori bo'yicha alohida xonalar
    for i in (2, 3, 4):
        r = m.quick({"id": f"u{i}", "name": "X"}, 400)
    assert r is paid
    for i in range(5): w.coins.setdefault(f"u{i}", 1000)
    # 5 kishi bo'lgunga qadar kimdir tikish uchun tanga yetmaydigan bo'lib qolgan holat
    m2 = RoomManager(); w2 = Wallet(); m2.wallet = w2
    for i in range(5): w2.coins[f"v{i}"] = 1000
    for i in range(4): m2.quick({"id": f"v{i}", "name": "X"}, 400)
    w2.coins["v0"] = 0                                               # v0 tangasi tugadi
    room = m2.quick({"id": "v4", "name": "X"}, 400)
    assert room.game is None and "v0" not in room.order and len(room.order) == 4   # boshlanmadi, v0 chiqarildi


def test_ranked_only_for_friends_rooms_without_bots():
    from uno.rooms import RoomManager
    m = RoomManager()
    r = m.create({"id": "a", "name": "A"}, "x", 4, False)
    m.join(r.code, {"id": "b", "name": "B"})
    m.join(r.code, {"id": "c", "name": "C"})
    m.start(r, "a")
    assert r.game.ranked is True                                   # do'stlar xonasi: bir nechta o'rin
    r2 = m.create({"id": "d", "name": "D"}, "y", 4, False)
    m.join(r2.code, {"id": "e", "name": "E"})
    m.add_bot(r2, "d")
    m.start(r2, "d")
    assert r2.game.ranked is False                                 # botli xona: bitta g'olib
    s = m.solo({"id": "f", "name": "F"}, 2)
    assert s.game.ranked is False
    q = m.quick({"id": "g", "name": "G"}, 0); m.quick({"id": "h", "name": "H"}, 0)
    m.start(q, "g")
    assert q.game.ranked is False                                  # onlayn: bitta g'olib
