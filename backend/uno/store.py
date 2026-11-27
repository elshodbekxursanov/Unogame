"""O'yinchilar statistikasi (SQLite): g'alabalar, seriya, tanga, daraja."""
import os
import sqlite3
import threading

LEVEL_XP = 1000
WIN_COINS, PLAY_COINS = 100, 20
WIN_XP, PLAY_XP = 120, 40


class Store:
    def __init__(self, path: str | None = None):
        path = path or os.getenv("DB_PATH", "data/uno.db")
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
            self.db.commit()

    def touch(self, pid: str, name: str, photo: str | None = None):
        with self.lock:
            self.db.execute(
                "INSERT INTO players(id, name, photo) VALUES(?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, photo=COALESCE(excluded.photo, photo)",
                (pid, name, photo),
            )
            self.db.commit()

    def profile(self, pid: str) -> dict:
        with self.lock:
            row = self.db.execute("SELECT * FROM players WHERE id=?", (pid,)).fetchone()
            if not row:
                return {}
            p = dict(row)
            p["rank"] = 1 + self.db.execute("SELECT COUNT(*) FROM players WHERE wins > ?", (p["wins"],)).fetchone()[0]
        p["level"] = 1 + p["xp"] // LEVEL_XP
        p["xp_in"] = p["xp"] % LEVEL_XP
        p["xp_need"] = LEVEL_XP
        return p

    def record_game(self, winner: str, players: list[str], left: list[str] = ()) -> dict:
        """O'yin tugadi. players: oxirigacha o'ynaganlar, left: chiqib ketganlar (mukofotsiz)."""
        rewards = {}
        with self.lock:
            for pid in players:
                if pid == winner:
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
                self.db.execute("UPDATE players SET games=games+1, streak=0 WHERE id=?", (pid,))
                rewards[pid] = {"coins": 0, "xp": 0}
            self.db.commit()
        return rewards

    def top(self, n: int = 10) -> list[dict]:
        with self.lock:
            rows = self.db.execute(
                "SELECT id, name, photo, wins, games FROM players WHERE games > 0 "
                "ORDER BY wins DESC, games ASC, name ASC LIMIT ?", (n,)
            ).fetchall()
        return [dict(r) for r in rows]
