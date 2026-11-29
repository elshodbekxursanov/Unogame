import { Avatar, BOT, TopBar, XpBar, shareLink } from "./ui.jsx";
import { BRAND } from "./brand.js";
import { TITLES } from "./cosmetics.js";

export default function Profile({ profile: p, go }) {
  return (
    <div className="screen">
      <TopBar title="Profil" onBack={() => go("home")} right={<button className="iconbtn" onClick={() => go("settings")} aria-label="Sozlamalar">⚙️</button>} />
      <div className="pcenter">
        <Avatar p={p} size={104} className="bigav" />
        <h3>{p?.name}</h3>
        {TITLES[p?.equip?.title] && <div className="rtitle">{TITLES[p.equip.title].icon} {TITLES[p.equip.title].name}</div>}
        <div className="lvl"><span>Lv.{p?.level ?? 1}</span><XpBar profile={p} /><small>{p?.xp_in ?? 0} / {p?.xp_need ?? 1000}</small></div>
      </div>
      <div className="stats panel">
        <div><b>🏆 {p?.wins ?? 0}</b><small>G'alabalar</small></div>
        <div><b>⭐ {p?.games ?? 0}</b><small>O'yinlar</small></div>
        <div><b>🔥 {p?.streak ?? 0}</b><small>Seriya</small></div>
      </div>
      <div className="stats panel two">
        <div><b>🪙 {(p?.coins ?? 0).toLocaleString()}</b><small>Tangalar</small></div>
        <div><b>🥇 #{p?.rank ?? "-"}</b><small>Reyting</small></div>
        <div><b>🤖 {p?.bot_wins ?? 0}/{p?.bot_games ?? 0}</b><small>Botlarga qarshi</small></div>
      </div>
      <div className="rows">
        <button className="panel row" onClick={() => go("shop")}><span>🛍 Do'kon<small className="sub"> tangaga bezaklar</small></span><i>›</i></button>
        <button className="panel row" onClick={() => go("rank")}><span>🏆 Reyting</span><i>›</i></button>
        <button className="panel row" onClick={() => go("settings")}><span>⚙️ Sozlamalar</span><i>›</i></button>
        {BOT && (
          <button className="panel row" onClick={() => shareLink(`${BRAND.name} o'ynaymiz! Kiring, birinchi o'yinda bonus olasiz:`, `ref_${p?.id}`)}>
            <span>📨 Do'stni taklif qil<small className="sub"> +200 🪙 har biri uchun{p?.referrals ? ` · taklif qilinganlar: ${p.referrals}` : ""}</small></span><i>›</i>
          </button>
        )}
      </div>
    </div>
  );
}
