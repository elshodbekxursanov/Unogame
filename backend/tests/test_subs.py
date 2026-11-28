import asyncio

import pytest

from uno.subs import Channel, Subscriptions, parse_channels


def run(coro):
    return asyncio.run(coro)


def test_parse_public_and_private_channels():
    a, b = parse_channels("@kanal_1, -1001234567890|https://t.me/+abc")
    assert a == Channel("@kanal_1", "https://t.me/kanal_1", "@kanal_1")
    assert b == Channel(-1001234567890, "https://t.me/+abc", "Kanal 2")
    assert parse_channels("") == [] and parse_channels(" , ") == []


@pytest.mark.parametrize("bad", ["kanal", "@", "@abc", "-100123", "-100123|http://t.me/x", "abc|https://t.me/x"])
def test_parse_rejects_bad_specs(bad):
    with pytest.raises(ValueError):
        parse_channels(bad)


class Fake:
    def __init__(self, members=(), fail=()):
        self.members, self.fail, self.calls = set(members), set(fail), 0

    async def __call__(self, chat, uid):
        self.calls += 1
        if chat in self.fail:
            raise RuntimeError("bot kanalda admin emas")
        return "member" if uid in self.members else "left"


def subs(fake, spec="@kanal_a,@kanal_b", **kw):
    return Subscriptions(parse_channels(spec), fake, **kw)


def test_disabled_without_channels_or_checker():
    assert not Subscriptions([], Fake()).enabled
    assert not subs(None).enabled
    assert run(Subscriptions([], Fake()).missing(1)) == []


def test_reports_only_channels_the_user_has_not_joined():
    class Half(Fake):
        async def __call__(self, chat, uid):
            return "administrator" if chat == "@kanal_a" else "left"
    miss = run(subs(Half()).missing(5))
    assert miss == [{"name": "@kanal_b", "url": "https://t.me/kanal_b"}]


def test_all_member_statuses_pass_and_left_kicked_fail():
    for status, ok in [("creator", True), ("administrator", True), ("member", True), ("left", False), ("kicked", False)]:
        async def get(chat, uid, st=status): return st
        assert (run(Subscriptions(parse_channels("@kanal_a"), get).missing(1)) == []) is ok


def test_positive_result_is_cached_negative_is_rechecked_and_fresh_bypasses():
    f = Fake(members={1}); s = subs(f, ttl=300, ttl_missing=0)
    assert run(s.missing(1)) == [] and f.calls == 2
    assert run(s.missing(1)) == [] and f.calls == 2          # keshdan
    assert run(s.missing(1, fresh=True)) == [] and f.calls == 4
    assert run(s.missing(2)) and run(s.missing(2)) and f.calls == 4 + 2 + 2   # obuna bo'lmagan: har safar qayta tekshiriladi


def test_negative_result_cached_briefly_to_stop_spam():
    f = Fake(); s = subs(f, spec="@kanal_a", ttl_missing=60)
    run(s.missing(9)); run(s.missing(9))
    assert f.calls == 1
    run(s.missing(9, fresh=True))
    assert f.calls == 2


def test_check_failure_does_not_lock_users_out():
    f = Fake(members={1}, fail={"@kanal_a"})       # @kanal_a ni tekshirib bo'lmaydi
    assert run(subs(f).missing(1)) == []     # @kanal_b ga a'zo, @kanal_a xato: o'tkazamiz
    assert run(subs(f).missing(2)) == [{"name": "@kanal_b", "url": "https://t.me/kanal_b"}]  # @kanal_b ga a'zo emas: to'sadi


from uno.store import Store  # noqa: E402
from uno.subs import format_channels, load_channels  # noqa: E402


def test_format_is_inverse_of_parse():
    spec = "@kanal_a,-1001234567890|https://t.me/+abc|Do'stlar kanali"
    chans = parse_channels(spec)
    assert chans[1].name == "Do'stlar kanali"
    assert parse_channels(format_channels(chans)) == chans
    assert format_channels(parse_channels("@kanal_a")) == "@kanal_a"
    odd = [Channel(-100777, "https://t.me/+x", "A, B | C")]
    assert parse_channels(format_channels(odd))[0].name == "A  B   C".replace("   ", "   ")  # vergul va | tozalanadi


def test_set_channels_persists_and_clears_cache_and_survives_restart():
    st = Store(":memory:")
    s = Subscriptions(parse_channels("@kanal_a"), Fake(members={1}), store=st)
    assert run(s.missing(1)) == [] and s.cache
    s.set_channels(parse_channels("@kanal_b"))
    assert not s.cache and [c.chat for c in s.channels] == ["@kanal_b"]
    assert st.get_setting("required_channels") == "@kanal_b"
    # qayta ishga tushganda bazadagi ro'yxat .env dagidan ustun
    assert [c.chat for c in load_channels(st, "@kanal_env")] == ["@kanal_b"]
    s.set_channels([])
    assert load_channels(st, "@kanal_env") == []          # admin hammasini o'chirgan: .env qaytib kelmaydi
    assert [c.chat for c in load_channels(Store(":memory:"), "@kanal_env")] == ["@kanal_env"]


def test_corrupt_saved_value_falls_back_to_env():
    st = Store(":memory:")
    st.set_setting("required_channels", "bu yaroqsiz")
    assert [c.chat for c in load_channels(st, "@kanal_env")] == ["@kanal_env"]
