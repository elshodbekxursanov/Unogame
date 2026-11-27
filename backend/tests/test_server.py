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
import app as app_module  # noqa: E402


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
            assert st["size"] == 6 and st["name"] == "Uz1 xonasi"
    asyncio.run(run())
