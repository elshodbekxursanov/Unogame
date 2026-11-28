import { Avatar, BOT, Logo, shareLink } from "./ui.jsx";
import { BRAND } from "./brand.js";

export default function Waiting({ state, send }) {
  const isHost = state.host === state.me;
  return (
    <div className="screen waiting">
      <div className="mini-logo"><Logo size={150} /></div>
      <h2 className="rname">{state.name}</h2>
      {!state.quick && <div className="codebox">Kod: <b className="code">{state.code}</b></div>}
      {!state.quick && <div className="hint">{state.listed ? "🌐 Ochiq xona: ro'yxatda ko'rinadi, har kim kira oladi" : "🔒 Yopiq xona: faqat kodni bilganlar kiradi"}</div>}

      <div className="slots">
        {Array.from({ length: state.size }).map((_, i) => {
          const p = state.players[i];
          return p ? <Avatar key={i} p={p} size={54} className="slotav" /> : <div key={i} className="slot">?</div>;
        })}
      </div>
      <div className="hint">{state.quick ? `Raqiblar qidirilmoqda… ${state.players.length}/${state.size}` : `${state.players.length} / ${state.size} o'yinchi`}</div>
      <ul className="players">{state.players.map((p) => <li key={p.id}>{p.bot ? "🤖 " : ""}{p.name}{p.id === state.host && " 👑"}</li>)}</ul>

      {BOT && !state.quick && <button className="btn b" onClick={() => shareLink(`${BRAND.name} o'ynaymiz! Xona: ${state.code}`, state.code)}>📨 Do'stlarni taklif qilish</button>}
      {isHost && state.canBots && state.players.length < state.size && <button className="btn b small" onClick={() => send({ type: "addbot" })}>🤖 Bot qo'shish</button>}
      {isHost
        ? <button className="btn y" disabled={state.players.length < 2} onClick={() => send({ type: "start" })}>{state.quick ? "Hozir boshlash" : "Boshlash"}</button>
        : <p className="hint">Boshlanishini kuting…</p>}
      <button className="link" onClick={() => send({ type: "leave" })}>Chiqish</button>
    </div>
  );
}
