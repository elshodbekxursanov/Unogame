import { t } from "./i18n.js";
import { useEffect, useState } from "react";
import { Avatar, Online, TopBar } from "./ui.jsx";

const TABS = [["all", "Hammasi"], ["quick", "Tez o'yin"], ["custom", "Do'stlar xonasi"]];

export default function Rooms({ rooms, stats, send, go }) {
  const [tab, setTab] = useState("all");
  const [code, setCode] = useState("");

  useEffect(() => {
    send({ type: "rooms" });
    const t = setInterval(() => send({ type: "rooms" }), 4000);
    return () => clearInterval(t);
  }, []); // eslint-disable-line

  const list = (rooms || []).filter((r) => tab === "all" || (tab === "quick" ? r.quick : !r.quick));

  return (
    <div className="screen">
      <TopBar title={t("Ochiq xonalar")} onBack={() => go("home")} right={<button className="iconbtn" onClick={() => send({ type: "rooms" })} aria-label={t("Yangilash")}>⟳</button>} />
      <Online stats={stats} />
      <div className="tabs">{TABS.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{t(l)}</button>)}</div>

      <div className="row codeRow">
        <input id="roomcode" value={code} maxLength={5} placeholder={t("Xona kodi")} onChange={(e) => setCode(e.target.value.toUpperCase())} />
        <button className="pill g" disabled={code.length < 5} onClick={() => send({ type: "join", code })}>{t("Kirish")}</button>
      </div>

      <div className="list">
        {list.length === 0 && <div className="empty">{t("Hozircha ochiq xona yo'q.")}<br />{t("Birinchi bo'lib yarating yoki «O'ynash» ni bosing.")}</div>}
        {list.map((r) => (
          <div key={r.code} className="panel roomrow">
            <div className="rico">{r.quick ? "⚡" : "👥"}</div>
            <div className="rmain">
              <b>{r.name}{r.stake > 0 && <span className="stakebadge"> 🎯 {r.stake}</span>}</b>
              <div className="rsub">
                <span className="mini">{r.players.map((p, i) => <Avatar key={i} p={p} size={20} />)}</span>
                <span>{r.count}/{r.size}</span>
              </div>
            </div>
            <button className="pill g" onClick={() => send({ type: "join", code: r.code })}>{t("Kirish")}</button>
          </div>
        ))}
      </div>

      <button className="btn p wide" onClick={() => go("create")}>＋ {t("Xona yaratish")}</button>
    </div>
  );
}
