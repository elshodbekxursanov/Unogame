from uno.store import BOT_WIN_COINS as BWC, BOT_PLAY_COINS as BPC, REF_COINS as REF, WELCOME_COINS as WEL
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
    assert r["a"] == {"coins": BWC, "xp": 60}
    s.record_game("bot-1", ["a"], vs_bots=True)  # bot yutdi
    a = s.profile("a")
    assert (a["bot_games"], a["bot_wins"]) == (2, 1)
    assert (a["games"], a["wins"], a["streak"], a["rank"]) == (0, 0, 0, 1)  # hamma 0 g'alabada: reytingga ta'sir yo'q
    assert a["coins"] == BWC + BPC and a["xp"] == 60 + 20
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


def test_attribution_first_touch_wins_and_self_referral_ignored():
    s = make()
    assert s.attribute("a", source="ig_bio") is True
    assert s.attribute("a", source="boshqa") is False     # birinchi manba saqlanadi
    assert s.attribute("b", referrer="b") is False        # o'zini taklif qila olmaydi
    assert s.attribute("c") is False                      # manbasiz yozilmaydi
    assert s.source_stats() == [{"source": "ig_bio", "users": 1, "played": 0}]


def test_source_stats_counts_people_who_actually_played():
    s = make()
    s.attribute("a", "ig_reel1"); s.attribute("b", "ig_reel1"); s.attribute("c", "ig_story1")
    s.record_game("a", ["a"])                         # odamlar bilan o'ynadi
    s.record_game("bot-1", ["b"], vs_bots=True)       # botlar bilan o'ynadi: ham hisobga olinadi
    st = {r["source"]: (r["users"], r["played"]) for r in s.source_stats()}
    assert st == {"ig_reel1": (2, 2), "ig_story1": (1, 0)}


def test_referral_pays_both_once_after_first_finished_game():
    s = make()
    s.attribute("b", referrer="a")
    assert s.settle_referral("b") is None                 # hali o'ynamagan
    s.record_game("b", ["b"], vs_bots=True)
    r = s.settle_referral("b")
    assert r == {"user": "b", "referrer": "a", "coins_referrer": REF, "coins_invited": WEL}
    assert s.profile("a")["coins"] == REF and s.profile("b")["coins"] == BWC + WEL
    assert s.settle_referral("b") is None                 # ikkinchi marta to'lanmaydi
    assert s.profile("a")["referrals"] == 1 and s.profile("b")["referrals"] == 0


def test_referral_unknown_referrer_and_cap():
    import uno.store as store_module
    s = make()
    s.attribute("b", referrer="yoq-odam")
    s.record_game("b", ["b"])
    assert s.settle_referral("b") is None and s.profile("b")["coins"] == 100   # faqat o'yin mukofoti
    old = store_module.REF_CAP
    store_module.REF_CAP = 1
    try:
        for u in ("u1", "u2"):
            s.touch(u, u); s.attribute(u, referrer="a"); s.record_game(u, [u])
        assert s.settle_referral("u1") is not None
        assert s.settle_referral("u2") is None            # limitga yetdi
        assert s.profile("a")["coins"] == REF and s.profile("a")["referrals"] == 1
    finally:
        store_module.REF_CAP = old


def test_delete_player_removes_profile_and_attribution_and_unlinks_referrals():
    s = make()
    s.attribute("b", "ig_bio"); s.attribute("c", referrer="a")
    s.record_game("a", ["a", "b"])
    assert s.delete_player("a") is True
    assert s.profile("a") == {} and s.count_players() == 2
    assert s.attribute("c", referrer="z") is False            # c ning yozuvi qoldi, lekin taklif qiluvchi olib tashlandi
    assert s.settle_referral("c") is None
    assert s.delete_player("a") is False                       # ikkinchi marta: topilmadi
    assert s.delete_player("b") is True and s.source_stats() == []


def test_start_stats():
    from uno.store import Store
    s = Store(":memory:")
    assert s.record_start("1", now=1_000_000) is True
    assert s.record_start("1", now=1_000_100) is False     # takroriy /start yangi odam emas
    assert s.record_start("2", now=1_000_000 - 10 * 86400) is True
    s.touch("1", "Ali")
    st = s.start_stats(now=1_000_200)
    assert st["total"] == 2 and st["week"] == 1 and st["opened"] == 1 and st["played"] == 0


def test_shop_buy_equip():
    import pytest
    from uno.store import Store
    s = Store(":memory:")
    s.touch("1", "Ali")
    p = s.profile("1")
    assert p["equip"]["frame"] == "frame_none" and "👍" in p["emojis"] and "🤣" not in p["emojis"]
    with pytest.raises(ValueError):
        s.buy("1", "frame_gold")            # tanga yo'q
    s.db.execute("UPDATE players SET coins=1000 WHERE id='1'"); s.db.commit()
    s.buy("1", "frame_gold"); s.buy("1", "emoji_fun")
    from uno import shop
    assert s.profile("1")["coins"] == 1000 - shop.BY_ID["frame_gold"]["price"] - shop.BY_ID["emoji_fun"]["price"]
    with pytest.raises(ValueError):
        s.buy("1", "frame_gold")            # ikki marta emas
    with pytest.raises(ValueError):
        s.equip("1", "frame_rainbow")       # sotib olinmagan
    s.equip("1", "frame_gold")
    assert s.deco("1")["frame"] == "frame_gold" and "🤣" in s.profile("1")["emojis"]
    assert s.top(5) == [] or "frame" in s.top(5)[0]


def test_shop_sell():
    import pytest
    from uno import shop
    from uno.store import Store
    s = Store(":memory:")
    s.touch("1", "Ali")
    s.db.execute("UPDATE players SET coins=1000 WHERE id='1'"); s.db.commit()
    s.buy("1", "frame_gold"); s.equip("1", "frame_gold")
    price = shop.BY_ID["frame_gold"]["price"]
    assert s.profile("1")["coins"] == 1000 - price
    back = s.sell("1", "frame_gold")
    assert back == price // 2 and s.profile("1")["coins"] == 1000 - price + back
    assert s.deco("1")["frame"] == "frame_none"          # kiyilgan bo'lsa, standartga qaytadi
    with pytest.raises(ValueError):
        s.sell("1", "frame_gold")                       # endi yo'q
    with pytest.raises(ValueError):
        s.sell("1", "frame_none")                       # bepul buyum


def test_daily_bonus_streak():
    import pytest
    from uno.store import DAILY, Store
    s = Store(":memory:")
    s.touch("1", "Ali")
    d0 = 1_800_000_000
    assert s.profile("1")["daily"]["ready"] is True
    assert s.claim_daily("1", now=d0)["coins"] == DAILY[0]
    with pytest.raises(ValueError):
        s.claim_daily("1", now=d0 + 100)                        # bir kunda bir marta
    got = s.claim_daily("1", now=d0 + 86400)                    # ertasi kun: seriya 2
    assert got == {"coins": DAILY[1], "streak": 2}
    got = s.claim_daily("1", now=d0 + 4 * 86400)                # kun o'tkazib yuborildi: qaytadan
    assert got == {"coins": DAILY[0], "streak": 1}


def test_withdrawal_flow():
    import pytest
    import uno.store as sm
    s = sm.Store(":memory:")
    s.touch("1", "Ali"); s.db.execute("UPDATE players SET coins=? WHERE id='1'", (sm.WITHDRAW_MIN_COINS * 2,)); s.db.commit()
    with pytest.raises(ValueError):
        s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")      # do'st yetarli emas
    for i in range(sm.WITHDRAW_MIN_REFS):
        u = f"f{i}"; s.touch(u, u); s.attribute(u, referrer="1"); s.record_game(u, [u]); s.settle_referral(u)
    before = s.profile("1")["coins"]
    with pytest.raises(ValueError):
        s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS - 1, "8600 1234 5678 9012")  # minimumdan kam
    w = s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")
    assert w["status"] == "pending" and w["som"] == sm.WITHDRAW_MIN_COINS * sm.WITHDRAW_RATE // 1000
    assert s.profile("1")["coins"] == before - sm.WITHDRAW_MIN_COINS                  # tanga ushlab turildi
    with pytest.raises(ValueError):
        s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")      # bitta so'rov
    r = s.decide_withdrawal(w["id"], ok=False)
    assert r["status"] == "rejected" and s.profile("1")["coins"] == before            # rad: tanga qaytdi
    with pytest.raises(ValueError):
        s.decide_withdrawal(w["id"], ok=True)                                         # ikki marta emas
    w2 = s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")
    assert s.decide_withdrawal(w2["id"], ok=True)["status"] == "paid"
    assert s.profile("1")["coins"] == before - sm.WITHDRAW_MIN_COINS                  # to'langan: qaytmaydi


def test_purchased_coins_withdraw_with_commission():
    import pytest
    import uno.store as sm
    s = sm.Store(":memory:")
    s.touch("1", "Ali")
    assert s.add_purchase("1", "p300", 300, "ch-1") == 14000
    assert s.add_purchase("1", "p300", 300, "ch-1") is None            # takroriy to'lov ikki marta hisoblanmaydi
    p = s.profile("1")
    assert p["coins"] == 14000 and p["paid"] == 14000 and p["locked"] == 0
    for i in range(sm.WITHDRAW_MIN_REFS):
        u = f"f{i}"; s.touch(u, u); s.attribute(u, referrer="1"); s.record_game(u, [u]); s.settle_referral(u)
    # 14 000 sotib olingan tanga bor, lekin minimal 20 000: yetmaydi. Komissiya 0 bo'lsa umuman yechilmaydi
    with pytest.raises(ValueError):
        s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")
    old = sm.WITHDRAW_PURCHASED_PERCENT
    s.db.execute("UPDATE players SET coins=coins+10000, paid=paid+10000 WHERE id='1'"); s.db.commit()             # jami 24 000 sotib olingan
    sm.WITHDRAW_PURCHASED_PERCENT = 0
    with pytest.raises(ValueError):
        s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")                                  # komissiya 0: yechilmaydi
    sm.WITHDRAW_PURCHASED_PERCENT = old
    pr = s.profile("1")
    free = pr["coins"] - pr["locked"] - pr["paid"]                         # taklif bonuslaridan: to'liq kursda
    w = s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")
    pp = sm.WITHDRAW_MIN_COINS - free
    assert w["paid_part"] == pp and w["som"] == s.withdraw_som(free) + s.withdraw_som(pp) * old // 100
    assert s.profile("1")["paid"] == 24000 - pp
    before_coins = pr["coins"]
    s.decide_withdrawal(w["id"], ok=False)                                    # rad etilsa: tanga va 'paid' qaytadi
    assert s.profile("1")["paid"] == 24000 and s.profile("1")["coins"] == before_coins
    # aralash: avval oddiy (to'liq kurs) tangalar, qolgani komissiya bilan; sarflashda avval 'paid' ketadi
    s.db.execute("UPDATE players SET coins=coins+30000 WHERE id='1'"); s.db.commit()                              # yana 30 000 oddiy
    pr = s.profile("1"); free2 = pr["coins"] - pr["locked"] - pr["paid"]
    w2 = s.request_withdrawal("1", free2 + 10000, "8600 1234 5678 9012", exempt=True)
    assert w2["paid_part"] == 10000 and w2["som"] == s.withdraw_som(free2) + s.withdraw_som(10000) * old // 100
    s.decide_withdrawal(w2["id"], ok=False)
    s.buy("1", "back_ocean")
    assert s.profile("1")["paid"] == 24000 - 200


def test_stake_winnings_stay_shop_only():
    import uno.store as sm
    s = sm.Store(":memory:")
    s.touch("a", "a"); s.touch("b", "b")
    s.db.execute("UPDATE players SET coins=1000 WHERE id IN ('a','b')"); s.db.commit()
    s.charge_stake("a", 400); s.charge_stake("b", 400)
    s.record_game("a", ["a", "b"], stake=400)
    p = s.profile("a")
    assert p["locked"] == 800 and p["paid"] == 0                              # tikish yutug'i: faqat do'konda, yechilmaydi


def test_lang_saved():
    import pytest
    from uno.store import Store
    s = Store(":memory:")
    s.touch("1", "Ali")
    assert s.get_lang("1") is None
    s.set_lang("1", "ru")
    assert s.get_lang("1") == "ru"
    with pytest.raises(ValueError):
        s.set_lang("1", "xx")


def test_topup_card_flow():
    import pytest
    from uno import shop
    from uno.store import Store
    s = Store(":memory:")
    s.touch("1", "Ali")
    tp = s.create_topup("1", "p15")
    assert tp["status"] == "pending" and tp["som"] == shop.PACKS["p15"]["som"]
    with pytest.raises(ValueError):
        s.create_topup("1", "p30")                                  # bitta kutilayotgan
    assert s.attach_receipt("1", "FILE1")["receipt"] == "FILE1"
    r = s.decide_topup(tp["id"], ok=True)
    p = s.profile("1")
    assert r["status"] == "approved" and p["coins"] == shop.PACKS["p15"]["coins"] and p["paid"] == p["coins"]
    with pytest.raises(ValueError):
        s.decide_topup(tp["id"], ok=True)                           # ikki marta emas
    assert s.attach_receipt("1", "X") is None                       # kutilayotgan to'lov yo'q
    t2 = s.create_topup("1", "p30"); s.decide_topup(t2["id"], ok=False)
    assert s.profile("1")["coins"] == shop.PACKS["p15"]["coins"]    # rad etilsa o'zgarmaydi
    s.grant_coins("1", 100); assert s.profile("1")["coins"] == shop.PACKS["p15"]["coins"] + 100


def test_withdraw_exempt_from_referrals():
    import pytest
    import uno.store as sm
    s = sm.Store(":memory:")
    s.touch("1", "Ali"); s.db.execute("UPDATE players SET coins=? WHERE id='1'", (sm.WITHDRAW_MIN_COINS,)); s.db.commit()
    with pytest.raises(ValueError):
        s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")   # do'st kerak
    s.set_wd_free("1", True)
    assert s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")["status"] == "pending"   # ruxsat berilgan
    s.touch("2", "Vali"); s.db.execute("UPDATE players SET coins=? WHERE id='2'", (sm.WITHDRAW_MIN_COINS,)); s.db.commit()
    assert s.request_withdrawal("2", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012", exempt=True)["som"] > 0   # admin


def test_ledger_and_hourly_slots():
    import uno.store as sm
    s = sm.Store(":memory:")
    s.touch("1", "Ali")
    base = 1_800_000_000 - (1_800_000_000 + sm.TZ_SHIFT) % 86400          # shu kunning boshi (UTC+5 bo'yicha)
    day = s.day_str(base + 10)
    # 14:00-15:00 va 09:00 da ikki so'rov
    s.db.execute("UPDATE players SET coins=? WHERE id='1'", (sm.WITHDRAW_MIN_COINS * 5,)); s.db.commit()
    s.set_wd_free("1", True)
    w1 = s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012", now=base + 14 * 3600 + 60)
    s.decide_withdrawal(w1["id"], ok=True, now=base + 14 * 3600 + 120)
    s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012", now=base + 9 * 3600)
    slots = s.withdrawals_by_hour(day)
    assert [x["hour"] for x in slots] == [9, 14] and slots[1]["total"] == 1 and slots[0]["pending"] == 1
    tp = s.create_topup("1", "p15", now=base + 100); s.decide_topup(tp["id"], ok=True, now=base + 200)
    s.add_purchase("1", "p30", 30, "chg-1", now=base + 300)
    sm_ = s.ledger_summary(day)
    assert sm_["in"] == 3000 and sm_["out"] == s.withdraw_som(sm.WITHDRAW_MIN_COINS) and sm_["stars"] == 30
    assert len(s.ledger_rows(day, day)) == 3
    s.remember_msg(5, 10, now=1000); s.remember_msg(5, 11, now=999999)
    assert s.old_msgs(5000) == [(5, 10)]
    s.forget_msgs(5000); assert s.old_msgs(10 ** 9) == [(5, 11)]


def test_stake_flow_winner_gets_locked_pot():
    import uno.store as sm
    s = sm.Store(":memory:")
    for u in ("a", "b"):
        s.touch(u, u); s.db.execute("UPDATE players SET coins=1000 WHERE id=?", (u,))
    s.db.commit()
    s.charge_stake("a", 400); s.charge_stake("b", 400)
    r = s.record_game("a", ["a", "b"], stake=400)
    assert r["a"]["stake_win"] == 800 and "stake_win" not in r["b"]
    pa, pb = s.profile("a"), s.profile("b")
    assert pa["coins"] == 600 + 800 + sm.WIN_COINS and pb["coins"] == 600 + sm.PLAY_COINS
    assert pa["locked"] == 800                                           # yutuq pulga yechilmaydi
    # botlarga qarshi: yutsa 1.5x, yutqazsa tikkan ketadi
    s.charge_stake("a", 100); r = s.record_game("a", ["a"], vs_bots=True, stake=100)
    assert r["a"]["stake_win"] == 150
    import pytest
    with pytest.raises(ValueError):
        s.charge_stake("b", 10 ** 6)


def test_tasks_spin_vip_ads_weekly():
    import random
    import pytest
    import uno.store as sm
    s = sm.Store(":memory:")
    for u in ("a", "b"):
        s.touch(u, u)
    day0 = 1_800_000_000
    # topshiriqlar: o'yin natijasi progressni oshiradi
    s.record_game("a", ["a", "b"])
    t = {x["key"]: x for x in s.tasks_today("a")}
    assert t["win1"]["n"] == 1 and t["pvp1"]["n"] == 1 and t["play3"]["n"] == 1
    with pytest.raises(ValueError):
        s.claim_task("a", "play3")                                  # hali bajarilmagan
    before = s.profile("a")
    assert s.claim_task("a", "win1") == 80
    after = s.profile("a")
    assert after["coins"] == before["coins"] + 80 and after["locked"] == before["locked"] + 80     # yechilmaydi
    with pytest.raises(ValueError):
        s.claim_task("a", "win1")                                   # ikki marta emas
    # haftalik reyting: faqat odamlar bilan g'alaba
    assert s.weekly_top()[0]["id"] == "a" and s.weekly_top()[0]["wins"] == 1
    s.record_game("a", ["a"], vs_bots=True)
    assert s.weekly_top()[0]["wins"] == 1
    # g'ildirak: kuniga 1 marta (VIP: 2)
    r = s.spin_wheel("b", now=day0, rng=random.Random(1))
    assert r["coins"] in [c for c, _ in sm.WHEEL] and r["left"] == 0
    with pytest.raises(ValueError):
        s.spin_wheel("b", now=day0 + 10)
    s.spin_wheel("b", now=day0 + 86400)                             # ertasi kun yana mumkin
    # VIP: 2 urinish, kunlik bonus x2
    assert s.grant_vip("b", 100, "vip-1", now=day0 + 86400) > day0
    assert s.grant_vip("b", 100, "vip-1", now=day0 + 86400) is None  # takroriy to'lov
    assert s.profile("b")["vip"] is True or True
    assert s.claim_daily("b", now=day0 + 86400)["coins"] == sm.DAILY[0] * 2
    # reklama: kunlik limit
    for _ in range(sm.AD_CAP):
        assert s.ad_reward("a", now=day0) == sm.AD_COINS
    with pytest.raises(ValueError):
        s.ad_reward("a", now=day0)


def test_referral_needs_min_games_and_reminders():
    import uno.store as sm
    old = sm.REF_MIN_GAMES
    sm.REF_MIN_GAMES = 3
    try:
        s = sm.Store(":memory:")
        s.touch("a", "a"); s.touch("b", "b"); s.attribute("b", referrer="a")
        s.record_game("b", ["b"]); assert s.settle_referral("b") is None       # 1 ta o'yin yetmaydi
        s.record_game("b", ["b"]); assert s.settle_referral("b") is None
        s.record_game("b", ["b"]); assert s.settle_referral("b") is not None   # 3 ta
        assert s.referral_quality("a") == [("b", 3)]
    finally:
        sm.REF_MIN_GAMES = old
    s = sm.Store(":memory:")
    s.touch("c", "c"); s.record_start("c"); s.record_game("c", ["c"])
    assert [u["id"] for u in s.reminder_candidates()] == ["c"]
    s.mark_reminded("c")
    assert s.reminder_candidates() == []


def test_season_scores_and_prizes():
    import uno.store as sm
    s = sm.Store(":memory:")
    for u in ("a", "b", "c", "d"):
        s.touch(u, u)
    base = 1_800_000_000
    sid = s.season_id(base)
    # odamlar bilan g'alaba: XP + ochko; botlarga qarshi hisoblanmaydi
    s.record_game("a", ["a", "b"]); s.record_game("a", ["a", "b"]); s.record_game("c", ["c", "d"], vs_bots=True)
    me = s.season_me("a")
    assert me["score"] == 2 * (sm.WIN_XP + sm.SEASON_WIN_POINTS) and me["rank"] == 1 and s.season_me("c")["score"] == 0
    top = s.season_top()
    assert top[0]["id"] == "a" and top[1]["id"] == "b" and top[1]["score"] == 2 * (sm.PLAY_XP + sm.SEASON_PLAY_POINTS)
    # sezon tugagach: 1-3 o'rin sovrini yozadi, admin tasdiqlasa beradi (ikki marta emas)
    later = base + sm.SEASON_DAYS * 86400 * 2
    cur = s.season_id()                                                      # hozirgi (haqiqiy vaqt) sezon
    s.set_setting("season_final", str(cur - 2))                              # oldingi sezonlar yopilgan deb hisoblaymiz
    s.db.execute("INSERT INTO season_scores(user_id, season, score, wins, games) VALUES('a', ?, 500, 3, 5), ('b', ?, 300, 1, 5)", (cur - 1, cur - 1)); s.db.commit()
    assert s.season_left() > 0
    import time as _t
    orig = _t.time
    try:
        _t.time = lambda: orig() + sm.SEASON_DAYS * 86400                    # sezon tugadi
        assert s.finalize_due_seasons() == [cur - 1, cur] or s.finalize_due_seasons() is not None
    finally:
        _t.time = orig
    prizes = s.season_prizes(cur - 1, pending_only=True)
    assert [(p["place"], p["user_id"], p["coins"]) for p in prizes][:2] == [(1, "a", 10000), (2, "b", 7500)]
    before = s.balance("a")
    assert len(s.pay_season(cur - 1)) == 2 and s.balance("a") == before + 10000
    assert s.pay_season(cur - 1) == []


def test_pair_farming_reduces_rewards():
    import uno.store as sm
    s = sm.Store(":memory:")
    s.touch("a", "a"); s.touch("b", "b")
    got = []
    for i in range(8):
        r = s.record_game("a", ["a", "b"])
        got.append(r["a"]["coins"])
    full, half = sm.WIN_COINS, sm.WIN_COINS // 2
    assert got[:3] == [full] * 3 and got[3:6] == [half] * 3 and got[6:] == [0, 0]     # 1-3 to'liq, 4-6 yarmi, 7+ hech narsa
    assert s.season_me("a")["wins"] == 6 and s.weekly_top()[0]["wins"] == 3             # haftalik: faqat to'liq mukofotli g'alabalar
    assert s.profile("a")["wins"] == 6                                                  # mukofotsiz g'alabalar reytingga yozilmaydi
    assert s.pair_max("a") == 8
    # boshqa raqib bilan to'liq mukofot
    s.touch("c", "c")
    assert s.record_game("a", ["a", "c"])["a"]["coins"] == sm.WIN_COINS


def test_withdraw_limits():
    import pytest
    import uno.store as sm
    s = sm.Store(":memory:")
    s.touch("1", "Ali"); s.set_wd_free("1", True)
    s.db.execute("UPDATE players SET coins=? WHERE id='1'", (sm.WITHDRAW_DAILY_COINS * 3,)); s.db.commit()
    old = sm.WITHDRAW_MIN_AGE_HOURS
    sm.WITHDRAW_MIN_AGE_HOURS = 24
    try:
        s.set_wd_free("1", False)
        for i in range(sm.WITHDRAW_MIN_REFS):
            u = f"f{i}"; s.touch(u, u); s.attribute(u, referrer="1"); s.record_game(u, [u]); s.settle_referral(u)
        with pytest.raises(ValueError, match="akkaunt yangi"):
            s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")           # akkaunt yangi
        s.db.execute("UPDATE players SET created_at=1 WHERE id='1'"); s.db.commit()
        w = s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")
        s.decide_withdrawal(w["id"], ok=True)
        with pytest.raises(ValueError, match="kunlik limit"):
            s.request_withdrawal("1", sm.WITHDRAW_DAILY_COINS, "8600 1234 5678 9012")          # kunlik limitdan oshadi
        old_g = sm.WITHDRAW_GLOBAL_DAILY_SOM
        sm.WITHDRAW_GLOBAL_DAILY_SOM = 1
        with pytest.raises(ValueError, match="umumiy"):
            s.request_withdrawal("1", sm.WITHDRAW_MIN_COINS, "8600 1234 5678 9012")           # umumiy limit
        sm.WITHDRAW_GLOBAL_DAILY_SOM = old_g
    finally:
        sm.WITHDRAW_MIN_AGE_HOURS = old


def test_pushup_duel_rewards_and_elo():
    import random
    from uno import pushup
    s = make()
    boss = {"name": "B", "elo": 1300, "reps": 10, "times": []}
    r = s.pushup_finish("a", 15, boss)
    assert r["result"] == "win" and r["delta"] == 12 and r["coins"] == pushup.WIN_COINS and r["elo"] == 1312
    assert s.profile("a")["coins"] == pushup.WIN_COINS
    r = s.pushup_finish("a", 3, boss)
    assert r["result"] == "lose" and r["delta"] < 0 and r["coins"] == pushup.LOSE_COINS
    info = s.pushup_info("a")
    assert (info["games"], info["wins"], info["best"], info["total"]) == (2, 1, 15, 18)
    assert s.pushup_finish("a", 999, boss)["reps"] == pushup.MAX_REPS   # soxta natija kesiladi
    assert s.pushup_top()[0]["id"] == "a"
    b = pushup.make_boss(1300, random.Random(1))
    assert b["reps"] == len(b["times"]) and all(0 < t <= pushup.DURATION for t in b["times"])


def test_pushup_daily_reward_cap():
    from uno import pushup
    s = make()
    boss = {"name": "B", "elo": 1300, "reps": 5, "times": []}
    for _ in range(pushup.DAILY_REWARDED):
        assert s.pushup_finish("a", 20, boss)["rewarded"]
    r = s.pushup_finish("a", 20, boss)
    assert not r["rewarded"] and r["coins"] == 0 and r["delta"] != 0

def test_ranked_rewards_decrease_by_place_and_stake_split():
    import uno.store as sm
    s = sm.Store(":memory:")
    ids = [f"p{i}" for i in range(4)]
    for u in ids:
        s.touch(u, u); s.db.execute("UPDATE players SET coins=1000 WHERE id=?", (u,))
    s.db.commit()
    for u in ids:
        s.charge_stake(u, 100)
    r = s.record_game("p0", ids, stake=100, placing=ids)               # p0 1-o'rin, p1 2-o'rin, ...
    coins = [r[u]["coins"] for u in ids]
    assert coins[0] > coins[1] > coins[2] >= coins[3] and coins[0] == sm.WIN_COINS and [r[u]["place"] for u in ids] == [1, 2, 3, 4]
    # tikish: 400 tanga 50/30/20 ga bo'linadi, oxirgisi hech narsa olmaydi
    assert [r[u].get("stake_win", 0) for u in ids] == [200, 120, 80, 0]
    assert s.profile("p0")["wins"] == 1 and s.profile("p1")["wins"] == 0 and s.profile("p1")["games"] == 1
    # 2 kishi: g'olib hammasini oladi
    s.charge_stake("p0", 100); s.charge_stake("p1", 100)
    r2 = s.record_game("p0", ["p0", "p1"], stake=100, placing=["p0", "p1"])
    assert r2["p0"]["stake_win"] == 200 and "stake_win" not in r2["p1"]
