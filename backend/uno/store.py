"""O'yinchilar statistikasi (SQLite): g'alabalar, seriya, tanga, daraja."""
import os
import time
from datetime import datetime, timedelta, timezone
import sqlite3
import threading
from pathlib import Path

from . import pushup, shop

LEVEL_XP = 1000
WIN_COINS, PLAY_COINS = 100, 20
WIN_XP, PLAY_XP = 120, 40
# Botlarga qarshi o'yin reytingni buzmasligi uchun: kamroq mukofot va alohida hisob
BOT_WIN_COINS, BOT_PLAY_COINS = 60, 15
BOT_WIN_XP, BOT_PLAY_XP = 60, 20
# Do'st taklifi: taklif qilingan odam birinchi o'yinini tugatgach, ikkalasi tanga oladi
REF_COINS, WELCOME_COINS, REF_CAP = 200, 200, 50
# Kunlik bonus: ketma-ket kirgan sari ko'payadi (7 kunlik davr), kun O'zbekiston vaqti bilan (UTC+5)
DAILY = [50, 60, 70, 80, 90, 100, 200]
TZ_SHIFT = 5 * 3600
REF_MIN_GAMES = int(os.getenv("REF_MIN_GAMES", "3"))     # taklif qilingan odam shuncha o'yin tugatgach mukofot beriladi (soxta akkauntlarga qarshi)
VIP_DAYS, VIP_STARS = 30, 100                             # VIP: 30 kun, 100 Stars
AD_COINS, AD_CAP = 25, 5                                  # reklama: har biriga tanga (pulga yechilmaydi) va kunlik limit
# kunlik topshiriqlar: (kalit, maqsad, tanga, nomi). Mukofot faqat do'konda ishlatiladi (yechilmaydi)
TASKS = [
    ("fit3", 3, 50, "Push-up dueli: 3 ta duel o'yna"),
    ("fitwin", 1, 80, "Push-up duelida 1 marta yut"),
    ("daily", 1, 20, "Kunlik bonusni ol"),
    ("play3", 3, 50, "3 ta o'yin o'yna"),
    ("pvp1", 1, 60, "Odamlar bilan 1 ta o'yin o'yna"),
    ("win1", 1, 80, "1 ta o'yinda yut"),
    ("spin", 1, 20, "Omad g'ildiragini aylantir"),
    ("ad", 1, 30, "Reklama ko'r"),
]
# Sezon: 45 kun (1.5 oy). Ball = olingan XP + ochko (g'alaba +50, qatnashish +10). Faqat ODAMLAR bilan o'yinlar hisoblanadi.
SEASON_START = os.getenv("SEASON_START", "2026-12-01")   # birinchi sezon boshlanadigan kun (O'zbekiston vaqti)
SEASON_DAYS = 45
SEASON_WIN_POINTS, SEASON_PLAY_POINTS = 50, 10
SEASON_PRIZES = (10000, 7500, 5000)                      # 1, 2, 3-o'rin sovrini (tanga)
# Soxta yig'ishga qarshi: bir kunda bir xil raqib bilan o'ynalgan o'yinlar soni oshsa, mukofot kamayadi
PAIR_FULL, PAIR_HALF = 3, 6            # 1..3-o'yin: to'liq, 4..6: yarmi, 7+: mukofotsiz (tanga, XP, sezon va haftalik ball)
WITHDRAW_DAILY_COINS = int(os.getenv("WITHDRAW_DAILY_COINS", "50000"))        # bitta odam kuniga ko'pi bilan
WITHDRAW_GLOBAL_DAILY_SOM = int(os.getenv("WITHDRAW_GLOBAL_DAILY_SOM", "2000000"))   # hamma uchun kunlik umumiy to'lov chegarasi (so'm)
WITHDRAW_MIN_AGE_HOURS = int(os.getenv("WITHDRAW_MIN_AGE_HOURS", "24"))        # yangi akkaunt shuncha soatdan keyin yecha oladi
# Sotib olingan tangani yechish: shuncha foiz qaytariladi (0 = yechib bo'lmaydi). Qolgani komissiya.
WITHDRAW_PURCHASED_PERCENT = int(os.getenv("WITHDRAW_PURCHASED_PERCENT", "100"))
# omad g'ildiragi: (tanga, og'irlik)
WHEEL = [(10, 30), (20, 28), (30, 20), (50, 12), (100, 7), (250, 2), (500, 1)]
# Pul yechish (haqiqiy to'lovni admin qo'lda bajaradi). Qiymatlar .env orqali o'zgaradi
WITHDRAW_RATE = int(os.getenv("WITHDRAW_RATE", "1000"))              # 1000 tanga = shuncha so'm
WITHDRAW_MIN_COINS = int(os.getenv("WITHDRAW_MIN_COINS", "20000"))  # eng kam yechiladigan miqdor
WITHDRAW_MIN_REFS = int(os.getenv("WITHDRAW_MIN_REFS", "5"))         # shuncha do'st taklif qilgan bo'lishi kerak


class Store:
    def __init__(self, path: str | None = None):
        path = path or os.getenv("DB_PATH", "data/uno.db")
        self.path = path
        if path != ":memory:":
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.db.execute(
                """CREATE TABLE IF NOT EXISTS players(
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, photo TEXT,
                    games INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0,
                    streak INTEGER NOT NULL DEFAULT 0, best_streak INTEGER NOT NULL DEFAULT 0,
                    coins INTEGER NOT NULL DEFAULT 0, xp INTEGER NOT NULL DEFAULT 0)"""
            )
            self.db.execute("CREATE TABLE IF NOT EXISTS pushups(user_id TEXT PRIMARY KEY, elo INTEGER NOT NULL DEFAULT 1300, games INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0, best INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0, day INTEGER NOT NULL DEFAULT 0, day_n INTEGER NOT NULL DEFAULT 0)")
            self.db.execute("CREATE TABLE IF NOT EXISTS fit_best(user_id TEXT NOT NULL, ex TEXT NOT NULL, best INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, ex))")
            self.db.execute("CREATE TABLE IF NOT EXISTS fit_day(user_id TEXT NOT NULL, day INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, day))")
            self.db.execute("CREATE TABLE IF NOT EXISTS fit_prizes(week INTEGER NOT NULL, place INTEGER NOT NULL, user_id TEXT NOT NULL, coins INTEGER NOT NULL, reps INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(week, place))")
            self.db.execute("CREATE TABLE IF NOT EXISTS fit_weekly(user_id TEXT NOT NULL, week INTEGER NOT NULL, reps INTEGER NOT NULL DEFAULT 0, duels INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, week))")
            self.db.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            # qaysi manbadan (reklama) yoki qaysi do'st taklifi bilan kelgan: birinchi marta kirgandagina yoziladi
            self.db.execute("CREATE TABLE IF NOT EXISTS attribution(user_id TEXT PRIMARY KEY, source TEXT, referrer TEXT, paid INTEGER NOT NULL DEFAULT 0)")
            self.db.execute("""CREATE TABLE IF NOT EXISTS payments(
                charge_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, pack TEXT NOT NULL, stars INTEGER NOT NULL, coins INTEGER NOT NULL, created_at INTEGER NOT NULL)""")
            # kirim-chiqim daftari (so'm, Stars alohida) va to'lov botining yuborgan xabarlari (24 soatda tozalanadi)
            self.db.execute("CREATE TABLE IF NOT EXISTS pair_games(a TEXT NOT NULL, b TEXT NOT NULL, day INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(a, b, day))")
            self.db.execute("CREATE TABLE IF NOT EXISTS task_progress(user_id TEXT NOT NULL, day INTEGER NOT NULL, key TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, claimed INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, day, key))")
            self.db.execute("CREATE TABLE IF NOT EXISTS season_scores(user_id TEXT NOT NULL, season INTEGER NOT NULL, score INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0, games INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, season))")
            self.db.execute("CREATE TABLE IF NOT EXISTS season_prizes(season INTEGER NOT NULL, place INTEGER NOT NULL, user_id TEXT NOT NULL, coins INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'pending', PRIMARY KEY(season, place))")
            self.db.execute("CREATE TABLE IF NOT EXISTS weekly(user_id TEXT NOT NULL, week INTEGER NOT NULL, wins INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user_id, week))")
            self.db.execute("""CREATE TABLE IF NOT EXISTS ledger(
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, kind TEXT NOT NULL, amount INTEGER NOT NULL,
                currency TEXT NOT NULL DEFAULT 'UZS', ref TEXT, user_id TEXT, note TEXT)""")
            self.db.execute("CREATE TABLE IF NOT EXISTS botmsgs(chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL, ts INTEGER NOT NULL)")
            self.db.execute("""CREATE TABLE IF NOT EXISTS topups(
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, pack TEXT NOT NULL, som INTEGER NOT NULL, coins INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending', receipt TEXT, created_at INTEGER NOT NULL, decided_at INTEGER)""")
            self.db.execute("""CREATE TABLE IF NOT EXISTS withdrawals(
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, coins INTEGER NOT NULL, som INTEGER NOT NULL,
                details TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', note TEXT, created_at INTEGER NOT NULL, decided_at INTEGER, paid_part INTEGER NOT NULL DEFAULT 0)""")
            if "paid_part" not in {r[1] for r in self.db.execute("PRAGMA table_info(withdrawals)")}:
                self.db.execute("ALTER TABLE withdrawals ADD COLUMN paid_part INTEGER NOT NULL DEFAULT 0")
            # /start bosgan har bir odam (Mini App'ni ochmasa ham): birinchi va oxirgi marta, necha marta
            self.db.execute("CREATE TABLE IF NOT EXISTS starts(user_id TEXT PRIMARY KEY, first_at INTEGER NOT NULL, last_at INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 1)")
            # eski bazalarga yangi ustunlarni qo'shamiz (ma'lumotlar saqlanadi)
            cols = {r[1] for r in self.db.execute("PRAGMA table_info(players)")}
            for col, typ in (("locked", "INTEGER NOT NULL DEFAULT 0"), ("paid", "INTEGER NOT NULL DEFAULT 0"), ("created_at", "INTEGER NOT NULL DEFAULT 0"), ("vip_until", "INTEGER NOT NULL DEFAULT 0"), ("spin_day", "INTEGER NOT NULL DEFAULT 0"), ("spin_n", "INTEGER NOT NULL DEFAULT 0"), ("remind", "INTEGER NOT NULL DEFAULT 1"), ("remind_day", "INTEGER NOT NULL DEFAULT 0"), ("ad_day", "INTEGER NOT NULL DEFAULT 0"), ("ad_n", "INTEGER NOT NULL DEFAULT 0"), ("wd_free", "INTEGER NOT NULL DEFAULT 0"), ("lang", "TEXT NOT NULL DEFAULT ''"), ("daily_day", "INTEGER NOT NULL DEFAULT 0"), ("daily_streak", "INTEGER NOT NULL DEFAULT 0"), ("owned", "TEXT NOT NULL DEFAULT ''"), ("equip", "TEXT NOT NULL DEFAULT ''")):
                if col not in cols:
                    self.db.execute(f"ALTER TABLE players ADD COLUMN {col} {typ}")
            for col in ("bot_games", "bot_wins"):
                if col not in cols:
                    self.db.execute(f"ALTER TABLE players ADD COLUMN {col} INTEGER NOT NULL DEFAULT 0")
            self.db.commit()

    def get_setting(self, key: str) -> str | None:
        with self.lock:
            row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def set_setting(self, key: str, value: str):
        with self.lock:
            self.db.execute("INSERT INTO settings(key, value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
            self.db.commit()

    def count_players(self) -> int:
        with self.lock:
            return self.db.execute("SELECT COUNT(*) FROM players").fetchone()[0]

    def attribute(self, user_id: str, source: str | None = None, referrer: str | None = None) -> bool:
        """Foydalanuvchi qayerdan kelganini eslab qoladi (faqat birinchi marta). O'zini o'zi taklif qila olmaydi."""
        if referrer == user_id:
            referrer = None
        if not source and not referrer:
            return False
        with self.lock:
            cur = self.db.execute("INSERT OR IGNORE INTO attribution(user_id, source, referrer) VALUES(?,?,?)",
                                  (user_id, source, referrer))
            self.db.commit()
            return cur.rowcount == 1

    def record_start(self, user_id: str, now: int | None = None) -> bool:
        """/start bosilganini yozadi. Yangi odam bo'lsa True."""
        now = int(now if now is not None else time.time())
        with self.lock:
            cur = self.db.execute("INSERT OR IGNORE INTO starts(user_id, first_at, last_at) VALUES(?,?,?)", (user_id, now, now))
            if cur.rowcount == 0:
                self.db.execute("UPDATE starts SET last_at=?, n=n+1 WHERE user_id=?", (now, user_id))
            self.db.commit()
            return cur.rowcount == 1

    def start_stats(self, now: int | None = None) -> dict:
        """/start statistikasi: jami, bugun, 7 kun, Mini App ochganlar va o'ynaganlar."""
        now = int(now if now is not None else time.time())
        day = now - now % 86400   # UTC kun boshi
        with self.lock:
            q = lambda sql, *a: self.db.execute(sql, a).fetchone()[0]
            return {
                "total": q("SELECT COUNT(*) FROM starts"),
                "today": q("SELECT COUNT(*) FROM starts WHERE first_at >= ?", day),
                "week": q("SELECT COUNT(*) FROM starts WHERE first_at >= ?", now - 7 * 86400),
                "opened": q("SELECT COUNT(*) FROM starts s JOIN players p ON p.id = s.user_id"),
                "played": q("SELECT COUNT(*) FROM starts s JOIN players p ON p.id = s.user_id WHERE p.games + p.bot_games > 0"),
            }

    def source_stats(self, limit: int = 10) -> list[dict]:
        """Manbalar bo'yicha: nechta odam kirgan va nechtasi kamida bir o'yin o'ynagan."""
        with self.lock:
            rows = self.db.execute(
                "SELECT a.source AS source, COUNT(*) AS users, "
                "SUM(CASE WHEN COALESCE(p.games,0) + COALESCE(p.bot_games,0) > 0 THEN 1 ELSE 0 END) AS played "
                "FROM attribution a LEFT JOIN players p ON p.id = a.user_id "
                "WHERE a.source IS NOT NULL GROUP BY a.source ORDER BY users DESC, a.source LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_player(self, pid: str) -> bool:
        """Foydalanuvchi so'rovi bo'yicha: profil, statistika va manba ma'lumotini o'chiradi."""
        with self.lock:
            a = self.db.execute("DELETE FROM players WHERE id=?", (pid,)).rowcount
            b = self.db.execute("DELETE FROM attribution WHERE user_id=?", (pid,)).rowcount
            # u boshqalarni taklif qilgan bo'lsa, ularning yozuvi qoladi, lekin taklif qiluvchi ID olib tashlanadi
            self.db.execute("UPDATE attribution SET referrer=NULL WHERE referrer=?", (pid,))
            self.db.commit()
        return bool(a or b)

    def referrals(self, pid: str) -> int:
        with self.lock:
            return self.db.execute("SELECT COUNT(*) FROM attribution WHERE referrer=? AND paid=1", (pid,)).fetchone()[0]

    def settle_referral(self, user_id: str) -> dict | None:
        """Taklif qilingan odam birinchi o'yinini tugatganda ikkalasiga tanga beradi (bir marta)."""
        with self.lock:
            row = self.db.execute("SELECT referrer, paid FROM attribution WHERE user_id=?", (user_id,)).fetchone()
            if not row or not row["referrer"] or row["paid"]:
                return None
            me = self.db.execute("SELECT COALESCE(games,0) + COALESCE(bot_games,0) AS n FROM players WHERE id=?", (user_id,)).fetchone()
            if not me or me["n"] < REF_MIN_GAMES:
                return None
            ref = row["referrer"]
            exists = self.db.execute("SELECT 1 FROM players WHERE id=?", (ref,)).fetchone()
            count = self.db.execute("SELECT COUNT(*) FROM attribution WHERE referrer=? AND paid=1", (ref,)).fetchone()[0]
            if not exists or count >= REF_CAP:  # mavjud emas yoki limitga yetgan: mukofotsiz yopamiz
                self.db.execute("UPDATE attribution SET paid=2 WHERE user_id=?", (user_id,))
                self.db.commit()
                return None
            self.db.execute("UPDATE players SET coins=coins+? WHERE id=?", (REF_COINS, ref))
            self.db.execute("UPDATE players SET coins=coins+? WHERE id=?", (WELCOME_COINS, user_id))
            self.db.execute("UPDATE attribution SET paid=1 WHERE user_id=?", (user_id,))
            self.db.commit()
        return {"user": user_id, "referrer": ref, "coins_referrer": REF_COINS, "coins_invited": WELCOME_COINS}

    def touch(self, pid: str, name: str, photo: str | None = None):
        with self.lock:
            self.db.execute(
                "INSERT INTO players(id, name, photo, created_at) VALUES(?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, photo=COALESCE(excluded.photo, photo)",
                (pid, name, photo, int(time.time())),
            )
            self.db.commit()

    # --- kirim-chiqim daftari va hisobotlar ---
    def _ledger(self, now, kind, amount, currency, ref, user_id, note):
        """Qulf allaqachon olingan holatda chaqiriladi."""
        self.db.execute("INSERT INTO ledger(ts, kind, amount, currency, ref, user_id, note) VALUES(?,?,?,?,?,?,?)",
                        (int(now if now is not None else time.time()), kind, amount, currency, ref, user_id, note))

    @staticmethod
    def day_bounds(day: str) -> tuple[int, int]:
        """'2026-12-01' -> shu kunning boshi va oxiri (UTC soniyalarida), kun O'zbekiston vaqti bilan."""
        d = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        start = int(d.timestamp()) - TZ_SHIFT
        return start, start + 86400

    @staticmethod
    def day_str(ts: int | None = None) -> str:
        return (datetime.fromtimestamp(int(ts if ts is not None else time.time()), timezone.utc) + timedelta(seconds=TZ_SHIFT)).strftime("%Y-%m-%d")

    def ledger_summary(self, day: str) -> dict:
        a, b = self.day_bounds(day)
        with self.lock:
            rows = self.db.execute("SELECT kind, currency, SUM(amount) s, COUNT(*) n FROM ledger WHERE ts>=? AND ts<? GROUP BY kind, currency", (a, b)).fetchall()
        out = {"day": day, "in": 0, "out": 0, "stars": 0, "n_in": 0, "n_out": 0, "n_stars": 0}
        for r in rows:
            if r["currency"] == "XTR":
                out["stars"] += r["s"]; out["n_stars"] += r["n"]
            elif r["kind"] == "in":
                out["in"] += r["s"]; out["n_in"] += r["n"]
            else:
                out["out"] += r["s"]; out["n_out"] += r["n"]
        return out

    def ledger_days(self, n: int = 7, now: int | None = None) -> list[dict]:
        now = int(now if now is not None else time.time())
        return [self.ledger_summary(self.day_str(now - i * 86400)) for i in range(n)]

    def ledger_rows(self, day_from: str | None = None, day_to: str | None = None) -> list[dict]:
        a = self.day_bounds(day_from)[0] if day_from else 0
        b = self.day_bounds(day_to)[1] if day_to else 2 ** 62
        with self.lock:
            rows = self.db.execute("SELECT * FROM ledger WHERE ts>=? AND ts<? ORDER BY id", (a, b)).fetchall()
        return [dict(r) for r in rows]

    def withdrawals_by_hour(self, day: str) -> list[dict]:
        """Kun ichidagi pul yechish so'rovlari soat oralig'i bo'yicha: [{hour, total, pending}]"""
        a, b = self.day_bounds(day)
        with self.lock:
            rows = self.db.execute("SELECT * FROM withdrawals WHERE created_at>=? AND created_at<? ORDER BY id", (a, b)).fetchall()
        slots: dict[int, dict] = {}
        for r in rows:
            h = ((r["created_at"] - a) // 3600) % 24
            s = slots.setdefault(h, {"hour": h, "total": 0, "pending": 0, "ids": []})
            s["total"] += 1; s["pending"] += r["status"] == "pending"; s["ids"].append(r["id"])
        return [slots[h] for h in sorted(slots)]

    def get_withdrawal(self, wid: int) -> dict | None:
        with self.lock:
            r = self.db.execute("SELECT * FROM withdrawals WHERE id=?", (wid,)).fetchone()
        return dict(r) if r else None

    def user_summary(self, pid: str) -> dict | None:
        p = self.profile(pid)
        if not p:
            return None
        return {**p, "withdrawals": self.withdrawals(pid, limit=5), "topups": self.topups(pid, limit=5)}

    # --- to'lov boti yuborgan xabarlar (24 soatda o'chiriladi) ---
    def remember_msg(self, chat_id: int, message_id: int, now: int | None = None) -> None:
        with self.lock:
            self.db.execute("INSERT INTO botmsgs VALUES(?,?,?)", (chat_id, message_id, int(now if now is not None else time.time())))
            self.db.commit()

    def old_msgs(self, older_than: int) -> list[tuple[int, int]]:
        with self.lock:
            rows = self.db.execute("SELECT chat_id, message_id FROM botmsgs WHERE ts<?", (older_than,)).fetchall()
        return [(r[0], r[1]) for r in rows]

    def forget_msgs(self, older_than: int) -> None:
        with self.lock:
            self.db.execute("DELETE FROM botmsgs WHERE ts<?", (older_than,))
            self.db.commit()

    # --- tanga sotib olish (Telegram Stars) ---
    def add_purchase(self, pid: str, pack_id: str, stars: int, charge_id: str, now: int | None = None) -> int | None:
        """To'lov o'tdi: tanga beradi. Sotib olingan tangalar 'paid': do'konda ishlatiladi yoki komissiya bilan yechiladi.
        Bir xil to'lov ikki marta hisoblanmaydi (None)."""
        pack = shop.PACKS.get(pack_id)
        if not pack:
            raise ValueError("noma'lum paket")
        with self.lock:
            cur = self.db.execute("INSERT OR IGNORE INTO payments(charge_id, user_id, pack, stars, coins, created_at) VALUES(?,?,?,?,?,?)",
                                  (charge_id, pid, pack_id, stars, pack["coins"], int(now if now is not None else time.time())))
            if cur.rowcount == 0:
                return None
            self.db.execute("UPDATE players SET coins=coins+?, paid=paid+? WHERE id=?", (pack["coins"], pack["coins"], pid))
            self._ledger(now, "in", stars, "XTR", f"stars:{charge_id[:24]}", pid, f"{pack['coins']} tanga (Stars)")
            self.db.commit()
        return pack["coins"]

    # --- kartaga o'tkazma orqali tanga olish (chek + admin tasdig'i) ---
    def create_topup(self, pid: str, pack_id: str, now: int | None = None) -> dict:
        pack = shop.PACKS.get(pack_id)
        if not pack:
            raise ValueError("noma'lum paket")
        with self.lock:
            if self.db.execute("SELECT 1 FROM topups WHERE user_id=? AND status='pending'", (pid,)).fetchone():
                raise ValueError("avvalgi to'lovingiz hali tasdiqlanmagan")
            cur = self.db.execute("INSERT INTO topups(user_id, pack, som, coins, created_at) VALUES(?,?,?,?,?)",
                                  (pid, pack_id, pack["som"], pack["coins"], int(now if now is not None else time.time())))
            self.db.commit()
            return dict(self.db.execute("SELECT * FROM topups WHERE id=?", (cur.lastrowid,)).fetchone())

    def attach_receipt(self, pid: str, file_id: str) -> dict | None:
        """Foydalanuvchi chek rasmini yubordi: oxirgi kutilayotgan to'lovga biriktiriladi."""
        with self.lock:
            row = self.db.execute("SELECT * FROM topups WHERE user_id=? AND status='pending' ORDER BY id DESC LIMIT 1", (pid,)).fetchone()
            if not row:
                return None
            self.db.execute("UPDATE topups SET receipt=? WHERE id=?", (file_id, row["id"]))
            self.db.commit()
            return dict(self.db.execute("SELECT * FROM topups WHERE id=?", (row["id"],)).fetchone())

    def decide_topup(self, tid: int, ok: bool, now: int | None = None) -> dict:
        """Admin: tasdiqlasa tanga beriladi (pulga yechilmaydi), rad etsa hech narsa o'zgarmaydi."""
        with self.lock:
            row = self.db.execute("SELECT * FROM topups WHERE id=?", (tid,)).fetchone()
            if not row:
                raise ValueError("to'lov topilmadi")
            if row["status"] != "pending":
                raise ValueError("bu to'lov allaqachon ko'rib chiqilgan")
            self.db.execute("UPDATE topups SET status=?, decided_at=? WHERE id=?",
                            ("approved" if ok else "rejected", int(now if now is not None else time.time()), tid))
            if ok:
                self.db.execute("UPDATE players SET coins=coins+?, paid=paid+? WHERE id=?", (row["coins"], row["coins"], row["user_id"]))
                self._ledger(now, "in", row["som"], "UZS", f"topup#{tid}", row["user_id"], f"{row['coins']} tanga (karta)")
            self.db.commit()
            return dict(self.db.execute("SELECT * FROM topups WHERE id=?", (tid,)).fetchone())

    def topups(self, pid: str | None = None, pending_only: bool = False, limit: int = 10) -> list[dict]:
        q, a, cond = "SELECT * FROM topups", [], []
        if pid is not None:
            cond.append("user_id=?"); a.append(pid)
        if pending_only:
            cond.append("status='pending'")
        if cond:
            q += " WHERE " + " AND ".join(cond)
        with self.lock:
            rows = self.db.execute(q + " ORDER BY id DESC LIMIT ?", (*a, limit)).fetchall()
        return [dict(r) for r in rows]

    def set_coins(self, pid: str, coins: int) -> None:
        """Admin: balansni aniq songa qo'yadi (sotib olingan 'locked' qismi balansdan oshmaydi)."""
        coins = max(0, int(coins))
        with self.lock:
            cur = self.db.execute("UPDATE players SET coins=?, locked=MIN(locked, ?), paid=MIN(paid, ?) WHERE id=?", (coins, coins, coins, pid))
            if cur.rowcount == 0:
                raise ValueError("profil topilmadi")
            self.db.commit()

    def grant_coins(self, pid: str, coins: int) -> None:
        """Admin: qo'lda tanga berish (oddiy tanga, yechilishi mumkin; manfiy bo'lsa ayiradi)."""
        with self.lock:
            cur = self.db.execute("UPDATE players SET coins=MAX(0, coins+?) WHERE id=?", (int(coins), pid))
            if cur.rowcount == 0:
                raise ValueError("profil topilmadi")
            self.db.commit()

    # --- pul yechish ---
    @staticmethod
    def withdraw_som(coins: int) -> int:
        return coins * WITHDRAW_RATE // 1000

    def withdraw_config(self) -> dict:
        return {"rate": WITHDRAW_RATE, "min_coins": WITHDRAW_MIN_COINS, "min_refs": WITHDRAW_MIN_REFS,
                "min_som": self.withdraw_som(WITHDRAW_MIN_COINS), "daily_max": WITHDRAW_DAILY_COINS, "paid_percent": WITHDRAW_PURCHASED_PERCENT}

    def set_wd_free(self, pid: str, on: bool) -> None:
        """Admin: shu odam do'st taklif qilmasdan ham pul yecha oladi."""
        with self.lock:
            cur = self.db.execute("UPDATE players SET wd_free=? WHERE id=?", (1 if on else 0, pid))
            if cur.rowcount == 0:
                raise ValueError("profil topilmadi")
            self.db.commit()

    def request_withdrawal(self, pid: str, coins: int, details: str, now: int | None = None, exempt: bool = False) -> dict:
        details = " ".join(str(details).split())[:60]
        if len(details) < 8:
            raise ValueError("karta raqami yoki telefonni to'liq yozing")
        if coins < WITHDRAW_MIN_COINS:
            raise ValueError(f"eng kam miqdor: {WITHDRAW_MIN_COINS:,} tanga")
        if not exempt and not self.profile(pid).get("wd_free") and self.referrals(pid) < WITHDRAW_MIN_REFS:
            raise ValueError(f"yechish uchun {WITHDRAW_MIN_REFS} ta do'st taklif qilishingiz kerak")
        with self.lock:
            row = self.db.execute("SELECT coins, locked, paid, created_at, wd_free FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("profil topilmadi")
            free = max(0, row["coins"] - row["locked"] - row["paid"])     # to'liq kursda yechiladigan tangalar
            paid_part = max(0, coins - free)                               # qolgani sotib olingan tangadan (komissiya bilan)
            if paid_part and (WITHDRAW_PURCHASED_PERCENT <= 0 or paid_part > row["paid"]):
                raise ValueError("yechish mumkin bo'lgan tanga yetmaydi (sotib olingan tangalar yechilmaydi)" if WITHDRAW_PURCHASED_PERCENT <= 0 else "yechish mumkin bo'lgan tanga yetmaydi")
            tnow = int(now if now is not None else time.time())
            if not exempt and not row["wd_free"] and row["created_at"] and tnow - row["created_at"] < WITHDRAW_MIN_AGE_HOURS * 3600:
                left_h = -(-(WITHDRAW_MIN_AGE_HOURS * 3600 - (tnow - row["created_at"])) // 3600)
                raise ValueError(f"akkaunt yangi: {left_h} soatdan keyin yecha olasiz")
            a, b = self.day_bounds(self.day_str(tnow))
            mine = self.db.execute("SELECT COALESCE(SUM(coins),0) FROM withdrawals WHERE user_id=? AND status IN ('pending','paid') AND created_at>=? AND created_at<?", (pid, a, b)).fetchone()[0]
            if not exempt and mine + coins > WITHDRAW_DAILY_COINS:
                raise ValueError(f"kunlik limit: {WITHDRAW_DAILY_COINS:,} tanga")
            total = self.db.execute("SELECT COALESCE(SUM(som),0) FROM withdrawals WHERE status IN ('pending','paid') AND created_at>=? AND created_at<?", (a, b)).fetchone()[0]
            som = self.withdraw_som(coins - paid_part) + self.withdraw_som(paid_part) * WITHDRAW_PURCHASED_PERCENT // 100
            if not exempt and total + som > WITHDRAW_GLOBAL_DAILY_SOM:
                raise ValueError("bugungi umumiy to'lov limiti tugadi, ertaga urinib ko'ring")
            if self.db.execute("SELECT 1 FROM withdrawals WHERE user_id=? AND status='pending'", (pid,)).fetchone():
                raise ValueError("avvalgi so'rovingiz hali ko'rib chiqilmoqda")
            self.db.execute("UPDATE players SET coins=coins-?, paid=paid-? WHERE id=?", (coins, paid_part, pid))   # so'rov paytida tanga ushlab turiladi
            cur = self.db.execute("INSERT INTO withdrawals(user_id, coins, som, details, created_at, paid_part) VALUES(?,?,?,?,?,?)",
                                  (pid, coins, som, details, int(now if now is not None else time.time()), paid_part))
            self.db.commit()
            return dict(self.db.execute("SELECT * FROM withdrawals WHERE id=?", (cur.lastrowid,)).fetchone())

    def decide_withdrawal(self, wid: int, ok: bool, note: str = "", now: int | None = None) -> dict:
        """Admin: to'landi (ok) yoki rad etildi (tanga qaytariladi). Faqat kutilayotgan so'rovga."""
        with self.lock:
            row = self.db.execute("SELECT * FROM withdrawals WHERE id=?", (wid,)).fetchone()
            if not row:
                raise ValueError("so'rov topilmadi")
            if row["status"] != "pending":
                raise ValueError("bu so'rov allaqachon ko'rib chiqilgan")
            self.db.execute("UPDATE withdrawals SET status=?, note=?, decided_at=? WHERE id=?",
                            ("paid" if ok else "rejected", note[:200], int(now if now is not None else time.time()), wid))
            if not ok:
                self.db.execute("UPDATE players SET coins=coins+?, paid=paid+? WHERE id=?", (row["coins"], row["paid_part"], row["user_id"]))
            else:
                self._ledger(now, "out", row["som"], "UZS", f"withdraw#{wid}", row["user_id"], f"{row['coins']} tanga yechildi" + (f" (sotib olingan: {row['paid_part']})" if row["paid_part"] else ""))
            self.db.commit()
            return dict(self.db.execute("SELECT * FROM withdrawals WHERE id=?", (wid,)).fetchone())

    def withdrawals(self, pid: str | None = None, pending_only: bool = False, limit: int = 20) -> list[dict]:
        q, a = "SELECT * FROM withdrawals", []
        cond = []
        if pid is not None:
            cond.append("user_id=?"); a.append(pid)
        if pending_only:
            cond.append("status='pending'")
        if cond:
            q += " WHERE " + " AND ".join(cond)
        with self.lock:
            rows = self.db.execute(q + " ORDER BY id DESC LIMIT ?", (*a, limit)).fetchall()
        return [dict(r) for r in rows]

    # --- kunlik topshiriqlar ---
    def _bump(self, pid: str, key: str, now: int | None = None) -> None:
        """Topshiriq progressini oshiradi (qulf olingan holatda chaqiriladi)."""
        goal = next((t[1] for t in TASKS if t[0] == key), 1)
        day = self._day(now)
        self.db.execute("INSERT INTO task_progress(user_id, day, key, n) VALUES(?,?,?,1) ON CONFLICT(user_id, day, key) DO UPDATE SET n=MIN(n+1, ?)", (pid, day, key, goal))

    def bump_task(self, pid: str, key: str, now: int | None = None) -> None:
        with self.lock:
            self._bump(pid, key, now)
            self.db.commit()

    def tasks_today(self, pid: str, now: int | None = None) -> list[dict]:
        day = self._day(now)
        with self.lock:
            rows = {r["key"]: r for r in self.db.execute("SELECT key, n, claimed FROM task_progress WHERE user_id=? AND day=?", (pid, day)).fetchall()}
        return [{"key": k, "goal": g, "reward": r, "title": title, "n": rows[k]["n"] if k in rows else 0, "claimed": bool(rows[k]["claimed"]) if k in rows else False}
                for k, g, r, title in TASKS]

    def claim_task(self, pid: str, key: str, now: int | None = None) -> int:
        task = next((t for t in TASKS if t[0] == key), None)
        if not task:
            raise ValueError("topshiriq topilmadi")
        day = self._day(now)
        with self.lock:
            row = self.db.execute("SELECT n, claimed FROM task_progress WHERE user_id=? AND day=? AND key=?", (pid, day, key)).fetchone()
            if not row or row["n"] < task[1]:
                raise ValueError("topshiriq hali bajarilmagan")
            if row["claimed"]:
                raise ValueError("mukofot olingan")
            self.db.execute("UPDATE task_progress SET claimed=1 WHERE user_id=? AND day=? AND key=?", (pid, day, key))
            self.db.execute("UPDATE players SET coins=coins+?, locked=locked+? WHERE id=?", (task[2], task[2], pid))
            self.db.commit()
        return task[2]

    # --- omad g'ildiragi ---
    def spin_wheel(self, pid: str, now: int | None = None, rng=None) -> dict:
        import random as _r
        rng = rng or _r
        day = self._day(now)
        with self.lock:
            row = self.db.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("profil topilmadi")
            used = row["spin_n"] if row["spin_day"] == day else 0
            allowed = 2 if row["vip_until"] > int(now if now is not None else time.time()) else 1
            if used >= allowed:
                raise ValueError("bugungi urinishlar tugadi")
            idx = rng.choices(range(len(WHEEL)), weights=[w for _, w in WHEEL])[0]
            coins = WHEEL[idx][0]
            self.db.execute("UPDATE players SET coins=coins+?, locked=locked+?, spin_day=?, spin_n=? WHERE id=?", (coins, coins, day, used + 1, pid))
            self._bump(pid, "spin", now)
            self.db.commit()
        return {"index": idx, "coins": coins, "left": allowed - used - 1}

    def spin_info(self, row, now: int | None = None) -> dict:
        day = self._day(now)
        allowed = 2 if row["vip_until"] > int(now if now is not None else time.time()) else 1
        used = row["spin_n"] if row["spin_day"] == day else 0
        return {"left": max(0, allowed - used), "prizes": [c for c, _ in WHEEL]}

    # --- VIP (Telegram Stars) ---
    def grant_vip(self, pid: str, stars: int, charge_id: str, now: int | None = None) -> int | None:
        now = int(now if now is not None else time.time())
        with self.lock:
            cur = self.db.execute("INSERT OR IGNORE INTO payments(charge_id, user_id, pack, stars, coins, created_at) VALUES(?,?,?,?,?,?)",
                                  (charge_id, pid, "vip30", stars, 0, now))
            if cur.rowcount == 0:
                return None
            row = self.db.execute("SELECT vip_until FROM players WHERE id=?", (pid,)).fetchone()
            until = max(now, row["vip_until"] if row else 0) + VIP_DAYS * 86400
            self.db.execute("UPDATE players SET vip_until=? WHERE id=?", (until, pid))
            self._ledger(now, "in", stars, "XTR", f"vip:{charge_id[:24]}", pid, f"VIP {VIP_DAYS} kun")
            self.db.commit()
        return until

    # --- reklama (Adsgram server-to-server callback) ---
    def ad_reward(self, pid: str, now: int | None = None) -> int:
        day = self._day(now)
        with self.lock:
            row = self.db.execute("SELECT ad_day, ad_n FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("profil topilmadi")
            used = row["ad_n"] if row["ad_day"] == day else 0
            if used >= AD_CAP:
                raise ValueError("bugungi reklama limiti tugadi")
            self.db.execute("UPDATE players SET coins=coins+?, locked=locked+?, ad_day=?, ad_n=? WHERE id=?", (AD_COINS, AD_COINS, day, used + 1, pid))
            self._bump(pid, "ad", now)
            self.db.commit()
        return AD_COINS

    # --- sezon (1.5 oy): ball = XP + ochko, 1-3 o'rinlarga sovrin ---
    @staticmethod
    def season_id(now: int | None = None) -> int:
        start = datetime.strptime(SEASON_START, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        start_day = (int(start.timestamp())) // 86400
        return max(0, (Store._day(now) - start_day) // SEASON_DAYS)

    def season_left(self, now: int | None = None) -> int:
        now = int(now if now is not None else time.time())
        start = datetime.strptime(SEASON_START, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        end_day = int(start.timestamp()) // 86400 + (self.season_id(now) + 1) * SEASON_DAYS
        return max(0, end_day * 86400 - TZ_SHIFT - now)

    def _season_add(self, pid: str, points: int, won: bool, now: int | None = None) -> None:
        self.db.execute("INSERT INTO season_scores(user_id, season, score, wins, games) VALUES(?,?,?,?,1) "
                        "ON CONFLICT(user_id, season) DO UPDATE SET score=score+?, wins=wins+?, games=games+1",
                        (pid, self.season_id(now), points, 1 if won else 0, points, 1 if won else 0))

    def season_top(self, season: int | None = None, n: int = 10, now: int | None = None) -> list[dict]:
        season = self.season_id(now) if season is None else season
        with self.lock:
            rows = self.db.execute("SELECT p.id, p.name, p.photo, p.owned, p.equip, s.score, s.wins, s.games FROM season_scores s JOIN players p ON p.id=s.user_id "
                                   "WHERE s.season=? ORDER BY s.score DESC, s.wins DESC, p.name LIMIT ?", (season, n)).fetchall()
        out = []
        for r in rows:
            _, eq = self._owned_equip(r)
            out.append({"id": r["id"], "name": r["name"], "photo": r["photo"], "score": r["score"], "wins": r["wins"], "games": r["games"],
                        "frame": eq["frame"], "title": eq["title"], "nfx": eq["name"]})
        return out

    def season_me(self, pid: str, now: int | None = None) -> dict:
        season = self.season_id(now)
        with self.lock:
            row = self.db.execute("SELECT score, wins, games FROM season_scores WHERE user_id=? AND season=?", (pid, season)).fetchone()
            rank = (1 + self.db.execute("SELECT COUNT(*) FROM season_scores WHERE season=? AND score>?", (season, row["score"])).fetchone()[0]) if row else None
        return {"score": row["score"] if row else 0, "wins": row["wins"] if row else 0, "games": row["games"] if row else 0, "rank": rank}

    def finalize_due_seasons(self, now: int | None = None) -> list[int]:
        """Tugagan sezonlarning 1-3 o'rinlarini sovrin jadvaliga yozadi (admin tasdiqlagach beriladi). Yangi yopilgan sezonlar ro'yxati."""
        cur_id = self.season_id(now)
        done = int(self.get_setting("season_final") or -1)
        out = []
        for sid in range(done + 1, cur_id):
            top = self.season_top(sid, 3)
            with self.lock:
                for i, r in enumerate(top):
                    self.db.execute("INSERT OR IGNORE INTO season_prizes(season, place, user_id, coins) VALUES(?,?,?,?)", (sid, i + 1, r["id"], SEASON_PRIZES[i]))
                self.db.commit()
            out.append(sid)
        if cur_id - 1 > done:
            self.set_setting("season_final", str(cur_id - 1))
        return out

    def season_prizes(self, season: int, pending_only: bool = False) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT * FROM season_prizes WHERE season=?" + (" AND status='pending'" if pending_only else "") + " ORDER BY place", (season,)).fetchall()
        return [dict(r) for r in rows]

    def pay_season(self, season: int, ok: bool = True) -> list[dict]:
        """Admin: sezon sovrinlarini beradi (oddiy tanga, yechilishi mumkin) yoki bekor qiladi. Berilganlar ro'yxati."""
        prizes = self.season_prizes(season, pending_only=True)
        with self.lock:
            for p in prizes:
                self.db.execute("UPDATE season_prizes SET status=? WHERE season=? AND place=?", ("paid" if ok else "cancelled", season, p["place"]))
                if ok:
                    self.db.execute("UPDATE players SET coins=coins+? WHERE id=?", (p["coins"], p["user_id"]))
            self.db.commit()
        return prizes if ok else []

    # --- haftalik reyting ---
    @staticmethod
    def week_id(now: int | None = None) -> int:
        return (Store._day(now) + 3) // 7          # dushanbadan boshlanadi (O'zbekiston vaqti)

    def _weekly_win(self, pid: str, now: int | None = None) -> None:
        self.db.execute("INSERT INTO weekly(user_id, week, wins) VALUES(?,?,1) ON CONFLICT(user_id, week) DO UPDATE SET wins=wins+1", (pid, self.week_id(now)))

    def weekly_top(self, week: int | None = None, n: int = 10, now: int | None = None) -> list[dict]:
        week = self.week_id(now) if week is None else week
        with self.lock:
            rows = self.db.execute("SELECT p.id, p.name, p.photo, p.owned, p.equip, w.wins FROM weekly w JOIN players p ON p.id=w.user_id WHERE w.week=? ORDER BY w.wins DESC, p.name LIMIT ?", (week, n)).fetchall()
        out = []
        for r in rows:
            _, eq = self._owned_equip(r)
            out.append({"id": r["id"], "name": r["name"], "photo": r["photo"], "wins": r["wins"], "frame": eq["frame"], "title": eq["title"], "nfx": eq["name"]})
        return out

    def week_left(self, now: int | None = None) -> int:
        now = int(now if now is not None else time.time())
        end_day = (self.week_id(now) + 1) * 7 - 3
        return max(0, end_day * 86400 - TZ_SHIFT - now)

    # --- eslatmalar (kunlik bonus eslatmasi) ---
    def reminder_candidates(self, limit: int = 100, now: int | None = None) -> list[dict]:
        day = self._day(now)
        with self.lock:
            rows = self.db.execute(
                "SELECT p.id, p.lang FROM players p JOIN starts s ON s.user_id=p.id WHERE p.remind=1 AND p.remind_day<>? AND p.daily_day<>? AND COALESCE(p.games,0)+COALESCE(p.bot_games,0) > 0 LIMIT ?", (day, day, limit)).fetchall()
        return [{"id": r["id"], "lang": r["lang"] or "uz"} for r in rows]

    def mark_reminded(self, pid: str, off: bool = False, now: int | None = None) -> None:
        with self.lock:
            self.db.execute("UPDATE players SET remind_day=?, remind=? WHERE id=?", (self._day(now), 0 if off else 1, pid))
            self.db.commit()

    def set_remind(self, pid: str, on: bool) -> None:
        with self.lock:
            self.db.execute("UPDATE players SET remind=? WHERE id=?", (1 if on else 0, pid))
            self.db.commit()

    # --- taklif sifati (soxta akkauntlarni aniqlash) ---
    def referral_quality(self, pid: str) -> list[tuple[str, int]]:
        with self.lock:
            rows = self.db.execute("SELECT a.user_id, COALESCE(p.games,0)+COALESCE(p.bot_games,0) AS n FROM attribution a LEFT JOIN players p ON p.id=a.user_id "
                                   "WHERE a.referrer=? AND a.paid=1", (pid,)).fetchall()
        return [(r["user_id"], r["n"]) for r in rows]

    # --- til ---
    def get_lang(self, pid: str) -> str | None:
        with self.lock:
            row = self.db.execute("SELECT lang FROM players WHERE id=?", (pid,)).fetchone()
        return (row["lang"] or None) if row else None

    def set_lang(self, pid: str, lang: str) -> None:
        if lang not in ("uz", "ru", "en"):
            raise ValueError("til noto'g'ri")
        with self.lock:
            self.db.execute("UPDATE players SET lang=? WHERE id=?", (lang, pid))
            self.db.commit()

    # --- kunlik bonus ---
    @staticmethod
    def _day(now: int | None = None) -> int:
        return (int(now if now is not None else time.time()) + TZ_SHIFT) // 86400

    def daily_info(self, row, now: int | None = None) -> dict:
        today = self._day(now)
        last, streak = row["daily_day"], row["daily_streak"]
        ready = last != today
        cur = streak if last == today - 1 or last == today else 0      # uzilgan bo'lsa, qaytadan
        nxt = cur + 1 if ready else cur
        amount = DAILY[(max(nxt, 1) - 1) % len(DAILY)] * (2 if row["vip_until"] > int(now if now is not None else time.time()) else 1)
        return {"ready": ready, "streak": cur, "next": amount if ready else 0}

    def claim_daily(self, pid: str, now: int | None = None) -> dict:
        today = self._day(now)
        with self.lock:
            row = self.db.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("profil topilmadi")
            if row["daily_day"] == today:
                raise ValueError("bugungi bonus olingan")
            streak = row["daily_streak"] + 1 if row["daily_day"] == today - 1 else 1
            coins = DAILY[(streak - 1) % len(DAILY)]
            if row["vip_until"] > int(now if now is not None else time.time()):
                coins *= 2                                                # VIP: kunlik bonus ikki baravar
            self._bump(pid, "daily", now)
            self.db.execute("UPDATE players SET coins=coins+?, daily_day=?, daily_streak=? WHERE id=?", (coins, today, streak, pid))
            self.db.commit()
        return {"coins": coins, "streak": streak}

    # --- do'kon ---
    def _owned_equip(self, row) -> tuple[set, dict]:
        owned = set(filter(None, (row["owned"] or "").split(","))) | shop.FREE
        equip = dict(shop.DEFAULTS)
        for it in filter(None, (row["equip"] or "").split(",")):
            item = shop.BY_ID.get(it)
            if item and it in owned:
                equip[item["cat"]] = it
        return owned, equip

    def buy(self, pid: str, item_id: str) -> None:
        item = shop.BY_ID.get(item_id)
        if not item:
            raise ValueError("buyum topilmadi")
        with self.lock:
            row = self.db.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("profil topilmadi")
            owned, _ = self._owned_equip(row)
            if item_id in owned:
                raise ValueError("bu buyum sizda bor")
            if row["coins"] < item["price"]:
                raise ValueError(f"tanga yetmaydi (kerak: {item['price']})")
            owned.add(item_id)
            paid, locked = self._spend_split(row, item["price"])
            self.db.execute("UPDATE players SET coins=coins-?, paid=?, locked=?, owned=? WHERE id=?",
                            (item["price"], paid, locked, ",".join(sorted(owned - shop.FREE)), pid))
            self.db.commit()

    def sell(self, pid: str, item_id: str) -> int:
        """Sotib olingan buyumni narxining yarmiga qaytarib sotadi. Qaytgan tanga miqdorini beradi."""
        item = shop.BY_ID.get(item_id)
        if not item:
            raise ValueError("buyum topilmadi")
        if item_id in shop.FREE:
            raise ValueError("bepul buyumni sotib bo'lmaydi")
        with self.lock:
            row = self.db.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("profil topilmadi")
            owned, equip = self._owned_equip(row)
            if item_id not in owned:
                raise ValueError("bu buyum sizda yo'q")
            owned.discard(item_id)
            if equip.get(item["cat"]) == item_id:
                equip[item["cat"]] = shop.DEFAULTS[item["cat"]]   # kiyilgan bo'lsa, standartga qaytadi
            back = shop.sell_price(item)
            self.db.execute("UPDATE players SET coins=coins+?, owned=?, equip=? WHERE id=?",
                            (back, ",".join(sorted(owned - shop.FREE)), ",".join(equip.values()), pid))
            self.db.commit()
        return back

    def equip(self, pid: str, item_id: str) -> None:
        item = shop.BY_ID.get(item_id)
        if not item:
            raise ValueError("buyum topilmadi")
        with self.lock:
            row = self.db.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                raise ValueError("profil topilmadi")
            owned, equip = self._owned_equip(row)
            if item_id not in owned:
                raise ValueError("avval sotib oling")
            equip[item["cat"]] = item_id
            self.db.execute("UPDATE players SET equip=? WHERE id=?", (",".join(v for v in equip.values()), pid))
            self.db.commit()

    def deco(self, pid: str) -> dict:
        """Boshqalar ko'radigan bezaklar: ramka va unvon."""
        with self.lock:
            row = self.db.execute("SELECT owned, equip FROM players WHERE id=?", (pid,)).fetchone()
        if not row:
            return {}
        _, eq = self._owned_equip(row)
        return {"frame": eq["frame"], "title": eq["title"], "nfx": eq["name"], "aura": eq["aura"], "fx": eq["fx"]}

    def profile(self, pid: str) -> dict:
        with self.lock:
            row = self.db.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                return {}
            p = dict(row)
            p["rank"] = 1 + self.db.execute("SELECT COUNT(*) FROM players WHERE wins > ?", (p["wins"],)).fetchone()[0]
        owned, equip = self._owned_equip(p)
        p["owned"], p["equip"] = sorted(owned), equip
        p["emojis"] = [e for it in shop.ITEMS if it["cat"] == "emoji" and it["id"] in owned for e in it["emojis"]]
        p["daily"] = self.daily_info(p)
        p["vip"] = p["vip_until"] > int(time.time())
        p["spin"] = self.spin_info(p)
        p["referrals"] = self.referrals(pid)
        p["level"] = 1 + p["xp"] // LEVEL_XP
        p["xp_in"] = p["xp"] % LEVEL_XP
        p["xp_need"] = LEVEL_XP
        return p

    def _pair_multipliers(self, humans: list[str], now: int | None = None) -> dict:
        """Bir kunda bir xil raqib bilan o'ynalgan o'yinlarni sanaydi. Har o'yinchi uchun mukofot ko'paytirgichi: 1 / 0.5 / 0."""
        day = self._day(now)
        worst = {p: 0 for p in humans}
        for i, a in enumerate(humans):
            for b in humans[i + 1:]:
                x, y = sorted((a, b))
                self.db.execute("INSERT INTO pair_games(a, b, day, n) VALUES(?,?,?,1) ON CONFLICT(a, b, day) DO UPDATE SET n=n+1", (x, y, day))
                n = self.db.execute("SELECT n FROM pair_games WHERE a=? AND b=? AND day=?", (x, y, day)).fetchone()[0]
                worst[a] = max(worst[a], n); worst[b] = max(worst[b], n)
        return {p: (1.0 if n <= PAIR_FULL else 0.5 if n <= PAIR_HALF else 0.0) for p, n in worst.items()}

    def pair_max(self, pid: str, now: int | None = None) -> int:
        """Bugun shu odamning bir xil raqib bilan eng ko'p o'ynagan o'yinlari soni (admin uchun)."""
        with self.lock:
            r = self.db.execute("SELECT MAX(n) FROM pair_games WHERE (a=? OR b=?) AND day=?", (pid, pid, self._day(now))).fetchone()
        return r[0] or 0

    @staticmethod
    def _spend_split(row, amount: int) -> tuple[int, int]:
        """Sarflashda avval sotib olingan ('paid'), keyin faqat do'konda yuradigan ('locked') tangalar ishlatiladi."""
        paid = max(0, row["paid"] - amount)
        rest = amount - (row["paid"] - paid)
        return paid, max(0, row["locked"] - rest)

    def balance(self, pid: str) -> int:
        with self.lock:
            row = self.db.execute("SELECT coins FROM players WHERE id=?", (pid,)).fetchone()
        return row["coins"] if row else 0

    def charge_stake(self, pid: str, amount: int) -> None:
        """Tikish: tanga yechiladi (avval sotib olingan 'locked' tangalardan). Yetmasa ValueError."""
        with self.lock:
            row = self.db.execute("SELECT coins, locked, paid FROM players WHERE id=?", (pid,)).fetchone()
            if not row or row["coins"] < amount:
                raise ValueError("tanga yetmaydi")
            paid, locked = self._spend_split(row, amount)
            self.db.execute("UPDATE players SET coins=coins-?, paid=?, locked=? WHERE id=?", (amount, paid, locked, pid))
            self.db.commit()

    # --- surilish dueli ---
    def _fit_log(self, pid: str, ex: str, reps: int, won: bool, now: int | None = None) -> None:
        """Mashq statistikasi: eng yaxshi natija, haftalik takrorlar, kunlik topshiriqlar (qulf olingan holatda chaqiriladi)."""
        self.db.execute("INSERT INTO fit_best(user_id, ex, best, total) VALUES(?,?,?,?) ON CONFLICT(user_id, ex) DO UPDATE SET best=MAX(best, ?), total=total+?",
                        (pid, ex, reps, reps, reps, reps))
        day = self._day(now)
        self.db.execute("INSERT INTO fit_day(user_id, day, n) VALUES(?,?,1) ON CONFLICT(user_id, day) DO UPDATE SET n=n+1", (pid, day))
        counted = self.db.execute("SELECT n FROM fit_day WHERE user_id=? AND day=?", (pid, day)).fetchone()["n"] <= pushup.COUNTED_PER_DAY
        if counted:       # turnirga kuniga cheklangan miqdordagina duel hisoblanadi
            self.db.execute("INSERT INTO fit_weekly(user_id, week, reps, duels) VALUES(?,?,?,1) ON CONFLICT(user_id, week) DO UPDATE SET reps=reps+?, duels=duels+1",
                            (pid, self.week_id(now), reps, reps))
        self._bump(pid, "fit3", now)
        if won:
            self._bump(pid, "fitwin", now)

    def pushup_info(self, pid: str) -> dict:
        with self.lock:
            r = self.db.execute("SELECT * FROM pushups WHERE user_id=?", (pid,)).fetchone()
            bests = {x["ex"]: x["best"] for x in self.db.execute("SELECT ex, best FROM fit_best WHERE user_id=?", (pid,)).fetchall()}
        d = dict(r) if r else {"elo": pushup.START_ELO, "games": 0, "wins": 0, "best": 0, "total": 0}
        legacy = not bests and d["games"] > 0      # eski bazada faqat surilish bor edi
        for ex in pushup.EXERCISES:
            bests.setdefault(ex, d["best"] if legacy and ex == "pushup" else 0)
        return {"elo": d["elo"], "games": d["games"], "wins": d["wins"], "best": d["best"], "total": d["total"], "bests": bests, "league": pushup.league(d["elo"])}

    def finalize_fit_weeks(self, now: int | None = None) -> list[dict]:
        """Tugagan haftalarning turnir sovrinlarini beradi (bir marta). Sovrin 'locked' tanga: do'konda ishlatiladi, pulga yechilmaydi."""
        cur = self.week_id(now)
        given = []
        with self.lock:
            weeks = [r[0] for r in self.db.execute("SELECT DISTINCT week FROM fit_weekly WHERE week<?", (cur,)).fetchall()]
            for wk in weeks:
                if self.db.execute("SELECT 1 FROM settings WHERE key=?", (f"fit_final_{wk}",)).fetchone():
                    continue
                rows = self.db.execute("SELECT user_id, reps FROM fit_weekly WHERE week=? AND duels>=? ORDER BY reps DESC, duels ASC LIMIT ?",
                                       (wk, pushup.MIN_DUELS, len(pushup.PRIZES))).fetchall()
                for place, r in enumerate(rows, 1):
                    coins = pushup.PRIZES[place - 1]
                    self.db.execute("INSERT OR IGNORE INTO fit_prizes(week, place, user_id, coins, reps) VALUES(?,?,?,?,?)", (wk, place, r["user_id"], coins, r["reps"]))
                    self.db.execute("UPDATE players SET coins=coins+?, locked=locked+? WHERE id=?", (coins, coins, r["user_id"]))
                    given.append({"week": wk, "place": place, "user_id": r["user_id"], "coins": coins})
                self.db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?, '1')", (f"fit_final_{wk}",))
            self.db.commit()
        return given

    def fit_last_prizes(self, now: int | None = None) -> dict:
        """Oxirgi tugagan turnir g'oliblari."""
        with self.lock:
            r = self.db.execute("SELECT MAX(week) FROM fit_prizes").fetchone()[0]
            if r is None:
                return {"week": None, "rows": []}
            rows = self.db.execute("SELECT f.place, f.coins, f.reps, p.id, p.name, p.photo FROM fit_prizes f JOIN players p ON p.id=f.user_id WHERE f.week=? ORDER BY f.place", (r,)).fetchall()
        return {"week": r, "rows": [dict(x) for x in rows]}

    def pushup_weekly(self, n: int = 10, now: int | None = None) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT p.id, p.name, p.photo, w.reps, w.duels FROM fit_weekly w JOIN players p ON p.id=w.user_id WHERE w.week=? ORDER BY w.reps DESC, p.name LIMIT ?",
                                   (self.week_id(now), n)).fetchall()
        return [dict(r) for r in rows]

    def pushup_finish(self, pid: str, reps: int, boss: dict, now: int | None = None, ex: str = "pushup") -> dict:
        """Duel tugadi: ELO, tanga va XP. Kuniga DAILY_REWARDED tagacha duel mukofot beradi (keyin faqat ELO)."""
        reps = max(0, min(int(reps), pushup.max_reps(ex)))
        res = pushup.outcome(reps, boss["reps"])
        score = {"win": 1.0, "draw": 0.5, "lose": 0.0}[res]
        day = self._day(now)
        with self.lock:
            r = self.db.execute("SELECT * FROM pushups WHERE user_id=?", (pid,)).fetchone()
            elo = r["elo"] if r else pushup.START_ELO
            day_n = r["day_n"] if r and r["day"] == day else 0
            delta = pushup.elo_delta(elo, boss["elo"], score)
            new = max(0, elo + delta)
            rewarded = day_n < pushup.DAILY_REWARDED
            coins, xp = (pushup.WIN_COINS, pushup.WIN_XP) if res == "win" else (pushup.LOSE_COINS, pushup.LOSE_XP)
            if res == "draw":
                coins, xp = (pushup.WIN_COINS + pushup.LOSE_COINS) // 2, (pushup.WIN_XP + pushup.LOSE_XP) // 2
            if not rewarded:
                coins = xp = 0
            self.db.execute(
                "INSERT INTO pushups(user_id, elo, games, wins, best, total, day, day_n) VALUES(?,?,?,?,?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET elo=?, games=games+1, wins=wins+?, best=MAX(best, ?), total=total+?, day=?, day_n=?",
                (pid, new, 1, 1 if res == "win" else 0, reps, reps, day, day_n + 1,
                 new, 1 if res == "win" else 0, reps, reps, day, day_n + 1))
            if coins or xp:
                self.db.execute("UPDATE players SET coins=coins+?, xp=xp+? WHERE id=?", (coins, xp, pid))
            self._fit_log(pid, ex, reps, res == "win", now)
            self.db.commit()
        info = self.pushup_info(pid)
        return {"result": res, "reps": reps, "boss_reps": boss["reps"], "delta": new - elo, "coins": coins, "xp": xp,
                "rewarded": rewarded, "elo": new, "league": info["league"], "old_league": pushup.league(elo)}

    def duel_settle(self, a: str, b: str, ra: int, rb: int, stake: int, now: int | None = None, ex: str = "pushup") -> dict:
        """1vs1 duel tugadi: ELO ikkalasiga, tikish g'olibga (yutuq 'locked': pulga yechilmaydi), durangda qaytariladi."""
        cap = pushup.max_reps(ex)
        ra, rb = max(0, min(int(ra), cap)), max(0, min(int(rb), cap))
        day = self._day(now)
        out = {}
        with self.lock:
            elo = {}
            for pid in (a, b):
                r = self.db.execute("SELECT elo FROM pushups WHERE user_id=?", (pid,)).fetchone()
                elo[pid] = r["elo"] if r else pushup.START_ELO
            for pid, mine, theirs, opp in ((a, ra, rb, b), (b, rb, ra, a)):
                res = pushup.outcome(mine, theirs)
                score = {"win": 1.0, "draw": 0.5, "lose": 0.0}[res]
                new = max(0, elo[pid] + pushup.elo_delta(elo[pid], elo[opp], score))
                w = 1 if res == "win" else 0
                self.db.execute(
                    "INSERT INTO pushups(user_id, elo, games, wins, best, total, day, day_n) VALUES(?,?,?,?,?,?,?,0) "
                    "ON CONFLICT(user_id) DO UPDATE SET elo=?, games=games+1, wins=wins+?, best=MAX(best, ?), total=total+?",
                    (pid, new, 1, w, mine, mine, day, new, w, mine, mine))
                payout = 0
                if stake and res == "win":
                    payout = stake * 2
                elif stake and res == "draw":
                    payout = stake
                if payout:
                    self.db.execute("UPDATE players SET coins=coins+?, locked=locked+? WHERE id=?", (payout, payout, pid))
                self._fit_log(pid, ex, mine, res == "win", now)
                out[pid] = {"result": res, "reps": mine, "opp_reps": theirs, "delta": new - elo[pid], "elo": new, "stake": stake,
                            "payout": payout, "league": pushup.league(new), "old_league": pushup.league(elo[pid])}
            self.db.commit()
        return out

    def pushup_top(self, n: int = 10) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT p.id, p.name, p.photo, u.elo, u.best, u.wins FROM pushups u JOIN players p ON p.id=u.user_id "
                                   "WHERE u.games>0 ORDER BY u.elo DESC, u.best DESC LIMIT ?", (n,)).fetchall()
        return [dict(r, league=pushup.league(r["elo"])["name"]) for r in rows]

    def record_game(self, winner: str, players: list[str], left: list[str] = (), vs_bots: bool = False, stake: int = 0,
                    placing: list[str] | None = None) -> dict:
        """O'yin tugadi. players: oxirigacha o'ynaganlar (faqat odamlar), left: chiqib ketganlar.
        vs_bots: xonada botlar bor edi: kam mukofot, g'alaba reytingga yozilmaydi.
        placing: do'stlar xonasi (bir nechta o'rin): 1-, 2-, 3-... o'rinlar tartibida; mukofot o'ringa qarab kamayadi."""
        rewards = {}
        ranked = bool(placing) and len(placing) >= 2 and not vs_bots
        n_pl = len(placing) if ranked else 0
        with self.lock:
            mult = {} if vs_bots else self._pair_multipliers(list(players) + list(left))
            for pid in players:
                m = mult.get(pid, 1.0)
                place = (placing.index(pid) + 1 if pid in placing else n_pl) if ranked else (1 if pid == winner else 0)
                won = place == 1 and m > 0            # mukofotsiz o'yinda g'alaba hisobga olinmaydi
                if vs_bots:
                    coins, xp = (BOT_WIN_COINS, BOT_WIN_XP) if won else (BOT_PLAY_COINS, BOT_PLAY_XP)
                    self.db.execute(
                        "UPDATE players SET bot_games=bot_games+1, bot_wins=bot_wins+?, coins=coins+?, xp=xp+? WHERE id=?",
                        (1 if won else 0, coins, xp, pid),
                    )
                else:
                    if ranked:   # o'ringa qarab: 1-o'rin eng ko'p, har keyingisi kamroq
                        coins = max(PLAY_COINS, WIN_COINS * (n_pl - place + 1) // n_pl)
                        xp = max(PLAY_XP, WIN_XP * (n_pl - place + 1) // n_pl)
                    else:
                        coins, xp = (WIN_COINS, WIN_XP) if pid == winner else (PLAY_COINS, PLAY_XP)
                    coins, xp = int(coins * m), int(xp * m)
                    if won:
                        self.db.execute(
                            "UPDATE players SET games=games+1, wins=wins+1, streak=streak+1, "
                            "best_streak=MAX(best_streak, streak+1), coins=coins+?, xp=xp+? WHERE id=?",
                            (coins, xp, pid),
                        )
                    else:
                        self.db.execute(
                            "UPDATE players SET games=games+1, streak=0, coins=coins+?, xp=xp+? WHERE id=?",
                            (coins, xp, pid),
                        )
                rewards[pid] = {"coins": coins, "xp": xp}
                if ranked:
                    rewards[pid]["place"] = place
                if m < 1:
                    rewards[pid]["reduced"] = True        # bir xil raqib bilan ko'p o'ynagani uchun mukofot kamaytirildi
                self._bump(pid, "play3")
                if not vs_bots:
                    self._season_add(pid, int((xp + (SEASON_WIN_POINTS if won else SEASON_PLAY_POINTS)) * m), won)
                    self._bump(pid, "pvp1")
                if won:
                    self._bump(pid, "win1")
                    if not vs_bots and m == 1.0:
                        self._weekly_win(pid)
            for pid in left:
                if not vs_bots:
                    self.db.execute("UPDATE players SET games=games+1, streak=0 WHERE id=?", (pid,))
                rewards[pid] = {"coins": 0, "xp": 0}
            if stake:
                # Tikish: tikilgan tanga o'yin boshida yechilgan. Yutuq 'locked': pulga yechilmaydi (qimor bo'lmasligi uchun).
                humans = list(players) + list(left)
                for pid in humans:
                    rewards.setdefault(pid, {"coins": 0, "xp": 0})["stake"] = stake
                if vs_bots:
                    winners = {winner: int(stake * 1.5)} if winner in humans else {}
                elif ranked:     # 2 kishi: hammasi g'olibga; 3+: 1-o'rin 50%, 2-o'rin 30%, 3-o'rin 20%
                    pot = stake * len(humans)
                    split = [1.0] if len(placing) == 2 else [0.5, 0.3, 0.2]
                    winners = {p: int(pot * share) for p, share in zip(placing, split) if p in humans}
                else:
                    winners = {winner: stake * len(humans)} if winner in humans else {}
                for pid, payout in winners.items():
                    self.db.execute("UPDATE players SET coins=coins+?, locked=locked+? WHERE id=?", (payout, payout, pid))
                    rewards[pid]["stake_win"] = payout
            self.db.commit()
        return rewards

    def top(self, n: int = 10) -> list[dict]:
        with self.lock:
            rows = self.db.execute(
                "SELECT id, name, photo, wins, games, owned, equip FROM players WHERE games > 0 "
                "ORDER BY wins DESC, games ASC, name ASC LIMIT ?", (n,)
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            _, eq = self._owned_equip(r)
            d.pop("owned"); d.pop("equip")
            d["frame"], d["title"], d["nfx"] = eq["frame"], eq["title"], eq["name"]
            out.append(d)
        return out

    # --- zaxira nusxa ---
    def backup(self, dest: str) -> str:
        """Ishlayotgan bazaning butun nusxasini xavfsiz (SQLite backup API) saqlaydi."""
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        tmp = dest + ".tmp"
        out = sqlite3.connect(tmp)
        try:
            with self.lock:
                self.db.backup(out)
        finally:
            out.close()
        os.replace(tmp, dest)
        return dest


def prune_backups(folder: str, keep: int = 20):
    """Eng yangi `keep` ta nusxani qoldiradi."""
    files = sorted(Path(folder).glob("uno-*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in files[keep:]:
        old.unlink(missing_ok=True)
