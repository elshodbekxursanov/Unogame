import { useState } from "react";

const tg = window.Telegram?.WebApp;
const COLORS = ["#8e24aa", "#00897b", "#f4511e", "#3949ab", "#c79100", "#d81b60", "#0288d1", "#6d4c41"];
const hash = (s) => [...String(s)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);

export function Avatar({ p, size = 48, className = "", style }) {
  const [bad, setBad] = useState(false);
  const name = p?.name || "?";
  return (
    <div className={`av ${className}`} style={{ width: size, height: size, fontSize: size * 0.42, background: COLORS[hash(p?.id ?? name) % COLORS.length], ...style }}>
      <span>{name.slice(0, 1).toUpperCase()}</span>
      {p?.photo && !bad && <img src={p.photo} alt="" draggable={false} onError={() => setBad(true)} />}
    </div>
  );
}

export function Logo({ size = 220 }) {
  return (
    <svg viewBox="0 0 300 180" width={size} style={{ display: "block", filter: "drop-shadow(0 8px 14px rgba(0,0,0,.55))" }}>
      <g transform="rotate(-12 150 90)">
        <ellipse cx="150" cy="90" rx="138" ry="72" fill="#d81b10" stroke="#fff" strokeWidth="9" />
        <ellipse cx="150" cy="90" rx="124" ry="58" fill="none" stroke="#ff8a65" strokeOpacity=".5" strokeWidth="3" />
        <text x="150" y="92" textAnchor="middle" dominantBaseline="central" fontSize="104" fontWeight="900" fontStyle="italic"
              fontFamily="'Arial Black', Arial, sans-serif" fill="#ffd600" stroke="#1b0a5a" strokeWidth="12" paintOrder="stroke" letterSpacing="2">UNO</text>
      </g>
    </svg>
  );
}

export function TopBar({ title, onBack, right }) {
  return (
    <div className="topbar">
      <button className="iconbtn" onClick={onBack} style={{ visibility: onBack ? "visible" : "hidden" }} aria-label="Orqaga">←</button>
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
      <span title="Hozir ilovada"><i className="dot" />Onlayn: <b>{stats.online}</b></span>
      <span title="Hozir o'yinda">🎮 O'yinda: <b>{stats.playing}</b></span>
      <span title="Qo'shilish mumkin bo'lgan xonalar">🚪 Ochiq xonalar: <b>{stats.open_rooms}</b></span>
    </div>
  );
}
