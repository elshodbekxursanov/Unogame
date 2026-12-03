import hashlib
import hmac
import json
import os
import time
from urllib.parse import urlencode

os.environ["WEBAPP_URL"] = "https://uno.example.com"
import pushbot  # noqa: E402
from uno.auth import validate_init_data  # noqa: E402


def test_keyboard_opens_pushup_only():
    assert pushbot.kb("uz").inline_keyboard[0][0].web_app.url == "https://uno.example.com/?pushup=1&only=1"


def test_texts_cover_all_languages():
    for key in pushbot.TX:
        assert set(pushbot.TX[key]) == {"uz", "ru", "en"}


def test_initdata_signed_by_push_bot_token_is_accepted_via_authenticate(monkeypatch):
    os.environ["DEV"] = "1"; os.environ["DB_PATH"] = ":memory:"
    import asyncio
    import app as app_module
    monkeypatch.setattr(app_module, "BOT_TOKEN", "111:main")
    monkeypatch.setattr(app_module, "PUSH_BOT_TOKEN", "222:push")
    def sign(token):
        d = {"auth_date": str(int(time.time())), "user": json.dumps({"id": 5, "first_name": "Ali"})}
        chk = "\n".join(f"{k}={v}" for k, v in sorted(d.items()))
        d["hash"] = hmac.new(hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest(), chk.encode(), hashlib.sha256).hexdigest()
        return urlencode(d)
    for tok in ("111:main", "222:push"):
        assert asyncio.run(app_module.authenticate({"initData": sign(tok)}))["id"] == "5"
    assert asyncio.run(app_module.authenticate({"initData": sign("333:other")})) is None
