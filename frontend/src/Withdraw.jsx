import { t } from "./i18n.js";
import { useEffect, useState } from "react";
import { BOT, SupportBtn, TopBar, shareLink } from "./ui.jsx";
import { BRAND } from "./brand.js";

const STATUS = { pending: ["⏳ Ko'rib chiqilmoqda", "#ffd84a"], paid: ["✅ To'landi", "#5be08a"], rejected: ["❌ Rad etildi (tanga qaytarildi)", "#ff8a8a"] };

export default function Withdraw({ data, send, go, profile }) {
  const [coins, setCoins] = useState("");
  const [details, setDetails] = useState("");
  useEffect(() => { send({ type: "withdraw_info" }); }, []); // eslint-disable-line
  useEffect(() => { if (data?.created) { setCoins(""); setDetails(""); } }, [data]);
  const cfg = data?.config;
  const p = data?.profile ?? profile;
  const refs = p?.referrals ?? 0;
  const paidC = p?.paid ?? 0;                                    // sotib olingan (komissiya bilan yechiladi)
  const free = Math.max(0, (p?.coins ?? 0) - (p?.locked ?? 0) - paidC);   // to'liq kursda yechiladi
  const pct = cfg?.paid_percent ?? 0;
  const avail = free + (pct > 0 ? paidC : 0);
  const n = Number(coins) || 0;
  const som = cfg ? Math.floor((Math.min(n, free) * cfg.rate) / 1000 + (Math.max(0, n - free) * cfg.rate * pct) / 100000) : 0;
  const pending = data?.items?.some((w) => w.status === "pending");
  const okRefs = cfg ? data?.exempt || refs >= cfg.min_refs : false;
  const can = cfg && okRefs && !pending && n >= cfg.min_coins && n <= avail && details.trim().length >= 8;
  return (
    <div className="screen">
      <TopBar title={t("Pul yechish")} onBack={() => go("home")} />
      <div className="list">
        <SupportBtn username={data?.support} />
        <div className="panel wdbox">
          <div className="wdbal">🪙 {(p?.coins ?? 0).toLocaleString()}</div>
          <small>{t("Yechish mumkin:")} <b>{free.toLocaleString()}</b>{paidC > 0 && (pct > 0 ? ` · ${t("sotib olingan")} ${paidC.toLocaleString()} (${t("{n}% bilan", { n: pct })})` : ` · ${t("sotib olingan")} ${paidC.toLocaleString()} (${t("faqat do'konda")})`)}{(p?.locked ?? 0) > 0 && ` · ${t("bonus")} ${Math.min(p.locked, p.coins).toLocaleString()} (${t("faqat do'konda")})`}</small>
          {cfg && <small>{t("1000 tanga = {a} so'm · eng kami {b} tanga ({c} so'm)", { a: cfg.rate, b: cfg.min_coins.toLocaleString(), c: cfg.min_som.toLocaleString() })}<br />{t("Kunlik limit: {n} tanga", { n: cfg.daily_max.toLocaleString() })}</small>}
        </div>
        {cfg && data?.exempt && <div className="panel wdbox"><b>✅ {t("Siz uchun do'st taklif qilish shart emas.")}</b></div>}
        {cfg && !data?.exempt && (
          <div className="panel wdbox">
            <b>{t("Shart: {n} ta do'st taklif qiling", { n: cfg.min_refs })}</b>
            <div className="xp"><i style={{ width: `${Math.min(100, (refs / cfg.min_refs) * 100)}%` }} /></div>
            <small>{Math.min(refs, cfg.min_refs)} / {cfg.min_refs} {t("do'st (do'st birinchi o'yinini tugatgach hisoblanadi)")}</small>
            {BOT && !okRefs && <button className="invbtn" onClick={() => shareLink(t("{b} o'ynaymiz! Kiring, birinchi o'yinda bonus olasiz:", { b: BRAND.name }), `ref_${p?.id}`)}>📨 {t("Do'stni taklif qil")}</button>}
          </div>
        )}
        <div className="panel wdbox">
          <label htmlFor="wdn">{t("Necha tanga yechasiz")}</label>
          <input id="wdn" className="field" inputMode="numeric" value={coins} onChange={(e) => setCoins(e.target.value.replace(/\D/g, ""))} placeholder={cfg ? String(cfg.min_coins) : ""} />
          {n > 0 && <small>≈ {som.toLocaleString()} {t("so'm")}</small>}
          <label htmlFor="wdd">{t("Karta raqami yoki telefon")}</label>
          <input id="wdd" className="field" value={details} maxLength={60} onChange={(e) => setDetails(e.target.value)} placeholder="8600 1234 5678 9012" />
          <button className="btn y wide shiny" disabled={!can} onClick={() => send({ type: "withdraw", coins: n, details })}>💸 {t("So'rov yuborish")}</button>
          {!okRefs && cfg && <small className="wdwarn">{t("Avval {n} ta do'stingizni taklif qiling (yuqoridagi tugma).", { n: cfg.min_refs })}</small>}
          {pending && <small className="wdwarn">{t("Avvalgi so'rovingiz ko'rib chiqilmoqda, tugagach yangisini yuborasiz.")}</small>}
          <small className="wdnote">{t("So'rov adminga yuboriladi va to'lov qo'lda amalga oshiriladi. Tanga so'rov paytida ushlab turiladi, rad etilsa qaytariladi. Soxta yoki ko'p akkauntli taklif aniqlansa, so'rov rad etiladi.")}</small>
        </div>
        {data?.created && <div className="panel wdbox" style={{ borderColor: "#5be08a" }}>✅ {t("So'rov yuborildi. Natija haqida bot orqali xabar keladi.")}</div>}
        {(data?.items ?? []).map((w) => (
          <div key={w.id} className="panel wdrow">
            <span><b>#{w.id}</b> · {w.coins.toLocaleString()} 🪙 → {w.som.toLocaleString()} {t("so'm")}</span>
            <small style={{ color: STATUS[w.status]?.[1] }}>{t(STATUS[w.status]?.[0] ?? "")}</small>
          </div>
        ))}
      </div>
    </div>
  );
}
