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


def test_exercises_caps_weekly_and_tasks():
    import random
    s, m = setup()
    for ex, e in pushup.EXERCISES.items():
        b = pushup.make_boss(1300, random.Random(2), ex)
        assert 6 <= b["reps"] <= e["max"] - 20
    boss = {"name": "B", "elo": 1300, "reps": 10, "times": []}
    r = s.pushup_finish("a", 999, boss, ex="jack")
    assert r["reps"] == pushup.EXERCISES["jack"]["max"]
    s.pushup_finish("a", 30, boss, ex="squat")
    info = s.pushup_info("a")
    assert info["bests"]["jack"] == 110 and info["bests"]["squat"] == 30 and info["bests"]["pushup"] == 0
    wk = s.pushup_weekly()
    assert wk[0]["id"] == "a" and wk[0]["reps"] == 140 and wk[0]["duels"] == 2
    tasks = {t["key"]: t for t in s.tasks_today("a")}
    assert tasks["fit3"]["n"] == 2 and tasks["fitwin"]["n"] == 1
    with pytest.raises(ValueError):
        pushup.ex_ok("burpee")


def test_listed_rooms_and_exercise_matching():
    s, m = setup()
    d = m.create(u("a"), 0, False, lambda c: False, "squat", True)
    assert [x["code"] for x in m.listing()] == [d.code] and m.listing()[0]["ex"] == "squat"
    s.touch("c", "c"); s.grant_coins("c", 1000)
    assert m.quick(u("c"), 0, ex="jack").code != m.quick(u("b"), 0, ex="squat").code   # boshqa mashq: boshqa xona
    m.join(d.code, u("b"))
    assert m.listing() == [] or all(x["code"] != d.code for x in m.listing())          # to'lgan xona ro'yxatdan ketadi


def test_fit_shop_items_and_weekly_tournament_prizes():
    from uno import shop
    s, m = setup()
    s.touch("c", "c"); s.touch("d", "d")
    assert "skel" not in shop.CATS and "skel" in shop.FIT_CATS and shop.DEFAULTS["skel"] == "skel_mint"
    s.buy("a", "skel_orange"); s.equip("a", "skel_orange")
    assert s.profile("a")["equip"]["skel"] == "skel_orange" and s.profile("a")["equip"]["lgskin"] == "lg_std"
    boss = {"name": "B", "elo": 1300, "reps": 1, "times": []}
    t0 = 1_800_000_000
    for pid, reps in (("a", 30), ("b", 20), ("c", 10), ("d", 5)):
        for _ in range(pushup.MIN_DUELS):
            s.pushup_finish(pid, reps, boss, now=t0)
    s.pushup_finish("c", 5, boss, now=t0)
    assert s.finalize_fit_weeks(now=t0) == []                       # hafta tugamagan
    later = t0 + 8 * 86400
    before = s.balance("a")
    given = s.finalize_fit_weeks(now=later)
    assert [(g["place"], g["user_id"], g["coins"]) for g in given] == [(1, "a", pushup.PRIZES[0]), (2, "b", pushup.PRIZES[1]), (3, "c", pushup.PRIZES[2])]
    assert s.balance("a") == before + pushup.PRIZES[0] and s.finalize_fit_weeks(now=later) == []   # ikkinchi marta bermaydi
    assert [r["user_id"] for r in [{"user_id": x["id"]} for x in s.fit_last_prizes()["rows"]]] == ["a", "b", "c"]


def test_tournament_counts_only_limited_duels_per_day():
    s, m = setup()
    boss = {"name": "B", "elo": 1300, "reps": 1, "times": []}
    for _ in range(pushup.COUNTED_PER_DAY + 5):
        s.pushup_finish("a", 10, boss, now=1_800_000_000)
    w = s.pushup_weekly(now=1_800_000_000)[0]
    assert w["duels"] == pushup.COUNTED_PER_DAY and w["reps"] == 10 * pushup.COUNTED_PER_DAY
