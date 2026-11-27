import { Avatar, Logo, XpBar } from "./ui.jsx";

const NAV = [
  ["rooms", "🚪", "Xonalar"], ["rank", "🏆", "Reyting"], ["profile", "👤", "Profil"], ["settings", "⚙️", "Sozlamalar"],
];

export default function Home({ profile, go, send, demo }) {
  // Demoda reyting yo'q; xonalar faqat hisob bilan kirilganda (umumiy baza bor) ishlaydi
  const rooms = !demo || profile?.online;
  const nav = NAV.filter(([k]) => (k !== "rank" || !demo) && (k !== "rooms" || rooms));
  return (
    <div className="screen home">
      <div className="hbar">
        <button className="me" onClick={() => go("profile")}>
          <Avatar p={profile} size={46} />
          <div className="meinfo">
            <b>{profile?.name}</b>
            <small>Lv.{profile?.level ?? 1}</small>
            <XpBar profile={profile} />
          </div>
        </button>
        <div className="coins">🪙 {(profile?.coins ?? 0).toLocaleString()}</div>
      </div>

      <div className="hero"><Logo size={290} /></div>

      <div className="menu">
        <button className="btn y big" onClick={() => send({ type: "quick" })}>▶ O'ynash</button>
        {rooms && <button className="btn b" onClick={() => go("create")}>🏠 Xona yaratish</button>}
        {rooms && <button className="btn b" onClick={() => go("rooms")}>🚪 Xonaga kirish</button>}
        {demo && <small className="hint">{rooms ? "«O'ynash» — 4 ta kompyuter raqib bilan" : "Demo: 4 ta kompyuter raqib bilan. Xonalar uchun hisob bilan kiring"}</small>}
      </div>

      <div className="nav">
        {nav.map(([k, ic, label]) => (
          <button key={k} onClick={() => go(k)}><span>{ic}</span>{label}</button>
        ))}
      </div>
    </div>
  );
}
