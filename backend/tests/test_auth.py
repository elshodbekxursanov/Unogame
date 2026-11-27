import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

from uno.auth import validate_init_data

TOKEN = "123456:TEST-TOKEN"


def sign(fields: dict, token=TOKEN) -> str:
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    return urlencode({**fields, "hash": hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()})


def fields(**kw):
    user = {"id": 42, "first_name": "Elshod", "photo_url": "https://t.me/i/userpic/320/x.jpg"}
    return {"auth_date": str(int(time.time())), "user": json.dumps(user), **kw}


def test_valid_init_data():
    u = validate_init_data(sign(fields()), TOKEN)
    assert u == {"id": "42", "name": "Elshod", "photo": "https://t.me/i/userpic/320/x.jpg"}


def test_wrong_token_or_tampered_rejected():
    assert validate_init_data(sign(fields(), "999:OTHER"), TOKEN) is None
    good = sign(fields())
    assert validate_init_data(good.replace("Elshod", "Hacker"), TOKEN) is None
    assert validate_init_data("", TOKEN) is None


def test_expired_rejected():
    old = fields(auth_date=str(int(time.time()) - 200000))
    assert validate_init_data(sign(old), TOKEN) is None
