import { t } from "./i18n.js";
import { useState } from "react";
import { Avatar, Logo, StakePicker, TopBar } from "./ui.jsx";
import { BRAND } from "./brand.js";

// Serverdagi bot ismlari bilan bir xil tartibda (backend/uno/rooms.py)
const KEY = "uno-bots";

function load() {
  try { const n = Number(localStorage.getItem(KEY)); return n >= 1 && n <= 5 ? n : 3; } catch { return 3; }
}

export default function Bots({ go, send, profile }) {
  const [n, setN] = useState(load);
  const [stake, setStake] = useState(0);
  const set = (v) => { setN(v); try { localStorage.setItem(KEY, String(v)); } catch { /* xotira yopiq */ } };

  return (
    <div className="screen">
      <TopBar title={t("Klassik")} onBack={() => go("home")} />
      <div className="mini-logo"><Logo size={150} /></div>

      <div className="lbl">{t("Raqiblar soni (har o'yinda tasodifiy ismlar)")}</div>
      <div className="stepper">
        <button onClick={() => set(Math.max(1, n - 1))} disabled={n <= 1} aria-label={t("Kamaytirish")}>‹</button>
        <span>{t("{n} ta bot", { n })}</span>
        <button onClick={() => set(Math.min(5, n + 1))} disabled={n >= 5} aria-label={t("Ko'paytirish")}>›</button>
      </div>

      <div className="botrow panel">
        <div className="botme"><Avatar p={{ id: "me", name: t("Siz") }} size={50} /><small>{t("Siz")}</small></div>
        <span className="vs">VS</span>
        <div className="botlist">
          {Array.from({ length: n }).map((_, i) => (
            <div key={i} className="botone"><Avatar p={{ id: "bot-" + i, name: "?" }} size={46} /><small>🎲 {t("Tasodifiy")}</small></div>
          ))}
        </div>
      </div>

      <StakePicker value={stake} onChange={setStake} coins={profile?.coins ?? 0} bots onBuy={() => go("coins")} />

      <ul className="botnotes">
        <li>{t("Botlar o'z navbatida o'ynaydi, ba'zan «{call}» deyishni unutadi: ularni ushlab oling!", { call: t(BRAND.call) })}</li>
        <li>{t("Siz «{call}» demasangiz, ular sizni ushlab oladi.", { call: t(BRAND.call) })}</li>
        <li>{t("Reytingga ta'sir qilmaydi. G'alaba: 🪙 +60 va ✨ +60 XP, qatnashish: +15 / +20.")}</li>
      </ul>

      <button className="btn y wide" onClick={() => send({ type: "solo", bots: n, stake })}>▶ {t("Boshlash")}</button>
    </div>
  );
}
