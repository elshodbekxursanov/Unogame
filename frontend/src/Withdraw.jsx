import { useEffect, useState } from "react";
import { TopBar } from "./ui.jsx";

const STATUS = { pending: ["⏳ Ko'rib chiqilmoqda", "#ffd84a"], paid: ["✅ To'landi", "#5be08a"], rejected: ["❌ Rad etildi (tanga qaytarildi)", "#ff8a8a"] };

export default function Withdraw({ data, send, go, profile }) {
  const [coins, setCoins] = useState("");
  const [details, setDetails] = useState("");
  useEffect(() => { send({ type: "withdraw_info" }); }, []); // eslint-disable-line
  useEffect(() => { if (data?.created) { setCoins(""); setDetails(""); } }, [data]);
  const cfg = data?.config;
  const p = data?.profile ?? profile;
  const refs = p?.referrals ?? 0;
  const free = Math.max(0, (p?.coins ?? 0) - Math.min(p?.locked ?? 0, p?.coins ?? 0));   // yechish mumkin
  const n = Number(coins) || 0;
  const som = cfg ? Math.floor((n * cfg.rate) / 1000) : 0;
  const pending = data?.items?.some((w) => w.status === "pending");
  const okRefs = cfg ? refs >= cfg.min_refs : false;
  const can = cfg && okRefs && !pending && n >= cfg.min_coins && n <= free && details.trim().length >= 8;
  return (
    <div className="screen">
      <TopBar title="Pul yechish" onBack={() => go("profile")} />
      <div className="list">
        <div className="panel wdbox">
          <div className="wdbal">🪙 {(p?.coins ?? 0).toLocaleString()}</div>
          <small>Yechish mumkin: <b>{free.toLocaleString()}</b>{(p?.locked ?? 0) > 0 && ` · sotib olingan ${Math.min(p.locked, p.coins).toLocaleString()} 🔒 (faqat do'konda)`}</small>
          {cfg && <small>1000 tanga = {cfg.rate} so'm · eng kami {cfg.min_coins.toLocaleString()} tanga ({cfg.min_som.toLocaleString()} so'm)</small>}
        </div>
        {cfg && (
          <div className="panel wdbox">
            <b>Shart: {cfg.min_refs} ta do'st taklif qiling</b>
            <div className="xp"><i style={{ width: `${Math.min(100, (refs / cfg.min_refs) * 100)}%` }} /></div>
            <small>{Math.min(refs, cfg.min_refs)} / {cfg.min_refs} do'st (do'st birinchi o'yinini tugatgach hisoblanadi)</small>
          </div>
        )}
        <div className="panel wdbox">
          <label htmlFor="wdn">Necha tanga yechasiz</label>
          <input id="wdn" className="field" inputMode="numeric" value={coins} onChange={(e) => setCoins(e.target.value.replace(/\D/g, ""))} placeholder={cfg ? String(cfg.min_coins) : ""} />
          {n > 0 && <small>≈ {som.toLocaleString()} so'm</small>}
          <label htmlFor="wdd">Karta raqami yoki telefon</label>
          <input id="wdd" className="field" value={details} maxLength={60} onChange={(e) => setDetails(e.target.value)} placeholder="8600 1234 5678 9012" />
          <button className="btn y wide" disabled={!can} onClick={() => send({ type: "withdraw", coins: n, details })}>💸 So'rov yuborish</button>
          {!okRefs && cfg && <small className="wdwarn">Avval {cfg.min_refs} ta do'stingizni taklif qiling (Profil → Do'stni taklif qil).</small>}
          {pending && <small className="wdwarn">Avvalgi so'rovingiz ko'rib chiqilmoqda, tugagach yangisini yuborasiz.</small>}
          <small className="wdnote">So'rov adminga yuboriladi va to'lov qo'lda amalga oshiriladi. Tanga so'rov paytida ushlab turiladi, rad etilsa qaytariladi. Soxta yoki ko'p akkauntli taklif aniqlansa, so'rov rad etiladi.</small>
        </div>
        {data?.created && <div className="panel wdbox" style={{ borderColor: "#5be08a" }}>✅ So'rov yuborildi. Natija haqida bot orqali xabar keladi.</div>}
        {(data?.items ?? []).map((w) => (
          <div key={w.id} className="panel wdrow">
            <span><b>#{w.id}</b> · {w.coins.toLocaleString()} 🪙 → {w.som.toLocaleString()} so'm</span>
            <small style={{ color: STATUS[w.status]?.[1] }}>{STATUS[w.status]?.[0]}</small>
          </div>
        ))}
      </div>
    </div>
  );
}
