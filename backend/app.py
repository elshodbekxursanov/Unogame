import asyncio
import contextlib
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from uno.auth import validate_init_data
from uno.engine import GameError
from uno.rooms import RoomManager
from uno.store import Store

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DEV = os.getenv("DEV") == "1"  # Telegramsiz brauzerda sinash uchun
TURN_SECONDS = float(os.getenv("TURN_SECONDS", "40"))    # bitta yurish uchun vaqt
AWAY_SECONDS = float(os.getenv("AWAY_SECONDS", "2"))     # chiqib ketgan o'yinchi o'rniga avto-yurish
GRACE_SECONDS = float(os.getenv("GRACE_SECONDS", "120")) # hamma uzilsa, xonani shuncha kutib turadi
manager = RoomManager()
store = Store()


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    task = None
    if BOT_TOKEN:
        from bot import run_bot
        task = asyncio.create_task(run_bot(BOT_TOKEN))
    yield
    if task:
        task.cancel()


app = FastAPI(lifespan=lifespan)


async def broadcast(room):
    for pid, ws in list(room.sockets.items()):
        with contextlib.suppress(Exception):
            await ws.send_json({"type": "state", **room.snapshot(pid)})


def schedule(room):
    """Yurish taymerini qayta o'rnatadi (avto-yurish uchun)."""
    if room.task:
        room.task.cancel()
        room.task = None
    g = room.game
    if room.code not in manager.rooms or not g or g.winner:
        room.deadline = room.turn_total = 0
        return
    if not room.sockets:
        delay, room.deadline = GRACE_SECONDS, 0
    else:
        pid = g.current
        present = pid in room.sockets and pid not in room.away
        delay = TURN_SECONDS if present else AWAY_SECONDS
        room.turn_total, room.deadline = delay, time.time() + delay
    room.task = asyncio.create_task(_watch(room, delay))


async def _watch(room, delay):
    try:
        await asyncio.sleep(delay)
    except asyncio.CancelledError:
        return
    room.task = None
    g = room.game
    if room.code not in manager.rooms or not g or g.winner:
        return
    if not room.sockets:
        manager.destroy(room)
        return
    pid = g.current
    if pid in room.sockets:
        room.away.add(pid)  # vaqtida yurmadi: qaytguncha tez avto-yurish
    with contextlib.suppress(GameError):
        g.auto_move(pid)
    await flush(room)


def finish(room):
    """O'yin tugaganda natijani bir marta statistikaga yozadi."""
    g = room.game
    if not g or not g.winner or room.recorded:
        return
    room.recorded = True
    away = [p for p in g.players if p in room.away and p != g.winner]
    players = [p for p in g.players if p not in away]
    room.rewards = store.record_game(g.winner, players, away)


async def flush(room=None):
    """Holati o'zgargan xonalarga yangilanishni yuboradi va taymerlarni o'rnatadi."""
    rooms = manager.drain()
    if room is not None and room.code in manager.rooms and room not in rooms:
        rooms.append(room)
    for r in rooms:
        finish(r)
        await broadcast(r)
        schedule(r)


async def attach(room, pid, ws):
    old = room.sockets.get(pid)
    room.sockets[pid] = ws
    room.away.discard(pid)
    if old is not None and old is not ws:
        with contextlib.suppress(Exception):
            await old.close()


async def authenticate(msg: dict) -> dict | None:
    if DEV and msg.get("dev"):
        return {"id": str(msg["dev"]["id"]), "name": str(msg["dev"]["name"])[:24], "photo": None}
    return validate_init_data(msg.get("initData", ""), BOT_TOKEN)


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    room = None
    user = None
    try:
        user = await authenticate(json.loads(await ws.receive_text()))
        if not user:
            await ws.send_json({"type": "error", "message": "autentifikatsiya xatosi"})
            return await ws.close()
        pid = user["id"]
        store.touch(pid, user["name"], user.get("photo"))
        await ws.send_json({"type": "hello", "profile": store.profile(pid)})
        room = manager.current(pid)  # sahifa qayta ochilsa, o'yinga qaytadi
        if room:
            await attach(room, pid, ws)
            await flush(room)
        while True:
            msg = json.loads(await ws.receive_text())
            t = msg.get("type")
            try:
                if t in ("create", "join", "quick"):
                    if t == "create":
                        room = manager.create(user, str(msg.get("name", "")), int(msg.get("size", 4)), bool(msg.get("listed")))
                    elif t == "join":
                        room = manager.join(str(msg["code"]), user)
                    else:
                        room = manager.quick(user)
                    await attach(room, pid, ws)
                elif t == "leave":
                    if room:
                        manager.leave_room(room, pid)
                        room = None
                    await ws.send_json({"type": "left"})
                elif t == "rooms":
                    await ws.send_json({"type": "rooms", "rooms": manager.listing()})
                    continue
                elif t == "profile":
                    await ws.send_json({"type": "profile", "profile": store.profile(pid)})
                    continue
                elif t == "rank":
                    await ws.send_json({"type": "rank", "rows": store.top(10), "me": store.profile(pid)})
                    continue
                elif room is None:
                    raise GameError("avval xonaga kiring")
                elif t == "start":
                    manager.start(room, pid)
                elif t == "rematch":
                    manager.rematch(room, pid)
                elif t in ("play", "draw", "pass", "uno", "catch"):
                    g = room.game
                    if not g:
                        raise GameError("o'yin boshlanmagan")
                    if t == "play":
                        g.play(pid, int(msg["index"]), msg.get("color"), bool(msg.get("uno")))
                    elif t == "draw":
                        g.draw(pid)
                    elif t == "pass":
                        g.pass_turn(pid)
                    elif t == "uno":
                        g.say_uno(pid)
                    else:
                        g.catch(pid)
                    if t in ("play", "draw", "pass"):
                        room.away.discard(pid)
                else:
                    raise GameError("noma'lum buyruq")
                await flush(room)
            except (GameError, KeyError, AttributeError, ValueError, TypeError) as e:
                await ws.send_json({"type": "error", "message": str(e)})
    except WebSocketDisconnect:
        pass
    finally:
        if user and room and room.sockets.get(user["id"]) is ws:
            manager.disconnect(room, user["id"])
            await flush()


dist = Path(__file__).parent.parent / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="web")
