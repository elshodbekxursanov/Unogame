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


def test_vs_bots_rewards_are_smaller_and_do_not_touch_rank_stats():
    s = make()
    r = s.record_game("a", ["a"], vs_bots=True)
    assert r["a"] == {"coins": 40, "xp": 60}
    s.record_game("bot-1", ["a"], vs_bots=True)  # bot yutdi
    a = s.profile("a")
    assert (a["bot_games"], a["bot_wins"]) == (2, 1)
    assert (a["games"], a["wins"], a["streak"], a["rank"]) == (0, 0, 0, 1)  # hamma 0 g'alabada: reytingga ta'sir yo'q
    assert a["coins"] == 40 + 10 and a["xp"] == 60 + 20
    assert s.top() == []  # reytingga botlar bilan o'yin kirmaydi


def test_leaving_a_bot_game_costs_nothing():
    s = make()
    r = s.record_game("bot-1", [], ["a"], vs_bots=True)
    assert r["a"] == {"coins": 0, "xp": 0}
    a = s.profile("a")
    assert a["games"] == 0 and a["bot_games"] == 0


def test_old_database_is_migrated_without_losing_data(tmp_path):
    import sqlite3
    path = str(tmp_path / "old.db")
    db = sqlite3.connect(path)  # eski sxema: bot ustunlari yo'q
    db.execute("""CREATE TABLE players(id TEXT PRIMARY KEY, name TEXT NOT NULL, photo TEXT,
        games INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0, streak INTEGER NOT NULL DEFAULT 0,
        best_streak INTEGER NOT NULL DEFAULT 0, coins INTEGER NOT NULL DEFAULT 0, xp INTEGER NOT NULL DEFAULT 0)""")
    db.execute("INSERT INTO players(id, name, games, wins, coins, xp) VALUES('u1', 'Eski', 7, 3, 250, 900)")
    db.commit(); db.close()
    s = Store(path)
    p = s.profile("u1")
    assert (p["games"], p["wins"], p["coins"], p["xp"]) == (7, 3, 250, 900)
    assert (p["bot_games"], p["bot_wins"]) == (0, 0)
    Store(path)  # ikkinchi marta ochilganda ham xatosiz


def test_backup_is_a_readable_copy_and_old_ones_are_pruned(tmp_path):
    from uno.store import prune_backups
    s = Store(str(tmp_path / "live.db"))
    s.touch("x", "Xon")
    s.record_game("x", ["x"])
    folder = tmp_path / "bk"
    for i in range(5):
        s.backup(str(folder / f"uno-2026010{i}-000000.db"))
        os_t = 1_700_000_000 + i
        import os; os.utime(folder / f"uno-2026010{i}-000000.db", (os_t, os_t))
    prune_backups(str(folder), keep=2)
    left = sorted(p.name for p in folder.glob("uno-*.db"))
    assert left == ["uno-20260103-000000.db", "uno-20260104-000000.db"]
    copy = Store(str(folder / left[-1]))
    assert copy.profile("x")["wins"] == 1
    assert not list(folder.glob("*.tmp"))


def test_settings_roundtrip_and_player_count():
    s = make()
    assert s.get_setting("x") is None
    s.set_setting("x", "1"); s.set_setting("x", "2")
    assert s.get_setting("x") == "2"
    s.set_setting("empty", "")
    assert s.get_setting("empty") == ""     # bo'sh qiymat ham saqlanadi (o'chirilgan degani)
    assert s.count_players() == 3
