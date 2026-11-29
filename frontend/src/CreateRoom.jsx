import { useState } from "react";
import { Logo, TopBar } from "./ui.jsx";

export default function CreateRoom({ go, send, defaultName }) {
  const [name, setName] = useState("");
  const [size, setSize] = useState(4);
  const [listed, setListed] = useState(false);

  return (
    <div className="screen">
      <TopBar title="Xona yaratish" onBack={() => go("home")} />
      <div className="mini-logo"><Logo size={170} /></div>

      <label className="lbl" htmlFor="rname">Xona nomi</label>
      <input id="rname" className="field" value={name} maxLength={24} placeholder={`${defaultName || "Mening"} xonasi`} onChange={(e) => setName(e.target.value)} />

      <div className="lbl">Rejim</div>
      <div className="modes">
        <button className="mode on">🃏<span>Klassik</span></button>
        <button className="mode off" disabled>👥<span>2v2</span><i>tez orada</i></button>
      </div>

      <div className="lbl">O'yinchilar soni</div>
      <div className="stepper">
        <button onClick={() => setSize(Math.max(2, size - 1))} disabled={size <= 2}>‹</button>
        <span>{size} o'yinchi</span>
        <button onClick={() => setSize(Math.min(8, size + 1))} disabled={size >= 8}>›</button>
      </div>

      <label className="switchrow panel" htmlFor="listed">
        <span>Ochiq xona<small>{listed ? "Ro'yxatda ko'rinadi, har kim kira oladi" : "Yopiq: faqat kodni bilganlar kiradi"}</small></span>
        <input id="listed" type="checkbox" checked={listed} onChange={(e) => setListed(e.target.checked)} />
        <i className="sw" />
      </label>

      <button className="btn y wide" onClick={() => send({ type: "create", name, size, listed })}>Yaratish</button>
    </div>
  );
}
