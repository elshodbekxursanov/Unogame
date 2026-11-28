"""O'yinchilar statistikasi (SQLite): g'alabalar, seriya, tanga, daraja."""
import os
import sqlite3
import threading
from pathlib import Path

LEVEL_XP = 1000
WIN_COINS, PLAY_COINS = 100, 20
WIN_XP, PLAY_XP = 120, 40
# Botlarga qarshi o'yin reytingni buzmasligi uchun: kamroq mukofot va alohida hisob
BOT_WIN_COINS, BOT_PLAY_COINS = 40, 10
BOT_WIN_XP, BOT_PLAY_XP = 60, 20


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
            # eski bazalarga yangi ustunlarni qo'shamiz (ma'lumotlar saqlanadi)
            cols = {r[1] for r in self.db.execute("PRAGMA table_info(players)")}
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

    def record_game(self, winner: str, players: list[str], left: list[str] = (), vs_bots: bool = False) -> dict:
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
            self.db.commit()
        return rewards

    def top(self, n: int = 10) -> list[dict]:
        with self.lock:
            rows = self.db.execute(
                "SELECT id, name, photo, wins, games FROM players WHERE games > 0 "
                "ORDER BY wins DESC, games ASC, name ASC LIMIT ?", (n,)
            ).fetchall()
        return [dict(r) for r in rows]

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
