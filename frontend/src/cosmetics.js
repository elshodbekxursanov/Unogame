// Do'kon bezaklarining ko'rinishi (id'lar backend/uno/shop.py bilan bir xil)
export const BACKS = {
  back_classic: { bg: "#2b1466", ac: "#ffd84a" },
  back_ocean: { bg: "#06385f", ac: "#7fe0ff" },
  back_fire: { bg: "#6b1208", ac: "#ff9a3c" },
  back_forest: { bg: "#0d4a2a", ac: "#9dff8a" },
  back_pink: { bg: "#6b1049", ac: "#ffb3e1" },
  back_black: { bg: "#141414", ac: "#c9c9c9" },
  back_gold: { bg: "#5c4300", ac: "#fff0a0" },
};

// stol: markaz rangi (3 qatlam) va hoshiya (4 qatlam)
export const TABLES = {
  table_green: { f: ["#37b556", "#238a3d", "#16672d"], r: ["#2c8f55", "#0d4a2a", "#1d7a45", "#0a3a20"] },
  table_blue: { f: ["#3a7bd5", "#24569c", "#173a6b"], r: ["#2d5fa8", "#10305e", "#2a63b3", "#0b2247"] },
  table_purple: { f: ["#8e4fd8", "#6a31a8", "#451c75"], r: ["#6a3fb0", "#2e1163", "#5a30a0", "#220a4a"] },
  table_red: { f: ["#d6403a", "#a62621", "#701512"], r: ["#a63a35", "#4d0f0c", "#962c27", "#3a0a08"] },
  table_black: { f: ["#3b3b3f", "#252528", "#141416"], r: ["#444", "#111", "#383838", "#0a0a0a"] },
  table_gold: { f: ["#e6b93a", "#b78a14", "#7a5a05"], r: ["#c9a02c", "#5c4300", "#b8901f", "#4a3500"] },
};

// ramka: ketma-ket halqalar (ichkaridan tashqariga) va yorug'lik rangi
export const FRAMES = {
  frame_none: null,
  frame_silver: { rings: ["#e8e8ee", "#9a9aa6"], glow: "#cfd3ff" },
  frame_gold: { rings: ["#ffe27a", "#c98f00"], glow: "#ffd54f" },
  frame_heart: { rings: ["#ff7eb6", "#d81b60"], glow: "#ff4d94" },
  frame_neon: { rings: ["#7dffff", "#00b8d4"], glow: "#00e5ff" },
  frame_fire: { rings: ["#ffd84a", "#ff7a00", "#d81b10"], glow: "#ff6a00" },
  frame_rainbow: { rings: ["#ff5252", "#ffd54f", "#69f0ae", "#40c4ff", "#b388ff"], glow: "#ffffff" },
};

export const BGS = {
  bg_purple: { top: "#5a2aa8", a: "#1a0836", b: "#0d0420" },
  bg_night: { top: "#1f3a7a", a: "#0a1330", b: "#04060f" },
  bg_sun: { top: "#d9692a", a: "#4a1a3e", b: "#1a0820" },
  bg_ocean: { top: "#1b8ab5", a: "#0a2f4a", b: "#04141f" },
  bg_rose: { top: "#c2305e", a: "#3d0f2a", b: "#190610" },
};

export const TITLES = {
  title_new: { icon: "🌱", name: "Yangi o'yinchi" },
  title_lucky: { icon: "🍀", name: "Omadli" },
  title_master: { icon: "🎯", name: "Karta ustasi" },
  title_flash: { icon: "⚡", name: "Chaqmoq" },
  title_king: { icon: "👑", name: "Qirol" },
  title_legend: { icon: "🔥", name: "Afsona" },
};

export const backVars = (id) => { const b = BACKS[id] || BACKS.back_classic; return { "--bk-bg": b.bg, "--bk-ac": b.ac }; };

export function frameStyle(id) {
  const f = FRAMES[id];
  if (!f) return undefined;
  const rings = f.rings.map((c, i) => `0 0 0 ${(i + 1) * 2}px ${c}`);
  return { boxShadow: [...rings, `0 0 ${8 + f.rings.length * 3}px ${f.rings.length * 2}px ${f.glow}88`].join(", ") };
}

// o'zimizning ekranimizga ta'sir qiladigan bezaklar: karta orqasi, stol, fon
export function applyTheme(equip) {
  const s = document.documentElement.style;
  const b = BACKS[equip?.back] || BACKS.back_classic;
  const t = TABLES[equip?.table] || TABLES.table_green;
  const g = BGS[equip?.bg] || BGS.bg_purple;
  s.setProperty("--bk-bg", b.bg); s.setProperty("--bk-ac", b.ac);
  t.f.forEach((c, i) => s.setProperty(`--felt${i + 1}`, c));
  t.r.forEach((c, i) => s.setProperty(`--rim${i + 1}`, c));
  s.setProperty("--bg-top", g.top); s.setProperty("--bg-a", g.a); s.setProperty("--bg-b", g.b);
}
