// Tovush va vibratsiya (sozlamalardan boshqariladi)
const tg = window.Telegram?.WebApp;
const KEY = "uno-settings";

function load() {
  try { return { sound: true, vibration: true, ...JSON.parse(localStorage.getItem(KEY) || "{}") }; }
  catch { return { sound: true, vibration: true }; }
}
export const settings = load();
export function setSetting(k, v) {
  settings[k] = v;
  try { localStorage.setItem(KEY, JSON.stringify(settings)); } catch { /* xotira yopiq */ }
}

let ctx;
function tone(freq, dur, type = "sine", vol = 0.14, delay = 0) {
  if (!settings.sound) return;
  try {
    ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
    const t = ctx.currentTime + delay;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.value = freq;
    g.gain.setValueAtTime(vol, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(ctx.destination);
    o.start(t); o.stop(t + dur + 0.02);
  } catch { /* ovoz ishlamasa, o'yin davom etadi */ }
}

export const sfx = {
  play: () => tone(520, 0.07, "triangle"),
  turn: () => { tone(660, 0.1); tone(880, 0.14, "sine", 0.14, 0.1); },
  win: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, 0.2, "triangle", 0.16, i * 0.12)),
  lose: () => { tone(330, 0.2, "sine", 0.12); tone(247, 0.3, "sine", 0.12, 0.18); },
  error: () => tone(180, 0.15, "sawtooth", 0.07),
};

export function haptic(kind = "light") {
  if (!settings.vibration) return;
  try {
    if (kind === "error") tg?.HapticFeedback?.notificationOccurred("error");
    else if (tg?.HapticFeedback) tg.HapticFeedback.impactOccurred(kind);
    else navigator.vibrate?.(kind === "error" ? 120 : 15);
  } catch { /* qurilma qo'llamaydi */ }
}
