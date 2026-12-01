import { t } from "./i18n.js";
import { useEffect } from "react";
import { Avatar, TitleBadge as Ti, TopBar } from "./ui.jsx";
import { nameCls } from "./cosmetics.js";

export default function Rank({ rank, send, go, me }) {
  useEffect(() => { send({ type: "rank" }); }, []); // eslint-disable-line
  const rows = rank?.rows ?? [];
  const mine = rank?.me;
  const inTop = rows.some((r) => r.id === me);
  return (
    <div className="screen">
      <TopBar title={t("Reyting")} onBack={() => go("home")} />
      <div className="list">
        {rank && rows.length === 0 && <div className="empty">{t("Hali hech kim o'ynamagan.")}<br />{t("Birinchi g'olib bo'ling!")}</div>}
        {rows.map((r, i) => (
          <div key={r.id} className={`panel rankrow ${r.id === me ? "me" : ""}`}>
            <b className="place">{["🥇", "🥈", "🥉"][i] ?? i + 1}</b>
            <Avatar p={r} size={38} />
            <span className="rn"><span className={nameCls(r.nfx)}>{r.name}</span><Ti id={r.title} /></span>
            <span className="rw">🏆 {r.wins}<small>/{r.games}</small></span>
          </div>
        ))}
        {rank && !inTop && mine?.games > 0 && (
          <div className="panel rankrow me">
            <b className="place">{mine.rank}</b><Avatar p={mine} size={38} /><span className="rn"><span className={nameCls(mine.equip?.name)}>{mine.name}</span><Ti id={mine.equip?.title} /></span>
            <span className="rw">🏆 {mine.wins}<small>/{mine.games}</small></span>
          </div>
        )}
      </div>
    </div>
  );
}
