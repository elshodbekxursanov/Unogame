import { useEffect, useState } from "react";
import { Avatar, TopBar } from "./ui.jsx";
import Card from "./Card.jsx";
import { BGS, SKINS, TABLES, TITLES, titleStyle } from "./cosmetics.js";

// narxga qarab noyoblik darajasi
const RARITY = [
  [0, "Oddiy", "#9aa0b4"], [400, "Noyob", "#4aa3ff"], [900, "Epik", "#b36bff"], [1600, "Afsonaviy", "#ffb02e"], [99999, "Mifik", "#ff4f7a"],
];
const rarityOf = (price) => RARITY.find(([max]) => price <= max);

const SAMPLE = { c: "R", v: "7" };
function Preview({ it, me }) {
  if (it.cat === "back") return <Card back backId={it.id} className="pvcard" />;
  if (it.cat === "skin") return <div className="pvcards"><Card card={SAMPLE} skinId={it.id} className="pvcard" /><Card card={{ c: "B", v: "+2" }} skinId={it.id} className="pvcard" /></div>;
  if (it.cat === "table") { const t = TABLES[it.id]; return <div className="tablepv" style={{ background: t.felt, boxShadow: `0 0 0 5px rgba(255,255,255,.12), 0 0 18px ${t.glow}`, border: "5px solid transparent", backgroundClip: "padding-box" }}><i style={{ background: t.rim }} /></div>; }
  if (it.cat === "frame") return <Avatar p={{ ...me, frame: it.id, photo: null }} size={54} />;
  if (it.cat === "title") return <span className={`tbadge big ${TITLES[it.id]?.shine ? "shine" : ""}`} style={titleStyle(it.id)}>{TITLES[it.id]?.icon} {it.name}</span>;
  if (it.cat === "emoji") return <div className="emojipv">{it.emojis.join(" ")}</div>;
  return <div className="bgpv" data-bgp={it.id} style={{ background: BGS[it.id] }} />;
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
              <div key={it.id} className="panel shopitem" style={{ "--rc": rarityOf(it.price)[2] }}>
                <span className="rar">{rarityOf(it.price)[1]}</span>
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
