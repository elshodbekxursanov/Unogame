import { useState } from "react";
import { TopBar } from "./ui.jsx";
import { haptic, setSetting, settings, sfx } from "./sfx.js";

export function Toggles() {
  const [, force] = useState(0);
  const flip = (k) => { setSetting(k, !settings[k]); force((n) => n + 1); if (k === "sound") sfx.play(); else haptic("medium"); };
  return (
    <>
      <button className="panel row" onClick={() => flip("sound")}><span>🔊 Tovush</span><i className={`sw ${settings.sound ? "on" : ""}`} /></button>
      <button className="panel row" onClick={() => flip("vibration")}><span>📳 Vibratsiya</span><i className={`sw ${settings.vibration ? "on" : ""}`} /></button>
    </>
  );
}

export default function Settings({ go }) {
  return (
    <div className="screen">
      <TopBar title="Sozlamalar" onBack={() => go("home")} />
      <div className="rows">
        <Toggles />
        <div className="panel row"><span>🌐 Til</span><b>O'zbekcha</b></div>
        <div className="panel row"><span>ℹ️ Versiya</span><b>1.0</b></div>
      </div>
    </div>
  );
}
