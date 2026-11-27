import asyncio
import contextlib
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from uno.auth import validate_init_data
from uno.engine import GameError
from uno.rooms import RoomManager

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DEV = os.getenv("DEV") == "1"  # Telegramsiz brauzerda sinash uchun
manager = RoomManager()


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


async def authenticate(msg: dict) -> dict | None:
    if DEV and msg.get("dev"):
        return {"id": str(msg["dev"]["id"]), "name": msg["dev"]["name"]}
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
        while True:
            msg = json.loads(await ws.receive_text())
            t = msg.get("type")
            try:
                if t == "create":
                    room = manager.create(pid, user["name"])
                elif t == "join":
                    room = manager.join(msg["code"], pid, user["name"])
                elif room is None:
                    raise GameError("avval xonaga kiring")
                elif t == "start":
                    manager.start(room, pid)
                elif t == "rematch":
                    manager.rematch(room, pid)
                elif t == "play":
                    room.game.play(pid, int(msg["index"]), msg.get("color"), bool(msg.get("uno")))
                elif t == "draw":
                    room.game.draw(pid)
                elif t == "pass":
                    room.game.pass_turn(pid)
                else:
                    raise GameError("noma'lum buyruq")
                if t in ("create", "join"):
                    old = room.sockets.get(pid)
                    room.sockets[pid] = ws
                    if old and old is not ws:
                        with contextlib.suppress(Exception):
                            await old.close()
                await broadcast(room)
            except (GameError, KeyError, AttributeError, ValueError) as e:
                await ws.send_json({"type": "error", "message": str(e)})
    except WebSocketDisconnect:
        pass
    finally:
        if room and user and room.sockets.get(user["id"]) is ws:
            manager.leave(room, user["id"])
            await broadcast(room)


dist = Path(__file__).parent.parent / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="web")
