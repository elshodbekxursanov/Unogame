import { t } from "./i18n.js";
import { Avatar, BOT, Logo, shareLink } from "./ui.jsx";
import { BRAND } from "./brand.js";

export default function Waiting({ state, send }) {
  const isHost = state.host === state.me;
  return (
    <div className="screen waiting">
      <div className="mini-logo"><Logo size={150} /></div>
      <h2 className="rname">{state.name}</h2>
      {state.stake > 0 && <div className="stakebadge big">🎯 {t("Tikish")}: {state.stake} 🪙</div>}
      {!state.quick && <div className="hint">🏅 {t("Do'stlar xonasi: birinchi tugatgan yutsa ham o'yin davom etadi, 1-, 2-, 3-... o'rinlar aniqlanadi (o'rin qancha yuqori bo'lsa, mukofot shuncha katta). Bot qo'shsangiz, bitta g'olib bo'ladi.")}</div>}
      {!state.quick && <div className="codebox">{t("Kod:")} <b className="code">{state.code}</b></div>}
      {!state.quick && <div className="hint">{state.listed ? t("🌐 Ochiq xona: ro'yxatda ko'rinadi, har kim kira oladi") : t("🔒 Yopiq xona: faqat kodni bilganlar kiradi")}</div>}

      <div className="slots">
        {Array.from({ length: state.size }).map((_, i) => {
          const p = state.players[i];
          return p ? <Avatar key={i} p={p} size={54} className="slotav" /> : <div key={i} className="slot">?</div>;
        })}
      </div>
      <div className="hint">{state.quick ? t("Raqiblar qidirilmoqda… {a}/{b}", { a: state.players.length, b: state.size }) : t("{a} / {b} o'yinchi", { a: state.players.length, b: state.size })}</div>
      <ul className="players">{state.players.map((p) => <li key={p.id}>{p.bot ? "🤖 " : ""}{p.name}{p.id === state.host && " 👑"}</li>)}</ul>

      {BOT && !state.quick && <button className="btn b" onClick={() => shareLink(t("{b} o'ynaymiz! Xona: {c}", { b: BRAND.name, c: state.code }), state.code)}>📨 {t("Do'stlarni taklif qilish")}</button>}
      {isHost && state.canBots && state.players.length < state.size && <button className="btn b small" onClick={() => send({ type: "addbot" })}>🤖 {t("Bot qo'shish")}</button>}
      {isHost
        ? <button className="btn y" disabled={state.players.length < 2} onClick={() => send({ type: "start" })}>{state.quick ? t("Hozir boshlash") : t("Boshlash")}</button>
        : <p className="hint">{t("Boshlanishini kuting…")}</p>}
      <button className="link" onClick={() => send({ type: "leave" })}>{t("Chiqish")}</button>
    </div>
  );
}
