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
