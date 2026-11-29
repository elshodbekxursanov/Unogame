import { useEffect } from "react";
import { Avatar, TopBar } from "./ui.jsx";
import { TITLES } from "./cosmetics.js";

const Ti = ({ id }) => (id && id !== "title_new" && TITLES[id] ? <small className="rtitle">{TITLES[id].icon} {TITLES[id].name}</small> : null);

export default function Rank({ rank, send, go, me }) {
  useEffect(() => { send({ type: "rank" }); }, []); // eslint-disable-line
  const rows = rank?.rows ?? [];
  const mine = rank?.me;
  const inTop = rows.some((r) => r.id === me);
  return (
    <div className="screen">
      <TopBar title="Reyting" onBack={() => go("home")} />
      <div className="list">
        {rank && rows.length === 0 && <div className="empty">Hali hech kim o'ynamagan.<br />Birinchi g'olib bo'ling!</div>}
        {rows.map((r, i) => (
          <div key={r.id} className={`panel rankrow ${r.id === me ? "me" : ""}`}>
            <b className="place">{["🥇", "🥈", "🥉"][i] ?? i + 1}</b>
            <Avatar p={r} size={38} />
            <span className="rn">{r.name}<Ti id={r.title} /></span>
            <span className="rw">🏆 {r.wins}<small>/{r.games}</small></span>
          </div>
        ))}
        {rank && !inTop && mine?.games > 0 && (
          <div className="panel rankrow me">
            <b className="place">{mine.rank}</b><Avatar p={mine} size={38} /><span className="rn">{mine.name}<Ti id={mine.equip?.title} /></span>
            <span className="rw">🏆 {mine.wins}<small>/{mine.games}</small></span>
          </div>
        )}
      </div>
    </div>
  );
}
