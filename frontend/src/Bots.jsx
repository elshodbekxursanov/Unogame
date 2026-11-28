import { useState } from "react";
import { Avatar, Logo, TopBar } from "./ui.jsx";
import { BRAND } from "./brand.js";

// Serverdagi bot ismlari bilan bir xil tartibda (backend/uno/rooms.py)
const NAMES = ["Ali", "Vali", "Sardor", "Bobur", "Jasur"];
const KEY = "uno-bots";

function load() {
  try { const n = Number(localStorage.getItem(KEY)); return n >= 1 && n <= 5 ? n : 3; } catch { return 3; }
}

export default function Bots({ go, send }) {
  const [n, setN] = useState(load);
  const set = (v) => { setN(v); try { localStorage.setItem(KEY, String(v)); } catch { /* xotira yopiq */ } };

  return (
    <div className="screen">
      <TopBar title="Botlar bilan o'ynash" onBack={() => go("home")} />
      <div className="mini-logo"><Logo size={150} /></div>

      <div className="lbl">Raqiblar soni</div>
      <div className="stepper">
        <button onClick={() => set(Math.max(1, n - 1))} disabled={n <= 1} aria-label="Kamaytirish">‹</button>
        <span>{n} ta bot</span>
        <button onClick={() => set(Math.min(5, n + 1))} disabled={n >= 5} aria-label="Ko'paytirish">›</button>
      </div>

      <div className="botrow panel">
        <div className="botme"><Avatar p={{ id: "me", name: "Siz" }} size={50} /><small>Siz</small></div>
        <span className="vs">VS</span>
        <div className="botlist">
          {NAMES.slice(0, n).map((name) => (
            <div key={name} className="botone"><Avatar p={{ id: "bot-" + name, name }} size={46} /><small>🤖 {name}</small></div>
          ))}
        </div>
      </div>

      <ul className="botnotes">
        <li>Botlar o'z navbatida o'ynaydi, ba'zan «{BRAND.call}» deyishni unutadi: ularni ushlab oling!</li>
        <li>Siz «{BRAND.call}» demasangiz, ular sizni ushlab oladi.</li>
        <li>Reytingga ta'sir qilmaydi. G'alaba: <b>🪙 +40</b> va <b>✨ +60 XP</b>, qatnashish: +10 / +20.</li>
      </ul>

      <button className="btn y wide" onClick={() => send({ type: "solo", bots: n })}>▶ Boshlash</button>
    </div>
  );
}
