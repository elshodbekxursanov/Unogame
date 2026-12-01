// Do'kon bezaklarining ko'rinishi (id'lar backend/uno/shop.py bilan bir xil)

// ---------- joriy tanlov (karta chizish uchun) ----------
export const theme = { back: "back_classic", skin: "skin_classic", btn: "btn_default", win: "win_default" };

// ---------- stol ----------
const plain = (f, r, glow) => ({
  felt: `radial-gradient(ellipse at 50% 32%, rgba(255,255,255,.24), transparent 62%), var(--noise), radial-gradient(ellipse at center,${f[0]} 0%,${f[1]} 58%,${f[2]} 100%)`,
  rim: `linear-gradient(145deg,${r[0]},${r[1]} 45%,${r[2]} 70%,${r[3]})`, glow: glow || "rgba(130,80,255,.55)", mark: "rgba(255,255,255,.07)",
});
export const TABLES = {
  table_green: plain(["#37b556", "#238a3d", "#16672d"], ["#2c8f55", "#0d4a2a", "#1d7a45", "#0a3a20"]),
  table_blue: plain(["#3a7bd5", "#24569c", "#173a6b"], ["#2d5fa8", "#10305e", "#2a63b3", "#0b2247"], "rgba(80,160,255,.6)"),
  table_purple: plain(["#8e4fd8", "#6a31a8", "#451c75"], ["#6a3fb0", "#2e1163", "#5a30a0", "#220a4a"], "rgba(190,110,255,.65)"),
  table_red: plain(["#d6403a", "#a62621", "#701512"], ["#a63a35", "#4d0f0c", "#962c27", "#3a0a08"], "rgba(255,90,70,.6)"),
  table_black: plain(["#3b3b3f", "#252528", "#141416"], ["#555", "#111", "#444", "#0a0a0a"], "rgba(255,255,255,.28)"),
  table_gold: plain(["#f0c84a", "#c49514", "#8a6406"], ["#f3d36a", "#8a6406", "#e0b030", "#5c4300"], "rgba(255,210,80,.75)"),
  table_casino: {
    felt: "radial-gradient(ellipse at 50% 30%, rgba(255,255,255,.2), transparent 60%), repeating-linear-gradient(45deg, rgba(0,0,0,.14) 0 8px, transparent 8px 16px), repeating-linear-gradient(-45deg, rgba(0,0,0,.14) 0 8px, transparent 8px 16px), radial-gradient(ellipse at center,#0f8a4a 0%,#0a6a38 60%,#06451f 100%)",
    rim: "conic-gradient(from 20deg,#7a1010,#d9a21b,#7a1010,#d9a21b,#7a1010,#d9a21b,#7a1010)", glow: "rgba(255,200,70,.7)", mark: "rgba(255,215,90,.14)",
  },
  table_ice: {
    felt: "radial-gradient(circle at 30% 25%, rgba(255,255,255,.7) 0 2px, transparent 3px), radial-gradient(circle at 70% 60%, rgba(255,255,255,.6) 0 2px, transparent 3px), radial-gradient(circle at 45% 80%, rgba(255,255,255,.6) 0 1.6px, transparent 3px), radial-gradient(ellipse at 50% 30%, rgba(255,255,255,.7), transparent 60%), radial-gradient(ellipse at center,#9fdcff 0%,#5aa9e0 60%,#2b6fa8 100%)",
    rim: "linear-gradient(145deg,#f4fcff,#8fd0f5 45%,#dff6ff 70%,#4a9ad0)", glow: "rgba(150,230,255,.85)", mark: "rgba(255,255,255,.22)",
  },
  table_galaxy: {
    felt: "radial-gradient(circle at 20% 30%, #fff 0 1px, transparent 2px), radial-gradient(circle at 75% 20%, #fff 0 1.2px, transparent 2.4px), radial-gradient(circle at 60% 70%, #fff 0 1px, transparent 2px), radial-gradient(circle at 30% 80%, #fff 0 1.4px, transparent 2.6px), radial-gradient(circle at 85% 75%, #fff 0 1px, transparent 2px), radial-gradient(ellipse at 30% 40%, rgba(255,80,200,.4), transparent 55%), radial-gradient(ellipse at 70% 65%, rgba(60,140,255,.4), transparent 55%), radial-gradient(ellipse at center,#2a1160 0%,#12063a 65%,#05020f 100%)",
    rim: "linear-gradient(145deg,#7a3cff,#1a0a50 45%,#c04ad0 70%,#12063a)", glow: "rgba(190,90,255,.85)", mark: "rgba(255,255,255,.1)",
  },
  table_neon: {
    felt: "repeating-linear-gradient(0deg, rgba(43,240,255,.22) 0 1px, transparent 1px 22px), repeating-linear-gradient(90deg, rgba(255,43,214,.2) 0 1px, transparent 1px 22px), radial-gradient(ellipse at center,#1a0b3a 0%,#0b0620 70%,#05030f 100%)",
    rim: "linear-gradient(145deg,#2bf0ff,#ff2bd6 50%,#2bf0ff 75%,#ff2bd6)", glow: "rgba(43,240,255,.9)", mark: "rgba(43,240,255,.14)",
  },
  table_lava: {
    felt: "radial-gradient(ellipse at 30% 40%, rgba(255,140,30,.55), transparent 40%), radial-gradient(ellipse at 70% 65%, rgba(255,70,20,.55), transparent 45%), repeating-linear-gradient(115deg, rgba(0,0,0,.35) 0 9px, transparent 9px 22px), radial-gradient(ellipse at center,#4a0f08 0%,#2a0805 65%,#120302 100%)",
    rim: "linear-gradient(145deg,#ffb347,#c62810 45%,#ff7a1a 70%,#5a0f06)", glow: "rgba(255,110,30,.9)", mark: "rgba(255,160,60,.14)",
  },
  table_royal: {
    felt: "repeating-conic-gradient(from 0deg at 50% 50%, rgba(243,211,106,.07) 0 10deg, transparent 10deg 20deg), radial-gradient(ellipse at 50% 30%, rgba(255,255,255,.16), transparent 60%), radial-gradient(ellipse at center,#5a2aa8 0%,#341570 60%,#1c0a45 100%)",
    rim: "conic-gradient(from 0deg,#f3d36a,#8a6406,#f3d36a,#8a6406,#f3d36a,#8a6406,#f3d36a,#8a6406,#f3d36a)", glow: "rgba(243,211,106,.85)", mark: "rgba(243,211,106,.16)",
  },
  table_aurora: {
    felt: "radial-gradient(ellipse at 30% 30%, rgba(61,255,168,.55), transparent 50%), radial-gradient(ellipse at 70% 60%, rgba(138,91,255,.55), transparent 55%), radial-gradient(ellipse at 50% 85%, rgba(255,91,214,.4), transparent 50%), radial-gradient(ellipse at center,#0a1a3a 0%,#050b1c 100%)",
    rim: "linear-gradient(145deg,#3dffa8,#3d9bff 35%,#8a5bff 65%,#ff5bd6)", glow: "rgba(100,255,200,.9)", mark: "rgba(255,255,255,.1)", anim: true,
  },
  table_holo: {
    felt: "repeating-linear-gradient(60deg, rgba(255,255,255,.12) 0 10px, transparent 10px 24px), linear-gradient(135deg,#ff7eb6,#ffe27a 25%,#7dffb5 50%,#7df9ff 75%,#b388ff)",
    rim: "conic-gradient(from 0deg,#ff7eb6,#ffe27a,#7dffb5,#7df9ff,#b388ff,#ff7eb6)", glow: "rgba(255,255,255,.9)", mark: "rgba(255,255,255,.2)", anim: true,
  },
};

// ---------- ramka ----------
// colors: konus gradienti; orn: tepasidagi bezak; spin: aylanish soniyasi; spark: yaltiroq yulduzchalar
export const FRAMES = {
  frame_none: null,
  frame_silver: { colors: ["#ffffff", "#9a9aa6", "#ffffff", "#c9ccd8"], glow: "#d6dbff", spin: 6 },
  frame_gold: { colors: ["#fff3b0", "#d9a21b", "#fff3b0", "#b8800c"], glow: "#ffd54f", spin: 5 },
  frame_heart: { colors: ["#ff9ac8", "#d81b60", "#ff9ac8", "#a50f45"], glow: "#ff4d94", spin: 4, orn: "💗" },
  frame_neon: { colors: ["#2bf0ff", "#ff2bd6", "#2bf0ff", "#ff2bd6"], glow: "#2bf0ff", spin: 2.4 },
  frame_ice: { colors: ["#ffffff", "#7fd0ff", "#dff6ff", "#4aa3dc"], glow: "#9fe8ff", spin: 6, orn: "❄️", spark: true },
  frame_fire: { colors: ["#ffe27a", "#ff7a00", "#d81b10", "#ff7a00"], glow: "#ff6a00", spin: 1.8, orn: "🔥" },
  frame_rainbow: { colors: ["#ff5252", "#ffd54f", "#69f0ae", "#40c4ff", "#b388ff", "#ff5252"], glow: "#ffffff", spin: 3 },
  frame_galaxy: { colors: ["#7a3cff", "#ff4fd8", "#3aa0ff", "#7a3cff"], glow: "#b06bff", spin: 4, orn: "✨", spark: true },
  frame_dragon: { colors: ["#ffcf4a", "#d81b10", "#5a0a0a", "#d81b10"], glow: "#ff3b1f", spin: 3, orn: "🐉", spark: true },
  frame_royal: { colors: ["#fff3b0", "#d9a21b", "#7a5200", "#d9a21b"], glow: "#ffd54f", spin: 5, orn: "👑", spark: true },
  frame_holo: { colors: ["#ff7eb6", "#ffe27a", "#7dffb5", "#7df9ff", "#b388ff", "#ff7eb6"], glow: "#ffffff", spin: 1.5, orn: "🌟", spark: true },
  frame_angel: { colors: ["#ffffff", "#ffe9a8", "#ffffff", "#bfe9ff"], glow: "#fffbe0", spin: 7, orn: "😇", spark: true },
};

// ---------- fon ----------
export const BGS = {
  bg_purple: "linear-gradient(160deg,#2f9bff,#5a6dff 55%,#9a5cff)",
  bg_night: "radial-gradient(ellipse at 50% -8%, #1f3a7a 0%, transparent 55%), linear-gradient(#0a1330,#04060f)",
  bg_sun: "radial-gradient(ellipse at 50% -8%, #d9692a 0%, transparent 55%), linear-gradient(#4a1a3e,#1a0820)",
  bg_ocean: "radial-gradient(ellipse at 50% -8%, #1b8ab5 0%, transparent 55%), linear-gradient(#0a2f4a,#04141f)",
  bg_rose: "radial-gradient(ellipse at 50% -8%, #c2305e 0%, transparent 55%), linear-gradient(#3d0f2a,#190610)",
  bg_aurora: "linear-gradient(#050a1a,#0a1a2a)",
  bg_neon: "linear-gradient(#0b0222,#1a0640 55%,#2a0a5a)",
  bg_holo: "linear-gradient(135deg,#1a0a3a,#0a2a4a)",
  bg_galaxy: "radial-gradient(ellipse at 20% 10%, rgba(255,80,200,.28), transparent 50%), radial-gradient(ellipse at 80% 70%, rgba(60,140,255,.28), transparent 55%), linear-gradient(#0c0422,#04010d)",
};

// ---------- unvon ----------
// g: nishon gradienti, shine: yaltirash
// ochiq mavzu uchun pastel fonlar (qorong'u mavzuda BGS ishlatiladi)
const P = (a, b, c = "#fff7ee") => `radial-gradient(ellipse at 20% -10%, ${a}, transparent 55%), radial-gradient(ellipse at 90% 10%, ${b}, transparent 50%), linear-gradient(180deg,#f6f8ff,${c})`;
export const BGS_LIGHT = {
  bg_purple: "linear-gradient(180deg,#eef2ff,#f8f9ff 45%,#fff5ee)",
  bg_night: P("#cfe0ff", "#e4dcff", "#f1f4ff"),
  bg_sun: P("#ffe0c2", "#ffd0dc", "#fff4ec"),
  bg_ocean: P("#c8ecff", "#cfe9ff", "#eefaff"),
  bg_rose: P("#ffd3e1", "#ffe2f1", "#fff2f7"),
  bg_aurora: "linear-gradient(180deg,#eefcff,#f4efff 60%,#fff5fb)",
  bg_neon: "linear-gradient(180deg,#fdeeff,#eef4ff 55%,#f1fffb)",
  bg_galaxy: "linear-gradient(180deg,#eceaff,#f7f0ff 50%,#fff3fb)",
  bg_holo: "linear-gradient(135deg,#ffeaf5,#eefbff 50%,#f4ffee)",
};
export const bgFor = (id) => BGS[id] || BGS.bg_purple;

export const TITLES = {
  title_new: { icon: "🌱", name: "Yangi o'yinchi", g: ["#4a7c59", "#2f5a3e"] },
  title_lucky: { icon: "🍀", name: "Omadli", g: ["#34c759", "#1b8a3a"] },
  title_master: { icon: "🎯", name: "Karta ustasi", g: ["#3a8dff", "#1b4fb8"] },
  title_flash: { icon: "⚡", name: "Chaqmoq", g: ["#ffd84a", "#ff9800"], dark: true },
  title_lion: { icon: "🦁", name: "Sher", g: ["#ffb347", "#c86a0a"], shine: true },
  title_king: { icon: "👑", name: "Qirol", g: ["#f3d36a", "#b8800c"], dark: true, shine: true },
  title_joker: { icon: "🃏", name: "Joker", g: ["#9b4dff", "#ff4f9a"], shine: true },
  title_brain: { icon: "🧠", name: "Daho", g: ["#ff7eb6", "#8a4dff"], shine: true },
  title_legend: { icon: "🔥", name: "Afsona", g: ["#ff5a1f", "#c4000a"], shine: true },
  title_emperor: { icon: "💎", name: "Imperator", g: ["#2bf0ff", "#8a4dff", "#ff4fd8"], shine: true },
  title_ultimate: { icon: "♾️", name: "Cheksiz", g: ["#ff7eb6", "#ffe27a", "#7dffb5", "#7df9ff", "#b388ff"], dark: true, shine: true },
  title_god: { icon: "⚜️", name: "Karta xudosi", g: ["#fff3b0", "#ffb300", "#ff4fd8", "#5ad6ff"], dark: true, shine: true },
};
export const titleStyle = (id) => {
  const t = TITLES[id];
  return t ? { background: `linear-gradient(100deg,${t.g.join(",")})`, color: t.dark ? "#2a1a00" : "#fff" } : undefined;
};

// ---------- karta uslubi (yuzi) ----------
export const SKINS = {
  skin_classic: { b: "#fff", c: "#fff" },
  skin_gold: { b: "url(#sk-gold)", c: "#fff7dc" },
  skin_ice: { b: "url(#sk-ice)", c: "#eefaff" },
  skin_onyx: { b: "url(#sk-onyx)", c: "#f6f6f6" },
  skin_holo: { b: "url(#sk-holo)", c: "#ffffff" },
  skin_glass: { b: "url(#sk-glass)", c: "rgba(255,255,255,.88)" },
};

// ---------- ramka uslubi ----------
export function frameCss(id, size) {
  const f = FRAMES[id];
  if (!f) return null;
  const w = Math.max(3, Math.round(size * 0.1));
  return {
    f, w,
    ring: {
      "--w": `${w}px`, inset: `${-w - 1}px`,
      background: `conic-gradient(from 0deg, ${f.colors.join(",")})`,
      boxShadow: `0 0 ${Math.round(size * 0.3)}px ${Math.round(size * 0.04)}px ${f.glow}`,
      animationDuration: `${f.spin}s`,
    },
  };
}

// ---------- karta tashlash effekti ----------
const R6 = ["#ff5252", "#ffd54f", "#69f0ae", "#40c4ff", "#b388ff", "#ff7eb6"];
export const FX = {
  fx_none: null,
  fx_spark: { glyphs: ["✦", "✧"], colors: ["#ffe27a", "#fff3b0"], count: 10, ring: "#ffd84a", size: 16 },
  fx_confetti: { glyphs: ["■", "▲", "●"], colors: R6, count: 18, size: 12 },
  fx_hearts: { glyphs: ["💗", "💖", "💕"], colors: ["#fff"], count: 8, ring: "#ff4d94", size: 16 },
  fx_fire: { glyphs: ["🔥"], colors: ["#fff"], count: 7, ring: "#ff7a00", size: 20 },
  fx_ice: { glyphs: ["❄️", "✦"], colors: ["#bff3ff", "#fff"], count: 10, ring: "#9fe8ff", size: 16 },
  fx_lightning: { glyphs: ["⚡"], colors: ["#fff"], count: 6, ring: "#fff36b", size: 22, flash: true },
  fx_galaxy: { glyphs: ["✦", "★", "✧"], colors: ["#b06bff", "#ff4fd8", "#5ad6ff"], count: 14, ring: "#b06bff", size: 16 },
  fx_holo: { glyphs: ["★", "✦", "●"], colors: R6, count: 20, ring: "#7df9ff", size: 16, hue: true },
};

// ---------- g'alaba effekti ----------
export const WINFX = {
  win_default: null,
  win_confetti: { mode: "fall", glyphs: ["■", "▲", "●"], colors: R6, count: 46, size: 12 },
  win_hearts: { mode: "rise", glyphs: ["💗", "💖", "💕"], colors: ["#fff"], count: 24, size: 22 },
  win_gold: { mode: "fall", glyphs: ["🪙"], colors: ["#fff"], count: 30, size: 22 },
  win_fireworks: { mode: "burst", glyphs: ["✦", "●", "✧"], colors: ["#ffe27a", "#ff7eb6", "#7df9ff", "#69f0ae"] },
  win_lightning: { mode: "flash", glyphs: ["⚡"], colors: ["#fff36b"], count: 9, size: 34 },
  win_holo: { mode: "fall", glyphs: ["★", "✦", "●"], colors: R6, count: 48, size: 16, hue: true },
};

export const nameCls = (id) => (id && id !== "name_default" ? `nm ${id}` : "");
export const BTN_IDS = ["btn_default", "btn_neon", "btn_ice", "btn_gold", "btn_fire", "btn_holo"];

// ---------- mavzuni qo'llash ----------
let lastEquip = null;
// mavzu rejimi: "auto" (Telegram yoki telefon sozlamasiga ergashadi), "light" (kunduzgi), "dark" (tungi)
export const getThemeMode = () => { try { const m = localStorage.getItem("kj-theme"); return m === "light" || m === "dark" ? m : "auto"; } catch { return "auto"; } };
export function resolveTheme(mode = getThemeMode()) {
  if (mode !== "auto") return mode;
  const tg = window.Telegram?.WebApp?.colorScheme;
  if (tg === "dark" || tg === "light") return tg;
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}
export function setThemeMode(mode) {
  try { if (mode === "auto") localStorage.removeItem("kj-theme"); else localStorage.setItem("kj-theme", mode); } catch { /* xotira yopiq */ }
  document.documentElement.dataset.theme = resolveTheme(mode);
  applyTheme(lastEquip);
}

export function applyTheme(equip) {
  const root = document.documentElement, s = root.style;
  const t = TABLES[equip?.table] || TABLES.table_green;
  s.setProperty("--felt-bg", t.felt); s.setProperty("--rim-bg", t.rim);
  s.setProperty("--rim-glow", t.glow); s.setProperty("--mark", t.mark);
  lastEquip = equip;
  if (!equip?.bg || equip.bg === "bg_purple") s.removeProperty("--bg-img"); else s.setProperty("--bg-img", bgFor(equip.bg));   // standart fon palitradan keladi
  root.dataset.bg = equip?.bg || "bg_purple";
  root.dataset.anim = t.anim ? "1" : "";
  theme.back = equip?.back || "back_classic";
  theme.skin = equip?.skin || "skin_classic";
  theme.btn = equip?.btn || "btn_default";
  theme.win = equip?.win || "win_default";
}

// rang palitrasi (Sozlamalar → Rang)
export const PALETTES = [["classic", "Klassik", "linear-gradient(135deg,#5a2aa8,#0d0420)"], ["sky", "Osmon", "linear-gradient(135deg,#2f9bff,#9a5cff)"], ["mint", "Yalpiz", "linear-gradient(135deg,#17c9a0,#3b82f6)"], ["sunset", "Quyosh botishi", "linear-gradient(135deg,#ff9a5c,#a45cff)"], ["ocean", "Okean", "linear-gradient(135deg,#19b8d8,#4a4de0)"], ["violet", "Binafsha", "linear-gradient(135deg,#7a62ff,#ff6fb5)"]];
export const getPalette = () => { try { const p = localStorage.getItem("kj-pal"); return PALETTES.some((x) => x[0] === p) ? p : "sky"; } catch { return "sky"; } };
export function setPalette(p) {
  try { localStorage.setItem("kj-pal", p); } catch { /* xotira yopiq */ }
  document.documentElement.dataset.pal = p;
  const link = document.getElementById("theme-css");
  if (link) link.disabled = p === "classic";      // "Klassik" = birinchi (asl) dizayn
}
