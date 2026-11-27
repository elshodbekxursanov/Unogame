import { useEffect, useRef, useState } from "react";
import Card from "./Card.jsx";
import Gallery from "./Gallery.jsx";

const tg = window.Telegram?.WebApp;
const COLOR_NAMES = { R: "Qizil", Y: "Sariq", G: "Yashil", B: "Ko'k" };
const params = new URLSearchParams(location.search);
// Telegramsiz sinash: ?dev=1&name=Ali&id=5
const devUser = params.get("dev")
  ? { id: params.get("id") || String(Math.floor(Math.random() * 1e6)), name: params.get("name") || "Dev" }
  : null;

export default function App() {
  if (params.get("gallery")) return <Gallery />;
  const ws = useRef(null);
  const [state, setState] = useState(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("connecting");
  const [pickFor, setPickFor] = useState(null); // wild karta indeksi
  const [uno, setUno] = useState(false);
  const [joinCode, setJoinCode] = useState(params.get("room") || tg?.initDataUnsafe?.start_param || "");

  const send = (m) => ws.current?.readyState === 1 && ws.current.send(JSON.stringify(m));

  useEffect(() => {
    tg?.ready();
    tg?.expand();
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const sock = new WebSocket(`${proto}://${location.host}/ws`);
    ws.current = sock;
    sock.onopen = () => {
      sock.send(JSON.stringify(devUser ? { dev: devUser } : { initData: tg?.initData || "" }));
      setStatus("open");
      const code = params.get("room") || tg?.initDataUnsafe?.start_param;
      if (code) sock.send(JSON.stringify({ type: "join", code: code.toUpperCase() }));
    };
    sock.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.type === "state") { setState(m); setError(""); }
      else if (m.type === "error") { setError(m.message); tg?.HapticFeedback?.notificationOccurred("error"); }
    };
    sock.onclose = () => setStatus("closed");
    return () => sock.close();
  }, []);

  useEffect(() => { if (error) { const t = setTimeout(() => setError(""), 2500); return () => clearTimeout(t); } }, [error]);

  if (status === "closed") return <div className="center">Aloqa uzildi. Qayta oching.</div>;

  // --- Lobby ---
  if (!state) {
    return (
      <div className="center">
        <h1 className="logo">UNO</h1>
        <button className="btn" onClick={() => send({ type: "create" })}>Yangi xona</button>
        <div className="row">
          <input value={joinCode} maxLength={5} placeholder="Xona kodi"
                 onChange={(e) => setJoinCode(e.target.value.toUpperCase())} />
          <button className="btn alt" onClick={() => send({ type: "join", code: joinCode })}>Qo'shilish</button>
        </div>
        {error && <div className="toast">{error}</div>}
      </div>
    );
  }

  const isHost = state.host === state.me;
  const nameOf = (id) => state.players.find((p) => p.id === id)?.name ?? id;

  // --- Kutish xonasi ---
  if (!state.started) {
    const link = `https://t.me/share/url?url=${encodeURIComponent(`https://t.me/${import.meta.env.VITE_BOT_USERNAME || ""}?start=${state.code}`)}&text=${encodeURIComponent("UNO o'ynaymiz! Xona: " + state.code)}`;
    return (
      <div className="center">
        <h2>Xona: <span className="code">{state.code}</span></h2>
        <ul className="players">{state.players.map((p) => <li key={p.id}>{p.name}{p.id === state.host && " 👑"}</li>)}</ul>
        {import.meta.env.VITE_BOT_USERNAME && (
          <button className="btn alt" onClick={() => (tg ? tg.openTelegramLink(link) : window.open(link))}>Do'stlarni taklif qilish</button>
        )}
        {isHost
          ? <button className="btn" disabled={state.players.length < 2} onClick={() => send({ type: "start" })}>Boshlash</button>
          : <p>Xona egasi boshlashini kuting…</p>}
        {error && <div className="toast">{error}</div>}
      </div>
    );
  }

  // --- O'yin ---
  const g = state.game;
  const myTurn = g.turn === state.me && !g.winner;

  const play = (i) => {
    if (!myTurn || !g.playable[i]) return;
    if (g.hand[i].c === "W") return setPickFor(i);
    send({ type: "play", index: i, uno });
    setUno(false);
  };
  const chooseColor = (c) => { send({ type: "play", index: pickFor, color: c, uno }); setPickFor(null); setUno(false); };

  // O'yinchilarni stol chetida aylana bo'ylab joylashtirish: men pastda (90°)
  const meIdx = state.players.findIndex((p) => p.id === state.me);
  const ring = state.players.map((_, k) => state.players[(meIdx + k) % state.players.length]);
  const seats = ring.map((p, k) => {
    const a = 90 + (k * 360) / ring.length;
    const rad = (a * Math.PI) / 180;
    return { p, k, a, cos: Math.cos(rad), sin: Math.sin(rad) };
  });
  const PALETTE = ["#8e24aa", "#00897b", "#f4511e", "#3949ab", "#c0a000", "#d81b60"];

  return (
    <div className="game">
      <div className="tablewrap">
        <div className="felt" />

        {seats.map(({ p, k, a, cos, sin }) => {
          const isMe = k === 0;
          const n = g.counts[p.id];
          return (
            <div key={p.id} className="seat" style={{ left: `${50 + 43 * cos}%`, top: `${50 + 41 * sin}%` }}>
              {!isMe && (
                <div className="fan" style={{ transform: `translate(calc(-50% + ${-cos * 50}px), calc(-50% + ${-sin * 50}px)) rotate(${a + 90}deg)` }}>
                  {Array.from({ length: Math.min(n, 7) }).map((_, i) => <Card key={i} back small className="mini" />)}
                </div>
              )}
              <div className={`avatar ${g.turn === p.id && !g.winner ? "active" : ""}`} style={{ background: PALETTE[state.players.findIndex((x) => x.id === p.id) % 6] }}>
                {p.name.slice(0, 1).toUpperCase()}
                <span className="badge">{n}</span>
                {n === 1 && <span className="unotag">UNO!</span>}
              </div>
              <div className="pname">{isMe ? "Siz" : p.name}</div>
            </div>
          );
        })}

        <div className="middle">
          <div className={`dir ${g.direction === 1 ? "cw" : "ccw"}`}>↻</div>
          <div className="pile" onClick={() => myTurn && g.drawn === null && send({ type: "draw" })}>
            <Card back className={myTurn && g.drawn === null ? "can" : ""} />
            <small>{g.draw_left}</small>
          </div>
          <div className="pile">
            <Card card={g.top} />
            <div className={`colordot c-${g.color}`} title={COLOR_NAMES[g.color]} />
          </div>
        </div>
      </div>

      <div className="info">
        {g.winner
          ? `🏆 ${nameOf(g.winner)} yutdi!`
          : myTurn ? (g.drawn !== null ? "Tortilgan kartani o'ynang yoki o'tkazing" : "Sizning yuringiz!") : `${nameOf(g.turn)} yurmoqda…`}
      </div>

      <div className="actions">
        {myTurn && g.drawn !== null && <button className="btn alt" onClick={() => send({ type: "pass" })}>O'tkazish</button>}
        {g.winner && isHost && <button className="btn" onClick={() => send({ type: "rematch" })}>Qayta o'ynash</button>}
        <button className={`unobtn ${uno ? "on" : ""}`} onClick={() => setUno(!uno)}>UNO!</button>
      </div>

      <div className="hand">
        {g.hand.map((c, i) => (
          <Card key={i} card={c} disabled={!myTurn || !g.playable[i]} onClick={() => play(i)} />
        ))}
      </div>

      {pickFor !== null && (
        <div className="modal" onClick={() => setPickFor(null)}>
          <div className="picker" onClick={(e) => e.stopPropagation()}>
            {Object.keys(COLOR_NAMES).map((c) => <button key={c} className={`pick c-${c}`} onClick={() => chooseColor(c)}>{COLOR_NAMES[c]}</button>)}
          </div>
        </div>
      )}
      {error && <div className="toast">{error}</div>}
    </div>
  );
}
