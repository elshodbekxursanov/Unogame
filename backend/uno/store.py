"""O'yinchilar statistikasi (SQLite): g'alabalar, seriya, tanga, daraja."""
import os
import time
from datetime import datetime, timedelta, timezone
import sqlite3
import threading
from pathlib import Path

from . import shop

LEVEL_XP = 1000
WIN_COINS, PLAY_COINS = 100, 20
WIN_XP, PLAY_XP = 120, 40
# Botlarga qarshi o'yin reytingni buzmasligi uchun: kamroq mukofot va alohida hisob
BOT_WIN_COINS, BOT_PLAY_COINS = 60, 15
BOT_WIN_XP, BOT_PLAY_XP = 60, 20
# Do'st taklifi: taklif qilingan odam birinchi o'yinini tugatgach, ikkalasi tanga oladi
REF_COINS, WELCOME_COINS, REF_CAP = 500, 200, 50
# Kunlik bonus: ketma-ket kirgan sari ko'payadi (7 kunlik davr), kun O'zbekiston vaqti bilan (UTC+5)
DAILY = [50, 60, 70, 80, 90, 100, 200]
TZ_SHIFT = 5 * 3600
# Pul yechish (haqiqiy to'lovni admin qo'lda bajaradi). Qiymatlar .env orqali o'zgaradi
WITHDRAW_RATE = int(os.getenv("WITHDRAW_RATE", "2000"))              # 1000 tanga = shuncha so'm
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
            self.db.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            # qaysi manbadan (reklama) yoki qaysi do'st taklifi bilan kelgan: birinchi marta kirgandagina yoziladi
            self.db.execute("CREATE TABLE IF NOT EXISTS attribution(user_id TEXT PRIMARY KEY, source TEXT, referrer TEXT, paid INTEGER NOT NULL DEFAULT 0)")
            self.db.execute("""CREATE TABLE IF NOT EXISTS payments(
                charge_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, pack TEXT NOT NULL, stars INTEGER NOT NULL, coins INTEGER NOT NULL, created_at INTEGER NOT NULL)""")
            # kirim-chiqim daftari (so'm, Stars alohida) va to'lov botining yuborgan xabarlari (24 soatda tozalanadi)
            self.db.execute("""CREATE TABLE IF NOT EXISTS ledger(
                id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, kind TEXT NOT NULL, amount INTEGER NOT NULL,
                currency TEXT NOT NULL DEFAULT 'UZS', ref TEXT, user_id TEXT, note TEXT)""")
            self.db.execute("CREATE TABLE IF NOT EXISTS botmsgs(chat_id INTEGER NOT NULL, message_id INTEGER NOT NULL, ts INTEGER NOT NULL)")
            self.db.execute("""CREATE TABLE IF NOT EXISTS topups(
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, pack TEXT NOT NULL, som INTEGER NOT NULL, coins INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending', receipt TEXT, created_at INTEGER NOT NULL, decided_at INTEGER)""")
            self.db.execute("""CREATE TABLE IF NOT EXISTS withdrawals(
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL, coins INTEGER NOT NULL, som INTEGER NOT NULL,
                details TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', note TEXT, created_at INTEGER NOT NULL, decided_at INTEGER)""")
            # /start bosgan har bir odam (Mini App'ni ochmasa ham): birinchi va oxirgi marta, necha marta
            self.db.execute("CREATE TABLE IF NOT EXISTS starts(user_id TEXT PRIMARY KEY, first_at INTEGER NOT NULL, last_at INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 1)")
            # eski bazalarga yangi ustunlarni qo'shamiz (ma'lumotlar saqlanadi)
            cols = {r[1] for r in self.db.execute("PRAGMA table_info(players)")}
            for col, typ in (("locked", "INTEGER NOT NULL DEFAULT 0"), ("wd_free", "INTEGER NOT NULL DEFAULT 0"), ("lang", "TEXT NOT NULL DEFAULT ''"), ("daily_day", "INTEGER NOT NULL DEFAULT 0"), ("daily_streak", "INTEGER NOT NULL DEFAULT 0"), ("owned", "TEXT NOT NULL DEFAULT ''"), ("equip", "TEXT NOT NULL DEFAULT ''")):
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
            if not me or me["n"] < 1:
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
                "INSERT INTO players(id, name, photo) VALUES(?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, photo=COALESCE(excluded.photo, photo)",
                (pid, name, photo),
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
        """To'lov o'tdi: tanga beradi. Sotib olingan tangalar 'locked' (pulga yechib bo'lmaydi, do'konda ishlatiladi).
        Bir xil to'lov ikki marta hisoblanmaydi (None)."""
        pack = shop.PACKS.get(pack_id)
        if not pack:
            raise ValueError("noma'lum paket")
        with self.lock:
            cur = self.db.execute("INSERT OR IGNORE INTO payments(charge_id, user_id, pack, stars, coins, created_at) VALUES(?,?,?,?,?,?)",
                                  (charge_id, pid, pack_id, stars, pack["coins"], int(now if now is not None else time.time())))
            if cur.rowcount == 0:
                return None
            self.db.execute("UPDATE players SET coins=coins+?, locked=locked+? WHERE id=?", (pack["coins"], pack["coins"], pid))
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
                self.db.execute("UPDATE players SET coins=coins+?, locked=locked+? WHERE id=?", (row["coins"], row["coins"], row["user_id"]))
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
                "min_som": self.withdraw_som(WITHDRAW_MIN_COINS)}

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
            row = self.db.execute("SELECT coins, locked FROM players WHERE id=?", (pid,)).fetchone()
            if not row or row["coins"] - min(row["locked"], row["coins"]) < coins:
                raise ValueError("yechish mumkin bo'lgan tanga yetmaydi (sotib olingan tangalar yechilmaydi)")
            if self.db.execute("SELECT 1 FROM withdrawals WHERE user_id=? AND status='pending'", (pid,)).fetchone():
                raise ValueError("avvalgi so'rovingiz hali ko'rib chiqilmoqda")
            som = self.withdraw_som(coins)
            self.db.execute("UPDATE players SET coins=coins-? WHERE id=?", (coins, pid))   # so'rov paytida tanga ushlab turiladi
            cur = self.db.execute("INSERT INTO withdrawals(user_id, coins, som, details, created_at) VALUES(?,?,?,?,?)",
                                  (pid, coins, som, details, int(now if now is not None else time.time())))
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
                self.db.execute("UPDATE players SET coins=coins+? WHERE id=?", (row["coins"], row["user_id"]))
            else:
                self._ledger(now, "out", row["som"], "UZS", f"withdraw#{wid}", row["user_id"], f"{row['coins']} tanga yechildi")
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
        return {"ready": ready, "streak": cur, "next": DAILY[(max(nxt, 1) - 1) % len(DAILY)] if ready else 0}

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
            locked = max(0, row["locked"] - item["price"])    # avval sotib olingan tangalar sarflanadi
            self.db.execute("UPDATE players SET coins=coins-?, locked=?, owned=? WHERE id=?",
                            (item["price"], locked, ",".join(sorted(owned - shop.FREE)), pid))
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
        p["referrals"] = self.referrals(pid)
        p["level"] = 1 + p["xp"] // LEVEL_XP
        p["xp_in"] = p["xp"] % LEVEL_XP
        p["xp_need"] = LEVEL_XP
        return p

    def balance(self, pid: str) -> int:
        with self.lock:
            row = self.db.execute("SELECT coins FROM players WHERE id=?", (pid,)).fetchone()
        return row["coins"] if row else 0

    def charge_stake(self, pid: str, amount: int) -> None:
        """Tikish: tanga yechiladi (avval sotib olingan 'locked' tangalardan). Yetmasa ValueError."""
        with self.lock:
            row = self.db.execute("SELECT coins, locked FROM players WHERE id=?", (pid,)).fetchone()
            if not row or row["coins"] < amount:
                raise ValueError("tanga yetmaydi")
            self.db.execute("UPDATE players SET coins=coins-?, locked=? WHERE id=?", (amount, max(0, row["locked"] - amount), pid))
            self.db.commit()

    def record_game(self, winner: str, players: list[str], left: list[str] = (), vs_bots: bool = False, stake: int = 0) -> dict:
        """O'yin tugadi. players: oxirigacha o'ynaganlar (faqat odamlar), left: chiqib ketganlar.
        vs_bots: xonada botlar bor edi: kam mukofot, g'alaba reytingga yozilmaydi."""
        rewards = {}
        with self.lock:
            for pid in players:
                won = pid == winner
                if vs_bots:
                    coins, xp = (BOT_WIN_COINS, BOT_WIN_XP) if won else (BOT_PLAY_COINS, BOT_PLAY_XP)
                    self.db.execute(
                        "UPDATE players SET bot_games=bot_games+1, bot_wins=bot_wins+?, coins=coins+?, xp=xp+? WHERE id=?",
                        (1 if won else 0, coins, xp, pid),
                    )
                elif won:
                    coins, xp = WIN_COINS, WIN_XP
                    self.db.execute(
                        "UPDATE players SET games=games+1, wins=wins+1, streak=streak+1, "
                        "best_streak=MAX(best_streak, streak+1), coins=coins+?, xp=xp+? WHERE id=?",
                        (coins, xp, pid),
                    )
                else:
                    coins, xp = PLAY_COINS, PLAY_XP
                    self.db.execute(
                        "UPDATE players SET games=games+1, streak=0, coins=coins+?, xp=xp+? WHERE id=?",
                        (coins, xp, pid),
                    )
                rewards[pid] = {"coins": coins, "xp": xp}
            for pid in left:
                if not vs_bots:
                    self.db.execute("UPDATE players SET games=games+1, streak=0 WHERE id=?", (pid,))
                rewards[pid] = {"coins": 0, "xp": 0}
            if stake:
                # Tikish: tikilgan tanga o'yin boshida yechilgan. G'olib yutuqni oladi; yutuq 'locked': pulga yechilmaydi (qimor bo'lmasligi uchun).
                humans = list(players) + list(left)
                payout = int(stake * 1.5) if vs_bots else stake * len(humans)
                for pid in humans:
                    rewards.setdefault(pid, {"coins": 0, "xp": 0})["stake"] = stake
                if winner in humans:
                    self.db.execute("UPDATE players SET coins=coins+?, locked=locked+? WHERE id=?", (payout, payout, winner))
                    rewards[winner]["stake_win"] = payout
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
