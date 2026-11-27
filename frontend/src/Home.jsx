import { Avatar, Logo, XpBar } from "./ui.jsx";

const NAV = [
  ["rooms", "🚪", "Xonalar"], ["rank", "🏆", "Reyting"], ["profile", "👤", "Profil"], ["settings", "⚙️", "Sozlamalar"],
];

export default function Home({ profile, go, send, offline }) {
  const nav = offline ? NAV.filter((n) => n[0] === "profile" || n[0] === "settings") : NAV;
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
        {!offline && <button className="btn b" onClick={() => go("create")}>🏠 Xona yaratish</button>}
        {!offline && <button className="btn b" onClick={() => go("rooms")}>🚪 Xonaga kirish</button>}
        {offline && <small className="hint">Demo: 4 ta kompyuter raqib bilan</small>}
      </div>

      <div className="nav">
        {nav.map(([k, ic, label]) => (
          <button key={k} onClick={() => go(k)}><span>{ic}</span>{label}</button>
        ))}
      </div>
    </div>
  );
}
