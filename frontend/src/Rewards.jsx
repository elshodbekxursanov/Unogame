import { useEffect, useRef, useState } from "react";
import { TopBar } from "./ui.jsx";
import { t } from "./i18n.js";

const COLORS = ["#ff5252", "#ffb02e", "#ffe27a", "#69f0ae", "#40c4ff", "#b388ff", "#ff7eb6"];

function loadAdsgram() {
  return new Promise((res, rej) => {
    if (window.Adsgram) return res();
    const s = document.createElement("script");
    s.src = "https://sad.adsgram.ai/js/sad.min.js";
    s.onload = res; s.onerror = rej;
    document.head.appendChild(s);
  });
}

function Wheel({ prizes, spin, rot }) {
  const n = prizes.length, seg = 360 / n;
  const bg = `conic-gradient(${prizes.map((_, i) => `${COLORS[i % COLORS.length]} ${i * seg}deg ${(i + 1) * seg}deg`).join(",")})`;
  return (
    <div className="wheelwrap">
      <div className="wpointer">▼</div>
      <div className="wheel" style={{ background: bg, transform: `rotate(${rot}deg)` }}>
        {prizes.map((p, i) => <span key={i} className="wlabel" style={{ transform: `rotate(${(i + 0.5) * seg}deg) translateY(-84px)` }}>{p}</span>)}
        <i className="whub">🎡</i>
      </div>
    </div>
  );
}

export default function Rewards({ data, send, go, profile, spin }) {
  const [rot, setRot] = useState(0);
  const [prize, setPrize] = useState(null);
  const [busy, setBusy] = useState(false);
  const seen = useRef(null);
  useEffect(() => { send({ type: "tasks" }); }, []); // eslint-disable-line
  const p = data?.profile ?? profile;
  const prizes = p?.spin?.prizes ?? [10, 20, 30, 50, 100, 250, 500];
  const left = p?.spin?.left ?? 0;

  useEffect(() => {   // g'ildirak natijasi keldi: kerakli joyga aylantiramiz
    if (!spin || seen.current === spin.k) return;
    seen.current = spin.k;
    const seg = 360 / prizes.length;
    setRot((r) => Math.ceil(r / 360) * 360 + 360 * 5 - (spin.result.index + 0.5) * seg);
    setBusy(true);
    const tm = setTimeout(() => { setPrize(spin.result.coins); setBusy(false); send({ type: "tasks" }); }, 4300);
    return () => clearTimeout(tm);
  }, [spin]); // eslint-disable-line

  const watchAd = async () => {
    try {
      await loadAdsgram();
      const ctl = window.Adsgram.init({ blockId: data.ads.block });
      await ctl.show();
      setTimeout(() => send({ type: "tasks" }), 2500);   // mukofotni server o'zi beradi (Adsgram chaqiradi), keyin yangilaymiz
    } catch { /* reklama yo'q yoki yopildi */ }
  };

  const vipLeft = p?.vip ? Math.max(0, Math.ceil((p.vip_until - Date.now() / 1000) / 86400)) : 0;
  return (
    <div className="screen">
      <TopBar title={t("Mukofotlar")} onBack={() => go("home")} right={<div className="coinbar">🪙 {(p?.coins ?? 0).toLocaleString()}</div>} />
      <div className="list">
        <div className={`panel vipcard ${p?.vip ? "on" : ""}`}>
          <b>👑 VIP</b>
          <small>{t("Kunlik bonus x2, g'ildirakda 2 ta urinish, VIP belgisi")}</small>
          {p?.vip
            ? <span className="vipon">✅ {t("VIP faol: {n} kun qoldi", { n: vipLeft })}</span>
            : <button className="btn y wide shiny" onClick={() => send({ type: "buy_vip" })}>⭐ {data?.vip_stars ?? 100} Stars / {t("{n} kun", { n: data?.vip_days ?? 30 })}</button>}
        </div>

        <div className="panel wheelbox">
          <b>🎡 {t("Omad g'ildiragi")}</b>
          <Wheel prizes={prizes} rot={rot} />
          {prize != null && <div className="prizechip">🎉 +{prize} 🪙</div>}
          <button className="btn y wide" disabled={left < 1 || busy} onClick={() => { setPrize(null); send({ type: "spin" }); }}>
            {busy ? t("Aylanmoqda…") : left > 0 ? t("Aylantirish ({n})", { n: left }) : t("Bugungi urinishlar tugadi")}
          </button>
          <small className="hint">{t("Yutuq do'konda ishlatiladi (pulga yechilmaydi).")}</small>
        </div>

        <div className="panel wdbox">
          <b>🎯 {t("Kunlik topshiriqlar")}</b>
          {(data?.tasks ?? []).map((k) => {
            const done = k.n >= k.goal;
            return (
              <div key={k.key} className="taskrow">
                <div className="tmain">
                  <span>{t(k.title)}</span>
                  <div className="xp"><i style={{ width: `${Math.min(100, (k.n / k.goal) * 100)}%` }} /></div>
                  <small>{k.n}/{k.goal} · +{k.reward} 🪙</small>
                </div>
                {k.claimed ? <span className="tdone">✓</span>
                  : <button className={`pbtn ${done ? "" : "own"}`} disabled={!done} onClick={() => send({ type: "claim_task", key: k.key })}>{t("Olish")}</button>}
              </div>
            );
          })}
          <small className="hint">{t("Topshiriq tangalari do'konda ishlatiladi (pulga yechilmaydi).")}</small>
        </div>

        {data?.ads && (
          <button className="panel adbtn" disabled={data.ads.left < 1} onClick={watchAd}>
            📺 {t("Reklama ko'r")} <b>+{data.ads.coins} 🪙</b> <small>{t("qoldi: {n}", { n: data.ads.left })}</small>
          </button>
        )}

        <button className="panel row" onClick={() => go("rank")}>
          <span>🏆 {t("Haftalik reyting")}<small className="sub"> {data?.prize ? `${t("Sovrin:")} ${data.prize}` : t("Eng yaxshi o'yinchilarga sovrin")}</small></span><i>›</i>
        </button>
      </div>
    </div>
  );
}
