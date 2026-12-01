// Tillar: o'zbekcha (asosiy), ruscha, inglizcha. Kalit sifatida o'zbekcha matnning o'zi ishlatiladi:
// t("Xona yaratish") -> tanlangan tildagi tarjima (topilmasa, o'zbekcha). O'zgaruvchilar: t("{n} ta", { n: 3 })
import { RU, EN } from "./langs.js";

const KEY = "kj-lang";
const tg = window.Telegram?.WebApp;

export const LANGS = [["uz", "O'zbekcha"], ["ru", "Русский"], ["en", "English"]];

function detect() {
  try { const s = localStorage.getItem(KEY); if (s === "uz" || s === "ru" || s === "en") return s; } catch { /* xotira yopiq */ }
  const c = (tg?.initDataUnsafe?.user?.language_code || navigator.language || "uz").slice(0, 2).toLowerCase();
  return c === "ru" ? "ru" : c === "uz" ? "uz" : "en";
}

let lang = detect();
export const getLang = () => lang;
export function setLang(l) {
  lang = l;
  try { localStorage.setItem(KEY, l); } catch { /* xotira yopiq */ }
}

export function t(s, vars) {
  let out = lang === "ru" ? RU[s] ?? s : lang === "en" ? EN[s] ?? s : s;
  if (vars) for (const [k, v] of Object.entries(vars)) out = out.split(`{${k}}`).join(String(v));
  return out;
}

// o'zgaruvchili server xabarlarini ("eng kam miqdor: 20,000 tanga") tarjima qilish
const PATTERNS = [
  [/^eng kam miqdor: ([\d,]+) tanga$/, "eng kam miqdor: {n} tanga"],
  [/^tanga yetmaydi \(kerak: (\d+)\)$/, "tanga yetmaydi (kerak: {n})"],
  [/^tikish uchun tanga yetmaydi \(kerak: (\d+)\)$/, "tikish uchun tanga yetmaydi (kerak: {n})"],
  [/^kunlik limit: ([\d,]+) tanga$/, "kunlik limit: {n} tanga"],
  [/^akkaunt yangi: (\d+) soatdan keyin yecha olasiz$/, "akkaunt yangi: {n} soatdan keyin yecha olasiz"],
  [/^yechish uchun (\d+) ta do'st taklif qilishingiz kerak$/, "yechish uchun {n} ta do'st taklif qilishingiz kerak"],
];
export function tmsg(msg) {
  for (const [re, key] of PATTERNS) { const m = re.exec(msg); if (m) return t(key, { n: m[1] }); }
  return t(msg);
}
