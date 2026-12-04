import { t } from "./i18n.js";
import { useState } from "react";
import { Logo, StakePicker, TopBar } from "./ui.jsx";

export default function CreateRoom({ go, send, defaultName, profile }) {
  const [stake, setStake] = useState(0);
  const [name, setName] = useState("");
  const [size, setSize] = useState(4);
  const [listed, setListed] = useState(false);

  return (
    <div className="screen">
      <TopBar title={t("Xona yaratish")} onBack={() => go("home")} />
      <div className="mini-logo"><Logo size={170} /></div>

      <label className="lbl" htmlFor="rname">{t("Xona nomi")}</label>
      <input id="rname" className="field" value={name} maxLength={24} placeholder={t("{n} xonasi", { n: defaultName || t("Mening") })} onChange={(e) => setName(e.target.value)} />

      <div className="lbl">{t("Rejim")}</div>
      <div className="modes">
        <button className="mode on">🃏<span>{t("Klassik")}</span></button>
        <button className="mode off" disabled>👥<span>2v2</span><i>{t("tez orada")}</i></button>
      </div>

      <div className="lbl">{t("O'yinchilar soni")}</div>
      <div className="stepper">
        <button onClick={() => setSize(Math.max(2, size - 1))} disabled={size <= 2}>‹</button>
        <span>{t("{n} o'yinchi", { n: size })}</span>
        <button onClick={() => setSize(Math.min(8, size + 1))} disabled={size >= 8}>›</button>
      </div>

      <StakePicker value={stake} onChange={setStake} coins={profile?.coins ?? 0} onBuy={() => go("coins")} />

      <label className="switchrow panel" htmlFor="listed">
        <span>{t("Ochiq xona")}<small>{listed ? t("Ro'yxatda ko'rinadi, har kim kira oladi") : t("Yopiq: faqat kodni bilganlar kiradi")}</small></span>
        <input id="listed" type="checkbox" checked={listed} onChange={(e) => setListed(e.target.checked)} />
        <i className="sw" />
      </label>

      <button className="btn y wide" onClick={() => send({ type: "create", name, size, listed, stake })}>{t("Yaratish")}</button>
    </div>
  );
}
