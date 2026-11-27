from uno.store import Store


def make():
    s = Store(":memory:")
    for i in "abc":
        s.touch(i, f"User {i}")
    return s


def test_record_game_stats_and_rewards():
    s = make()
    r = s.record_game("a", ["a", "b", "c"])
    assert r["a"] == {"coins": 100, "xp": 120} and r["b"] == {"coins": 20, "xp": 40}
    a, b = s.profile("a"), s.profile("b")
    assert (a["games"], a["wins"], a["streak"], a["coins"]) == (1, 1, 1, 100)
    assert (b["games"], b["wins"], b["streak"], b["coins"]) == (1, 0, 0, 20)


def test_streak_and_best_streak():
    s = make()
    s.record_game("a", ["a", "b"]); s.record_game("a", ["a", "b"])
    assert s.profile("a")["streak"] == 2
    s.record_game("b", ["a", "b"])
    a = s.profile("a")
    assert a["streak"] == 0 and a["best_streak"] == 2


def test_left_players_get_no_reward_and_lose_streak():
    s = make()
    s.record_game("a", ["a", "b"])
    r = s.record_game("a", ["a"], ["b"])
    assert r["b"] == {"coins": 0, "xp": 0}
    b = s.profile("b")
    assert b["games"] == 2 and b["coins"] == 20


def test_level_and_rank():
    s = make()
    for _ in range(9):
        s.record_game("a", ["a"])  # 9 * 120 xp = 1080
    a = s.profile("a")
    assert a["level"] == 2 and a["xp_in"] == 80 and a["rank"] == 1
    assert s.profile("b")["rank"] == 2


def test_top_orders_by_wins_and_skips_unplayed():
    s = make()
    s.record_game("b", ["b", "c"]); s.record_game("b", ["b", "c"]); s.record_game("c", ["b", "c"])
    top = s.top()
    assert [r["id"] for r in top] == ["b", "c"]  # "a" o'ynamagan
    assert top[0]["wins"] == 2


def test_touch_keeps_photo_when_missing():
    s = Store(":memory:")
    s.touch("x", "Old", "http://p/1.jpg")
    s.touch("x", "New")
    p = s.profile("x")
    assert p["name"] == "New" and p["photo"] == "http://p/1.jpg"
