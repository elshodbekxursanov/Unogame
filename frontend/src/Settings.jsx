import { LANGS, getLang, t } from "./i18n.js";
import { getThemeMode, setThemeMode } from "./cosmetics.js";
import { useState } from "react";
import { TopBar } from "./ui.jsx";
import { haptic, setSetting, settings, sfx } from "./sfx.js";

export function Toggles() {
  const [, force] = useState(0);
  const flip = (k) => { setSetting(k, !settings[k]); force((n) => n + 1); if (k === "sound") sfx.play(); else haptic("medium"); };
  return (
    <>
      <button className="panel row" onClick={() => flip("sound")}><span>🔊 {t("Tovush")}</span><i className={`sw ${settings.sound ? "on" : ""}`} /></button>
      <button className="panel row" onClick={() => flip("vibration")}><span>📳 {t("Vibratsiya")}</span><i className={`sw ${settings.vibration ? "on" : ""}`} /></button>
    </>
  );
}

export default function Settings({ go, onLang }) {
  const [, tick] = useState(0);
  return (
    <div className="screen">
      <TopBar title={t("Sozlamalar")} onBack={() => go("home")} />
      <div className="rows">
        <Toggles />
        <div className="panel langrow"><span>🌐 {t("Til")}</span>
          <div className="langs">{LANGS.map(([k, name]) => <button key={k} className={getLang() === k ? "on" : ""} onClick={() => onLang(k)}>{name}</button>)}</div>
        </div>
        <div className="panel langrow"><span>🎨 {t("Mavzu")}</span>
          <div className="langs">
            {[["auto", `🌓 ${t("Avto")}`], ["light", `☀️ ${t("Kunduzgi")}`], ["dark", `🌙 ${t("Tungi")}`]].map(([k, label]) => (
              <button key={k} className={getThemeMode() === k ? "on" : ""} onClick={() => { setThemeMode(k); tick((n) => n + 1); }}>{label}</button>
            ))}
          </div>
        </div>
        <div className="panel row"><span>ℹ️ {t("Versiya")}</span><b>1.0</b></div>
      </div>
    </div>
  );
}
