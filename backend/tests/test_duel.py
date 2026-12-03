import pytest
from uno import pushup
from uno.duel import DuelManager
from uno.engine import GameError
from uno.store import Store


def setup():
    s = Store(":memory:")
    for i in "ab":
        s.touch(i, i); s.grant_coins(i, 1000)
    return s, DuelManager(s)


def u(i): return {"id": i, "name": i, "photo": None}


def test_quick_matches_same_stake_only():
    s, m = setup()
    d1 = m.quick(u("a"), 100)
    assert m.quick(u("b"), 400).code != d1.code          # boshqa tikish: yangi xona
    s.touch("c", "c"); s.grant_coins("c", 1000)
    assert m.quick(u("c"), 100).code == d1.code and len(d1.players) == 2


def test_draw_refunds_and_stake_charged_on_ready():
    s, m = setup()
    d = m.create(u("a"), 100); m.join(d.code, u("b"))
    m.set_ready("a")
    assert s.balance("a") == 1000                         # hali yechilmagan: ikkinchisi tayyor emas
    m.set_ready("b")
    assert s.balance("a") == 900 and s.balance("b") == 900 and d.state == "run"
    res = m.finish(d)                                     # ikkalasi 0: durang
    assert res["a"]["result"] == "draw" and s.balance("a") == 1000 and s.balance("b") == 1000


def test_cannot_afford_and_overtake_and_early_done():
    s, m = setup()
    with pytest.raises(GameError):
        m.create(u("a"), 2000 * 5)
    s.touch("z", "z")
    with pytest.raises(GameError, match="tanga yetmaydi"):
        m.create(u("z"), 100)
    d = m.create(u("a")); m.join(d.code, u("b")); m.set_ready("a"); m.set_ready("b")
    assert not m.rep("a", 5)                              # hali boshlanmadi
    with pytest.raises(GameError):
        m.done("a", 5)
    d.t0 -= 5
    assert m.rep("a", 3) and not m.rep("a", 3) and not m.rep("a", 60)
    with pytest.raises(GameError, match="allaqachon"):
        s.touch("c", "c"); m.join(d.code, u("c"))


def test_leave_before_start_cancels():
    s, m = setup()
    d = m.create(u("a")); m.join(d.code, u("b"))
    assert m.leave("b")[1] is False and len(d.players) == 1
    assert m.leave("a")[1] is True and d.code not in m.duels
