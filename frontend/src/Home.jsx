import { t } from "./i18n.js";
import { useEffect, useState } from "react";
import { Avatar, Logo, Online, XpBar } from "./ui.jsx";
import { nameCls } from "./cosmetics.js";

const NAV = [
  ["rooms", "🚪", "Xonalar"], ["rewards", "🎁", "Mukofot"], ["rank", "🏆", "Reyting"], ["shop", "🛍", "Do'kon"], ["profile", "👤", "Profil"], ["settings", "⚙️", "Sozlamalar"],
];

export default function Home({ profile, stats, go, send, demo }) {
  // Demoda reyting yo'q; xonalar faqat hisob bilan kirilganda (umumiy baza bor) ishlaydi
  const rooms = !demo || profile?.online;
  useEffect(() => {
    if (demo) return;
    send({ type: "stats" });
    const t = setInterval(() => send({ type: "stats" }), 10000);
    return () => clearInterval(t);
  }, []); // eslint-disable-line
  const [got, setGot] = useState(null);   // olingan kunlik bonus
  useEffect(() => {
    const on = (e) => { setGot(e.detail); setTimeout(() => setGot(null), 3200); };
    window.addEventListener("kj-daily", on);
    return () => window.removeEventListener("kj-daily", on);
  }, []);
  const daily = profile?.daily;
  const nav = [...NAV, ...(profile?.admin ? [["admin", "📊", "Statistika"]] : [])].filter(([k]) => (k !== "rank" || !demo) && (k !== "shop" || !demo) && (k !== "rewards" || !demo) && (k !== "rooms" || rooms));
  return (
    <div className="screen home">
      <div className="hbar">
        <button className="me" onClick={() => go("profile")}>
          <Avatar p={profile} size={46} />
          <div className="meinfo">
            <b><span className={nameCls(profile?.equip?.name)}>{profile?.name}</span>{profile?.vip && <span className="vipbadge">VIP</span>}</b>
            <small>Lv.{profile?.level ?? 1}</small>
            <XpBar profile={profile} />
          </div>
        </button>
        <div className="coins">🪙 {(profile?.coins ?? 0).toLocaleString()}</div>
      </div>

      {!demo && (
        <div className="topact">
          <button className="wdbtn" onClick={() => go("withdraw")}>💸 {t("Pul yechish")}</button>
          <button className="donbtn" onClick={() => go("coins")}>🪙 {t("Tanga olish")}</button>
        </div>
      )}

      <div className="hero"><Logo size={290} /></div>
      {!demo && <Online stats={stats} />}

      {!demo && daily?.ready && (
        <button className="dailybtn" onClick={() => send({ type: "daily" })}>
          🎁 {t("Kunlik bonus:")} <b>+{daily.next} 🪙</b><small>{daily.streak > 0 ? t("{n} kunlik seriya davom etadi", { n: daily.streak }) : t("Har kuni kiring: bonus oshib boradi")}</small>
        </button>
      )}
      {got && <div className="dailygot"><span>🎉 +{got.coins} 🪙</span><small>{t("{n}-kun ketma-ket!", { n: got.streak })}</small></div>}

      <div className="menu">
        {demo
          ? <button className="btn y big" onClick={() => go("bots")}>🎴 {t("Klassik")}<small>{t("Kompyuterga qarshi, tasodifiy raqiblar")}</small></button>
          : <>
              <button className="btn y big" onClick={() => send({ type: "quick" })}>▶ {t("O'ynash")}<small>{t("Onlayn, boshqa o'yinchilar bilan")}</small></button>
              <button className="btn p" onClick={() => go("bots")}>🎴 {t("Klassik")}<small>{t("Kompyuterga qarshi, tasodifiy raqiblar")}</small></button>
            </>}
        {!demo && <button className="btn p" onClick={() => go("pushup")}>💪 {t("Surilish dueli")}<small>{t("Kamera sanaydi, «Boss»ga qarshi 30 soniya")}</small></button>}
        {rooms && <button className="btn b" onClick={() => go("create")}>🏠 {t("Xona yaratish")}</button>}
        {rooms && <button className="btn b" onClick={() => go("rooms")}>🚪 {t("Xonaga kirish")}</button>}
        {demo && <small className="hint">{rooms ? t("Kompyuter raqiblar bilan yoki do'stlar xonasida o'ynang") : t("Demo: kompyuter raqiblar bilan. Xonalar uchun hisob bilan kiring")}</small>}
      </div>

      <div className="nav">
        {nav.map(([k, ic, label]) => (
          <button key={k} onClick={() => go(k)}><span>{ic}{k === "rewards" && (profile?.daily?.ready || profile?.spin?.left > 0) && <i className="navdot" />}</span>{t(label)}</button>
        ))}
      </div>
    </div>
  );
}
