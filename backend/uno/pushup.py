"""Surilish (push-up) dueli: 30 soniya, kamera hisoblaydi, raqib: «Boss» (server tanlaydi).
Sof mantiq: ELO, daraja (liga) va Boss natijasi. Bazaga yozish: Store.pushup_finish."""
import math
import random

DURATION = 30            # soniya
MAX_REPS = 70            # surilish: 30 soniyada bundan ko'pi bo'lmaydi (soxta natijadan himoya)
# Mashqlar: max - 30 soniyadagi eng ko'p son, base/slope - Boss kuchi (ELO'ga qarab), gap - ikki takror orasidagi eng kam vaqt
EXERCISES = {
    "pushup": {"max": 70, "base": 8, "slope": 28, "gap": 0.3},
    "squat": {"max": 80, "base": 10, "slope": 26, "gap": 0.3},
    "jack": {"max": 110, "base": 20, "slope": 18, "gap": 0.25},
}


def ex_ok(ex) -> str:
    ex = str(ex or "pushup")
    if ex not in EXERCISES:
        raise ValueError("noma'lum mashq")
    return ex


def max_reps(ex: str = "pushup") -> int:
    return EXERCISES[ex]["max"]
START_ELO = 1300
K = 24
DAILY_REWARDED = 10      # kuniga nechta duel mukofot beradi (fermadan himoya)
WIN_COINS, WIN_XP = 40, 60
LOSE_COINS, LOSE_XP = 10, 20

# (eng kam ELO, nom) o'sish tartibida
LEAGUES = [(0, "Rookie"), (1200, "Vanguard"), (1400, "Elite"), (1600, "Master"), (1800, "Legend")]
BOSS_NAMES = ["The Boss", "Iron Mike", "Titan", "Spartan", "Hulk", "Atlas"]


def league(elo: int) -> dict:
    """Daraja, undagi LP (0-99) va keyingi darajagacha qolgan ELO."""
    idx = max(i for i, (lo, _) in enumerate(LEAGUES) if elo >= lo)
    lo, name = LEAGUES[idx]
    nxt = LEAGUES[idx + 1][0] if idx + 1 < len(LEAGUES) else None
    lp = min(99, int((elo - lo) / (nxt - lo) * 100)) if nxt else min(99, max(0, elo - lo) // 10)
    return {"name": name, "idx": idx, "lp": lp, "next": nxt}


def expected(a: int, b: int) -> float:
    return 1 / (1 + 10 ** ((b - a) / 400))


def elo_delta(me: int, boss: int, score: float) -> int:
    """score: 1 yutuq, 0.5 durang, 0 yutqazish."""
    return round(K * (score - expected(me, boss)))


def make_boss(elo: int, rng: random.Random | None = None, ex: str = "pushup") -> dict:
    """Boss: o'yinchi ELO'siga yaqin (biroz kuchliroq bo'lishi mumkin). reps: 30 soniyadagi natijasi,
    times: har bir surilish qaysi soniyada bo'lishi (ekranda jonli sanash uchun)."""
    rng = rng or random
    b_elo = max(900, elo + rng.randint(-80, 140))
    e = EXERCISES[ex]
    reps = int(max(6, min(e["max"] - 20, round(e["base"] + (b_elo - 900) / e["slope"] + rng.gauss(0, 2)))))
    # surilishlar bir tekis, biroz notekis oraliqda
    times, t = [], 1.0
    step = (DURATION - 2.0) / reps
    for _ in range(reps):
        t += step * rng.uniform(0.7, 1.3)
        times.append(round(min(t, DURATION - 0.2), 2))
    times.sort()
    return {"name": rng.choice(BOSS_NAMES), "elo": b_elo, "reps": len(times), "times": times}


def outcome(me_reps: int, boss_reps: int) -> str:
    return "win" if me_reps > boss_reps else "draw" if me_reps == boss_reps else "lose"


# Haftalik turnir: hafta davomida (kuniga eng ko'pi bilan COUNTED_PER_DAY ta duel hisobga olinadi) eng ko'p takror qilgan 3 kishiga sovrin.
import os as _os
PRIZES = tuple(int(x) for x in _os.getenv("FIT_PRIZES", "1500,1000,500").split(","))
MIN_DUELS = 3            # sovrin olish uchun haftada kamida shuncha duel
COUNTED_PER_DAY = 20     # kuniga shuncha duel turnirga hisoblanadi (fermadan himoya)
