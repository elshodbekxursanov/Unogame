// Surilishlarni (push-up) poza nuqtalaridan sanash. MediaPipe Pose: 11/12 yelka, 13/14 tirsak, 15/16 bilak.
// Tirsak burchagi: qo'l to'g'ri (>UP) → bukilgan (<DOWN) → yana to'g'ri bo'lsa, 1 ta surilish.
const L = [11, 13, 15], R = [12, 14, 16];
export const UP = 150, DOWN = 105, MIN_GAP = 0.45, MIN_VIS = 0.4;

export function angle(a, b, c) {
  const v1 = [a.x - b.x, a.y - b.y], v2 = [c.x - b.x, c.y - b.y];
  const n = Math.hypot(...v1) * Math.hypot(...v2);
  if (!n) return null;
  return (Math.acos(Math.max(-1, Math.min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / n))) * 180) / Math.PI;
}

export function elbowAngle(lm) {
  const out = [];
  for (const [s, e, w] of [L, R]) {
    const p = [lm[s], lm[e], lm[w]];
    if (p.every((q) => q && (q.visibility ?? 1) >= MIN_VIS)) { const a = angle(...p); if (a != null) out.push(a); }
  }
  return out.length ? out.reduce((x, y) => x + y) / out.length : null;
}

export class RepCounter {
  constructor() { this.reps = 0; this.phase = "up"; this.ang = null; this.last = -9; }
  // lm: 33 ta nuqta, t: soniya. Qaytaradi: yangi surilish sanalsa true
  update(lm, t) {
    const raw = lm ? elbowAngle(lm) : null;
    if (raw == null) return false;
    this.ang = this.ang == null ? raw : this.ang * 0.5 + raw * 0.5;      // silliqlash
    if (this.phase === "up" && this.ang < DOWN) { this.phase = "down"; return false; }
    if (this.phase === "down" && this.ang > UP) {
      this.phase = "up";
      if (t - this.last >= MIN_GAP) { this.reps += 1; this.last = t; return true; }
    }
    return false;
  }
}

// ---- boshqa mashqlar ----
const LK = [23, 25, 27], RK = [24, 26, 28];
export const SQ_DOWN = 110, SQ_UP = 160;
const vis = (q) => q && (q.visibility ?? 1) >= MIN_VIS;

export function kneeAngle(lm) {
  const out = [];
  for (const [h, k, a] of [LK, RK]) {
    const p = [lm[h], lm[k], lm[a]];
    if (p.every(vis)) { const x = angle(...p); if (x != null) out.push(x); }
  }
  return out.length ? out.reduce((x, y) => x + y) / out.length : null;
}

// O'tirib-turish: tizza burchagi to'g'ri (>160) → bukilgan (<110) → yana to'g'ri
export class SquatCounter {
  constructor() { this.reps = 0; this.phase = "up"; this.ang = null; this.last = -9; }
  update(lm, t) {
    const raw = lm ? kneeAngle(lm) : null;
    if (raw == null) return false;
    this.ang = this.ang == null ? raw : this.ang * 0.5 + raw * 0.5;
    if (this.phase === "up" && this.ang < SQ_DOWN) { this.phase = "down"; return false; }
    if (this.phase === "down" && this.ang > SQ_UP) {
      this.phase = "up";
      if (t - this.last >= 0.5) { this.reps += 1; this.last = t; return true; }
    }
    return false;
  }
}

// Sakrash (jumping jack): qo'llar yelkadan baland va oyoqlar keng → qo'llar tushib, oyoqlar yig'ilsa, 1 ta
export class JackCounter {
  constructor() { this.reps = 0; this.phase = "closed"; this.last = -9; }
  update(lm, t) {
    if (!lm) return false;
    const [ls, rs, lw, rw, la, ra] = [lm[11], lm[12], lm[15], lm[16], lm[27], lm[28]];
    if (![ls, rs, lw, rw].every(vis)) return false;
    const width = Math.abs(ls.x - rs.x) || 0.1;
    const armsUp = lw.y < ls.y - 0.02 && rw.y < rs.y - 0.02;
    const armsDown = lw.y > ls.y + 0.1 && rw.y > rs.y + 0.1;
    const feet = vis(la) && vis(ra) ? Math.abs(la.x - ra.x) / width : null;
    const wide = feet == null ? true : feet > 1.5;          // oyoqlar ko'rinmasa, faqat qo'llarga qaraymiz
    const narrow = feet == null ? true : feet < 1.2;
    if (this.phase === "closed" && armsUp && wide) { this.phase = "open"; return false; }
    if (this.phase === "open" && armsDown && narrow) {
      this.phase = "closed";
      if (t - this.last >= 0.25) { this.reps += 1; this.last = t; return true; }
    }
    return false;
  }
}

export const makeCounter = (ex) => (ex === "squat" ? new SquatCounter() : ex === "jack" ? new JackCounter() : new RepCounter());

// Mashq ma'lumotlari: icon - SVG yo'l (24x24), tip - kadrda nima ko'rinishi kerak
export const EXERCISES = {
  pushup: { name: "Otjimaniya", icon: "M3 17h18M5 17l3-5 6-1 5 2M8 12l-1-2", tip: "Telefonni yerga qo'ying: yelka, tirsak va qo'llaringiz kadrda ko'rinsin.", full: false },
  squat: { name: "O'tirib-turish", icon: "M12 4a1.6 1.6 0 1 0 0 .01M12 7v5l-4 2v5M12 12l4 2v5", tip: "Telefonni 2 metr narida qo'ying: butun tana kadrda bo'lsin.", full: true },
  jack: { name: "Sakrash", icon: "M12 4a1.6 1.6 0 1 0 0 .01M12 7v6M5 5l7 3 7-3M12 13l-5 7M12 13l5 7", tip: "Telefonni 2 metr narida qo'ying: qo'llar va oyoqlar kadrda bo'lsin.", full: true },
};
export const EX_KEYS = ["pushup", "squat", "jack"];
