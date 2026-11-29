import { useEffect, useState } from "react";
import { Avatar, TopBar } from "./ui.jsx";
import Card from "./Card.jsx";
import { BGS, TABLES, TITLES, backVars } from "./cosmetics.js";

function Preview({ it, me }) {
  if (it.cat === "back") return <div style={backVars(it.id)}><Card back small /></div>;
  if (it.cat === "table") { const t = TABLES[it.id]; return <div className="tablepv" style={{ background: `radial-gradient(ellipse at center, ${t.f[0]}, ${t.f[1]} 58%, ${t.f[2]})` }} />; }
  if (it.cat === "frame") return <Avatar p={{ ...me, frame: it.id, photo: null }} size={52} />;
  if (it.cat === "title") return <div className="titlepv">{TITLES[it.id]?.icon} {it.name}</div>;
  if (it.cat === "emoji") return <div className="emojipv">{it.emojis.join(" ")}</div>;
  const g = BGS[it.id]; return <div className="bgpv" style={{ background: `radial-gradient(ellipse at 50% -10%, ${g.top}, transparent 60%), linear-gradient(${g.a}, ${g.b})` }} />;
}

export default function Shop({ data, send, go }) {
  const [cat, setCat] = useState("back");
  useEffect(() => { send({ type: "shop" }); }, []); // eslint-disable-line
  const p = data?.profile;
  const owned = new Set(p?.owned ?? []);
  const cats = data?.cats ?? {};
  const items = (data?.items ?? []).filter((i) => i.cat === cat);
  const used = (it) => (it.cat === "emoji" ? owned.has(it.id) : p?.equip?.[it.cat] === it.id);
  return (
    <div className="screen">
      <TopBar title="Do'kon" onBack={() => go("home")} right={<div className="coinbar">🪙 {(p?.coins ?? 0).toLocaleString()}</div>} />
      <div className="shop-tabs">
        {Object.entries(cats).map(([k, name]) => <button key={k} className={cat === k ? "on" : ""} onClick={() => setCat(k)}>{name}</button>)}
      </div>
      {!data && <div className="empty">Yuklanmoqda…</div>}
      <div className="list">
        <div className="shopgrid">
          {items.map((it) => {
            const has = owned.has(it.id);
            return (
              <div key={it.id} className="panel shopitem">
                <div className="pv"><Preview it={it} me={p} /></div>
                <b>{it.icon} {it.name}</b>
                {it.cat === "emoji" && has
                  ? <button className="pbtn own" disabled>✓ Sizda bor</button>
                  : has
                    ? <button className={`pbtn ${used(it) ? "on" : "own"}`} disabled={used(it)} onClick={() => send({ type: "equip", item: it.id })}>{used(it) ? "✓ Tanlangan" : "Tanlash"}</button>
                    : <button className="pbtn" disabled={(p?.coins ?? 0) < it.price} onClick={() => send({ type: "buy", item: it.id })}>🪙 {it.price}</button>}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
