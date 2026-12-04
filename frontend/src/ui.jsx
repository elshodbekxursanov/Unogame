import { t as tr } from "./i18n.js";
import { useState } from "react";
import { BRAND } from "./brand.js";
import { TITLES, frameCss, titleStyle } from "./cosmetics.js";

const tg = window.Telegram?.WebApp;
const COLORS = ["#8e24aa", "#00897b", "#f4511e", "#3949ab", "#c79100", "#d81b60", "#0288d1", "#6d4c41"];
const hash = (s) => [...String(s)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);

export function Avatar({ p, size = 48, className = "", style }) {
  const [bad, setBad] = useState(false);
  const name = p?.name || "?";
  const fr = frameCss(p?.frame ?? p?.equip?.frame, size);
  const av = (
    <div className={`av ${className}`} style={{ width: size, height: size, fontSize: size * 0.42, background: COLORS[hash(p?.id ?? name) % COLORS.length], ...style }}>
      <span>{name.slice(0, 1).toUpperCase()}</span>
      {p?.photo && !bad && <img src={p.photo} alt="" draggable={false} onError={() => setBad(true)} />}
    </div>
  );
  if (!fr) return av;
  return (
    <div className="avx" style={{ width: size, height: size }}>
      <i className="frm" style={fr.ring} />
      {av}
      {fr.f.orn && <b className="orn" style={{ fontSize: size * 0.44, top: -size * 0.36 }}>{fr.f.orn}</b>}
      {fr.f.spark && <><u className="sp s1" style={{ fontSize: size * 0.24 }}>✦</u><u className="sp s2" style={{ fontSize: size * 0.2 }}>✦</u><u className="sp s3" style={{ fontSize: size * 0.16 }}>✦</u></>}
    </div>
  );
}

export function Logo({ size = 220 }) {
  const fan = [["#d81b10", -24], ["#f7c600", 0], ["#0a63b8", 24]];
  return (
    <svg viewBox="0 0 300 190" width={size} style={{ display: "block", filter: "drop-shadow(0 8px 14px rgba(0,0,0,.55))" }} role="img" aria-label={BRAND.name}>
      <g transform="translate(150 78)">
        {fan.map(([c, r]) => (
          <g key={c} transform={`rotate(${r} 0 44)`}>
            <rect x="-34" y="-58" width="68" height="96" rx="9" fill="#fff" />
            <rect x="-29" y="-53" width="58" height="86" rx="6" fill={c} />
            <circle cx="0" cy="-10" r="19" fill="#fff" />
            <text x="0" y="-9" textAnchor="middle" dominantBaseline="central" fontSize="22" fontWeight="900" fill={c} fontFamily="Arial Black, Arial, sans-serif">★</text>
          </g>
        ))}
      </g>
      <text x="150" y="150" textAnchor="middle" fontSize="58" fontWeight="900" fontFamily="'Arial Black', Arial, sans-serif"
            fill="#fff" stroke="#2a0f5e" strokeWidth="11" paintOrder="stroke" letterSpacing="3">{BRAND.word}</text>
      <text x="150" y="181" textAnchor="middle" fontSize="26" fontWeight="900" fontFamily="'Arial Black', Arial, sans-serif"
            fill="#ffd84a" stroke="#2a0f5e" strokeWidth="8" paintOrder="stroke" letterSpacing="12">{BRAND.sub}</text>
    </svg>
  );
}

export function TopBar({ title, onBack, right }) {
  return (
    <div className="topbar">
      <button className="iconbtn" onClick={onBack} style={{ visibility: onBack ? "visible" : "hidden" }} aria-label={tr("Orqaga")}>←</button>
      <h2>{title}</h2>
      <div className="topright">{right}</div>
    </div>
  );
}

export function XpBar({ profile }) {
  const pct = profile?.xp_need ? Math.round((profile.xp_in / profile.xp_need) * 100) : 0;
  return <div className="xp"><i style={{ width: `${pct}%` }} /></div>;
}

export const BOT = import.meta.env.VITE_BOT_USERNAME;

export function shareLink(text, code) {
  // code: xona kodi yoki "ref_<id>" kabi start parametri
  if (!BOT) return;
  const url = `https://t.me/${BOT}${code ? `?start=${code}` : ""}`;
  const link = `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
  if (tg?.openTelegramLink) tg.openTelegramLink(link);
  else window.open(link, "_blank");
}

export function Online({ stats }) {
  if (!stats) return null;
  return (
    <div className="online">
      <span title={tr("Hozir ilovada")}><i className="dot" />{tr("Onlayn:")} <b>{stats.online}</b></span>
      <span title={tr("Hozir o'yinda")}>🎮 {tr("O'yinda:")} <b>{stats.playing}</b></span>
      <span title={tr("Qo'shilish mumkin bo'lgan xonalar")}>🚪 {tr("Ochiq xonalar:")} <b>{stats.open_rooms}</b></span>
    </div>
  );
}

export function IdChip({ id }) {
  const [ok, setOk] = useState(false);
  if (!id) return null;
  return (
    <button className="idchip" onClick={() => { navigator.clipboard?.writeText(String(id)); setOk(true); setTimeout(() => setOk(false), 1800); }}>
      ID: <b>{id}</b> <small>{ok ? tr("Nusxalandi ✓") : tr("Nusxalash")}</small>
    </button>
  );
}

export function SupportBtn({ username }) {
  if (!username) return null;
  const open = () => { const u = `https://t.me/${username}`; if (tg?.openTelegramLink) tg.openTelegramLink(u); else window.open(u, "_blank"); };
  return <button className="supportbtn" onClick={open}>💬 {tr("To'lov kelmadimi? Adminga yozish")} <small>@{username}</small></button>;
}

export const STAKES = [0, 100, 400, 800, 2000];

export function StakePicker({ value, onChange, coins = 0, bots = false, onBuy }) {
  return (
    <div className="stakebox">
      <div className="lbl">🎯 {tr("Tikish")}</div>
      <div className="stakes">
        {STAKES.map((s) => (
          <button key={s} className={value === s ? "on" : ""} disabled={s > coins} onClick={() => onChange(s)}>{s === 0 ? tr("Bepul") : s}</button>
        ))}
      </div>
      {onBuy && coins < STAKES[STAKES.length - 1] && (
        <button className="buylink" onClick={onBuy}>🪙 {tr("Tanga yetmayaptimi? Tanga olish")}</button>
      )}
      <small className="stakehint">
        {value === 0 ? tr("Tikmasdan o'ynash: yutqazsangiz ham tanga ketmaydi.")
          : bots ? tr("Yutsangiz {n} 🪙 olasiz, yutqazsangiz {m} 🪙 ketadi.", { n: Math.floor(value * 1.5), m: value })
          : tr("Hamma {n} 🪙 tikadi, g'olib hammasini oladi.", { n: value })}
        {value > 0 && <> {tr("Yutuq do'konda ishlatiladi (pulga yechilmaydi).")}</>}
      </small>
    </div>
  );
}

export function TitleBadge({ id }) {
  const t = TITLES[id];
  if (!t || id === "title_new") return null;
  return <small className={`tbadge ${t.shine ? "shine" : ""}`} style={titleStyle(id)}>{t.icon} {tr(t.name)}</small>;
}

// Tepa burchakdagi o'yin tanlagich: Uno yoki Push-up
export function GameSwitch({ game, go }) {
  const pick = (g) => { try { localStorage.setItem("kj-game", g); } catch { /* xotira yopiq */ } go(g === "pushup" ? "pushup" : "home"); };
  return (
    <div className="gswitch" role="tablist">
      <button role="tab" aria-selected={game === "uno"} className={game === "uno" ? "on" : ""} onClick={() => game !== "uno" && pick("uno")}>🎴 Uno</button>
      <button role="tab" aria-selected={game === "pushup"} className={game === "pushup" ? "on" : ""} onClick={() => game !== "pushup" && pick("pushup")}>💪 Push-up</button>
    </div>
  );
}
