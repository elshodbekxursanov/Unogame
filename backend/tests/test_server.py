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
async def recv(ws): return json.loads(await asyncio.wait_for(ws.recv(), 3))
def dev(i): return {"dev": {"id": i, "name": f"U{i}"}}


def test_full_flow(url):
    async def run():
        async with websockets.connect(url) as a, websockets.connect(url) as b:
            await send(a, **dev(1)); await send(a, type="create")
            code = (await recv(a))["code"]
            await send(b, **dev(2)); await send(b, type="join", code=code)
            assert len((await recv(b))["players"]) == 2
            await recv(a)
            await send(a, type="start")
            sa, sb = await recv(a), await recv(b)
            assert len(sa["game"]["hand"]) == 7
            assert sa["game"]["hand"] != sb["game"]["hand"]
            other = b if sa["game"]["turn"] == "1" else a
            await send(other, type="draw")
            assert (await recv(other))["type"] == "error"
    asyncio.run(run())


def test_bad_auth(url):
    async def run():
        async with websockets.connect(url) as a:
            await send(a, initData="garbage")
            assert (await recv(a))["type"] == "error"
    asyncio.run(run())
