import { t } from "./i18n.js";
import { useEffect, useState } from "react";
import { Avatar, TopBar } from "./ui.jsx";
import Card from "./Card.jsx";
import { FX, TABLES, TITLES, WINFX, bgFor, nameCls, titleStyle } from "./cosmetics.js";
import { PlayFx, WinFx } from "./Fx.jsx";
import { BOT, IdChip, SupportBtn } from "./ui.jsx";

// narxga qarab noyoblik darajasi
const RARITY = [
  [0, "Oddiy", "#9aa0b4"], [400, "Noyob", "#4aa3ff"], [900, "Epik", "#b36bff"], [1600, "Afsonaviy", "#ffb02e"], [4999, "Mifik", "#ff4f7a"], [99999, "Ilohiy", "#7dffe0"],
];
const rarityOf = (price) => RARITY.find(([max]) => price <= max);

const SAMPLE = { c: "R", v: "7" };
function Preview({ it, me }) {
  if (it.cat === "back") return <Card back backId={it.id} className="pvcard" />;
  if (it.cat === "skin") return <div className="pvcards"><Card card={SAMPLE} skinId={it.id} className="pvcard" /><Card card={{ c: "B", v: "+2" }} skinId={it.id} className="pvcard" /></div>;
  if (it.cat === "table") { const t = TABLES[it.id]; return <div className="tablepv" style={{ background: t.felt, boxShadow: `0 0 0 5px rgba(255,255,255,.12), 0 0 18px ${t.glow}`, border: "5px solid transparent", backgroundClip: "padding-box" }}><i style={{ background: t.rim }} /></div>; }
  if (it.cat === "frame") return <Avatar p={{ ...me, frame: it.id, photo: null }} size={54} />;
  if (it.cat === "title") return <span className={`tbadge big ${TITLES[it.id]?.shine ? "shine" : ""}`} style={titleStyle(it.id)}>{TITLES[it.id]?.icon} {t(it.name)}</span>;
  if (it.cat === "fx") return FX[it.id] ? <div className="fxpv"><Card back small className="pvcard" /><PlayFx loop cfg={FX[it.id]} /></div> : <span className="hint">{t("Effektsiz")}</span>;
  if (it.cat === "win") return WINFX[it.id] ? <div className="winpv"><WinFx small cfg={WINFX[it.id]} /></div> : <span style={{ fontSize: 40 }}>👑</span>;
  if (it.cat === "name") return <b className={nameCls(it.id)} style={{ fontSize: 18 }}>{me?.name || t("Siz")}</b>;
  if (it.cat === "aura") return <div className={`avwrap active ${it.id}`}><Avatar p={{ ...me, photo: null, frame: null, equip: null }} size={50} /></div>;
  if (it.cat === "btn") return <button className={`calluno pvbtn bs-${it.id}`} tabIndex={-1}><small>{t("BOSING")}</small>{t("OXIRGI!")}</button>;
  if (it.cat === "emoji") return <div className="emojipv">{it.emojis.join(" ")}</div>;
  return <div className="bgpv" data-bgp={it.id} style={{ background: bgFor(it.id) }} />;
}

export default function Shop({ data, send, go, tp, initial = "back" }) {
  const [cat, setCat] = useState(initial);
  const [sure, setSure] = useState(null);   // sotishni tasdiqlash: bosilgan buyum id'si
  useEffect(() => { send({ type: "shop" }); send({ type: "topup_info" }); }, []); // eslint-disable-line
  const [copied, setCopied] = useState(false);
  const [upl, setUpl] = useState(false);    // chek rasmi yuklanmoqda
  const [sentOk, setSentOk] = useState(false);
  useEffect(() => { if (tp?.sent) { setUpl(false); setSentOk(true); } }, [tp]);
  // rasmni kichraytirib (<=1280px, JPEG) serverga yuboramiz
  const sendReceipt = (file) => {
    if (!file) return;
    setUpl(true);
    const img = new Image();
    img.onload = () => {
      const k = Math.min(1, 1280 / Math.max(img.width, img.height));
      const c = document.createElement("canvas");
      c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      send({ type: "receipt", image: c.toDataURL("image/jpeg", 0.82) });
      URL.revokeObjectURL(img.src);
    };
    img.onerror = () => setUpl(false);
    img.src = URL.createObjectURL(file);
  };
  const cur = tp?.topup ?? tp?.pending?.[0];   // kutilayotgan kartali to'lov
  const card = tp?.card;
  const p = data?.profile;
  const owned = new Set(p?.owned ?? []);
  const cats = data?.cats ?? {};
  const items = (data?.items ?? []).filter((i) => i.cat === cat);
  const packs = Object.entries(data?.packs ?? {});
  const used = (it) => (it.cat === "emoji" ? owned.has(it.id) : p?.equip?.[it.cat] === it.id);
  return (
    <div className="screen">
      <TopBar title={t("Do'kon")} onBack={() => go("home")} right={<div className="coinbar">🪙 {(p?.coins ?? 0).toLocaleString()}</div>} />
      <div className="shop-tabs">
        <button className={cat === "coins" ? "on" : ""} onClick={() => setCat("coins")}>🪙 {t("Tanga olish")}</button>
        {Object.entries(cats).map(([k, name]) => <button key={k} className={cat === k ? "on" : ""} onClick={() => setCat(k)}>{t(name)}</button>)}
      </div>
      {!data && <div className="empty">{t("Yuklanmoqda…")}</div>}
      <div className="list">
        {cat === "coins" && (
          <div className="packs">
            {cur && card && (
              <div className="panel tpbox">
                <b>{t("Kartaga o'tkazing:")} {cur.som.toLocaleString()} {t("so'm")}</b>
                <button className="cardnum" onClick={() => { navigator.clipboard?.writeText(card.number); setCopied(true); setTimeout(() => setCopied(false), 1800); }}>{card.number} <small>{copied ? t("Nusxalandi ✓") : t("Nusxalash")}</small></button>
                {card.owner && <small>{card.owner}</small>}
                <IdChip id={cur.user_id} />
                <small className="wdwarn">{t("Chekni yuborganda ID raqamingizni ham yozing (yuqorida).")}</small>
                <small>{t("To'lovdan keyin chek rasmini botga yuboring: admin tekshirib, tangani qo'shadi ({n} 🪙).", { n: cur.coins.toLocaleString() })}</small>
                <label className={`invbtn upl ${upl ? "busy" : ""}`}>
                  {upl ? t("Yuborilmoqda…") : `📎 ${t("Chek rasmini tanlab yuborish")}`}
                  <input type="file" accept="image/*" hidden disabled={upl} onChange={(e) => { sendReceipt(e.target.files?.[0]); e.target.value = ""; }} />
                </label>
                {(tp?.bot || BOT) ? <button className="invbtn alt" onClick={() => { const u = `https://t.me/${tp?.bot || BOT}`; if (window.Telegram?.WebApp?.openTelegramLink) window.Telegram.WebApp.openTelegramLink(u); else window.open(u, "_blank"); }}>📎 {t("Chekni botga yuborish")}</button> : <small className="wdwarn">{t("Chek rasmini shu bot chatiga yuboring.")}</small>}
                <small className="wdwarn">{cur.receipt || sentOk ? `✅ ${t("Chek yuborilgan, admin tekshirmoqda…")}` : t("Chek hali yuborilmagan")}</small>
              </div>
            )}
            <SupportBtn username={tp?.support || data?.support} />
            <p className="hint">{t("Telegram Stars yoki so'm bilan to'lanadi. Sotib olingan tangalar do'konda ishlatiladi yoki komissiya bilan yechiladi.")}</p>
            {packs.map(([id, k]) => (
              <div key={id} className="panel pack">
                <span className="pk">🪙 {k.coins.toLocaleString()}<small>{t(k.title)}</small></span>
                <span className="packrow">
                  <button className="st" onClick={() => send({ type: "buy_coins", pack: id, method: "stars" })}>⭐ {k.stars} <small>Stars</small></button>
                  {data?.card_pay && <button className="sm" onClick={() => send({ type: "topup", pack: id })}>🏦 {k.som.toLocaleString()} {t("so'm")}</button>}
                  {data?.som_pay && <button className="sm" onClick={() => send({ type: "buy_coins", pack: id, method: "som" })}>💳 {k.som.toLocaleString()} {t("so'm")}</button>}
                </span>
              </div>
            ))}
          </div>
        )}
        {cat === "coins" && <small className="hint">{t("Muammo bo'lsa botga yozing: /yordam xabar")}</small>}
        <div className="shopgrid" style={{ display: cat === "coins" ? "none" : undefined }}>
          {items.map((it) => {
            const has = owned.has(it.id);
            return (
              <div key={it.id} className="panel shopitem" style={{ "--rc": rarityOf(it.price)[2] }}>
                <span className="rar">{t(rarityOf(it.price)[1])}</span>
                <div className="pv"><Preview it={it} me={p} /></div>
                <b>{it.icon} {t(it.name)}</b>
                {it.cat === "emoji" && has
                  ? <button className="pbtn own" disabled>{t("✓ Sizda bor")}</button>
                  : has
                    ? <button className={`pbtn ${used(it) ? "on" : "own"}`} disabled={used(it)} onClick={() => send({ type: "equip", item: it.id })}>{used(it) ? t("✓ Tanlangan") : t("Tanlash")}</button>
                    : <button className="pbtn" disabled={(p?.coins ?? 0) < it.price} onClick={() => send({ type: "buy", item: it.id })}>🪙 {it.price}</button>}
                {has && it.price > 0 && (
                  <button className={`sellbtn ${sure === it.id ? "sure" : ""}`}
                          onClick={() => { if (sure === it.id) { send({ type: "sell", item: it.id }); setSure(null); } else setSure(it.id); }}>
                    {sure === it.id ? t("Ha, sotaman: +{n} 🪙", { n: Math.floor(it.price * (data?.sell_rate ?? 0.5)) }) : t("Sotish +{n} 🪙", { n: Math.floor(it.price * (data?.sell_rate ?? 0.5)) })}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
