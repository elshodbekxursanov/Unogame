import { useState } from "react";
import { Logo, StakePicker, TopBar } from "./ui.jsx";
import { t } from "./i18n.js";

// Onlayn o'yin: boshqa odamlar bilan, ixtiyoriy tikish bilan (bir xil tikishdagilar bitta xonaga yig'iladi)
export default function Quick({ go, send, profile }) {
  const [stake, setStake] = useState(0);
  return (
    <div className="screen">
      <TopBar title={t("Onlayn o'yin")} onBack={() => go("home")} />
      <div className="mini-logo"><Logo size={150} /></div>
      <p className="hint">{t("Boshqa o'yinchilar bilan: 5 kishi yig'ilishi bilan o'yin boshlanadi. Tikish bir xil bo'lganlar bir xonaga tushadi.")}</p>
      <StakePicker value={stake} onChange={setStake} coins={profile?.coins ?? 0} onBuy={() => go("coins")} />
      <button className="btn y wide" onClick={() => send({ type: "quick", stake })}>🔎 {t("Raqib qidirish")}</button>
    </div>
  );
}
