import { useEffect, useRef, useState } from "react";
import Card from "./Card.jsx";
import Gallery from "./Gallery.jsx";
import { LocalSocket } from "./offline.js";

const tg = window.Telegram?.WebApp;
const COLOR_NAMES = { R: "Qizil", Y: "Sariq", G: "Yashil", B: "Ko'k" };
const VAL = { skip: "Skip", reverse: "Reverse", "+2": "+2", wild: "Wild", "+4": "+4" };
const PALETTE = ["#8e24aa", "#00897b", "#f4511e", "#3949ab", "#c79100", "#d81b60"];
const params = new URLSearchParams(location.search);
// Telegramsiz sinash: ?dev=1&name=Ali&id=5
const devUser = params.get("dev")
  ? { id: params.get("id") || String(Math.floor(Math.random() * 1e6)), name: params.get("name") || "Dev" }
  : null;
const CW = 64; // qo'ldagi karta kengligi (px)

const cardName = (c) => `${c.c === "W" ? "" : COLOR_NAMES[c.c] + " "}${VAL[c.v] ?? c.v}`;

function tickerText(last, nameOf) {
  if (!last) return "";
  const n = nameOf(last.p);
  if (last.a === "play") {
    let t = `${n}: ${cardName(last.card)}`;
    if (last.card.c === "W") t += ` → ${COLOR_NAMES[last.color]}`;
    if (last.n > 0) t += `  •  ${nameOf(last.victim)} ${last.n} ta oladi`;
    if (last.card.v === "skip") t += `  •  ${nameOf(last.victim)} o'tkazadi`;
    return t;
  }
  if (last.a === "draw") return `${n} karta oldi`;
  if (last.a === "caught") return `${nameOf(last.by)} ${n} ni ushladi! +2 karta`;
  return "";
}

export default function App() {
  const ws = useRef(null);
  const [state, setState] = useState(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("connecting");
  const [pickFor, setPickFor] = useState(null);
  const [uno, setUno] = useState(false);
  const [left, setLeft] = useState(0);
  const [w, setW] = useState(window.innerWidth);
  const [joinCode, setJoinCode] = useState(params.get("room") || tg?.initDataUnsafe?.start_param || "");

  const send = (m) => ws.current?.readyState === 1 && ws.current.send(JSON.stringify(m));

  useEffect(() => {
    tg?.ready();
    tg?.expand();
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const sock = __OFFLINE__ ? new LocalSocket() : new WebSocket(`${proto}://${location.host}/ws`);
    ws.current = sock;
    sock.onopen = () => {
      sock.send(JSON.stringify(devUser ? { dev: devUser } : { initData: tg?.initData || "" }));
      setStatus("open");
      const code = params.get("room") || tg?.initDataUnsafe?.start_param;
      if (code) sock.send(JSON.stringify({ type: "join", code: code.toUpperCase() }));
      else if (params.get("quick")) sock.send(JSON.stringify({ type: "quick" }));
    };
    sock.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.type === "state") { setState(m); setError(""); }
      else if (m.type === "left") setState(null);
      else if (m.type === "error") { setError(m.message); tg?.HapticFeedback?.notificationOccurred("error"); }
    };
    sock.onclose = () => setStatus("closed");
    const onResize = () => setW(window.innerWidth);
    window.addEventListener("resize", onResize);
    return () => { sock.close(); window.removeEventListener("resize", onResize); };
  }, []);

  useEffect(() => { if (error) { const t = setTimeout(() => setError(""), 2800); return () => clearTimeout(t); } }, [error]);

  // yurish taymeri
  useEffect(() => {
    if (!state?.game || state.game.winner) return;
    const end = Date.now() + state.turn_left * 1000;
    setLeft(state.turn_left);
    const t = setInterval(() => setLeft(Math.max(0, (end - Date.now()) / 1000)), 250);
    return () => clearInterval(t);
  }, [state]);

  if (status === "closed") return <div className="center">Aloqa uzildi. Qayta oching.</div>;

  // --- Lobby ---
  if (!state) {
    return (
      <div className="center">
        <h1 className="logo">UNO</h1>
        {__OFFLINE__ ? (
          <>
            <button className="btn big" onClick={() => send({ type: "quick" })}>▶ O'ynash</button>
            <small className="hint">Demo: 4 ta kompyuter raqib bilan</small>
          </>
        ) : (
          <>
            <button className="btn big" onClick={() => send({ type: "quick" })}>⚡ Tez o'yin</button>
            <small className="hint">5 kishi yig'ilishi bilan o'zi boshlanadi</small>
            <button className="btn alt" onClick={() => send({ type: "create" })}>👥 Do'stlar bilan o'ynash</button>
            <div className="row">
              <input value={joinCode} maxLength={5} placeholder="Xona kodi"
                     onChange={(e) => setJoinCode(e.target.value.toUpperCase())} />
              <button className="btn alt" disabled={joinCode.length < 5} onClick={() => send({ type: "join", code: joinCode })}>Kirish</button>
            </div>
          </>
        )}
        {error && <div className="toast">{error}</div>}
      </div>
    );
  }

  const isHost = state.host === state.me;
  const nameOf = (id) => (id === state.me ? "Siz" : state.players.find((p) => p.id === id)?.name ?? id);

  // --- Kutish xonasi ---
  if (!state.started) {
    const bot = import.meta.env.VITE_BOT_USERNAME;
    const link = `https://t.me/share/url?url=${encodeURIComponent(`https://t.me/${bot}?start=${state.code}`)}&text=${encodeURIComponent("UNO o'ynaymiz! Xona: " + state.code)}`;
    return (
      <div className="center">
        {state.public ? <h2>⚡ Tez o'yin</h2> : <h2>Xona: <span className="code">{state.code}</span></h2>}
        <div className="slots">
          {Array.from({ length: state.size }).map((_, i) => {
            const p = state.players[i];
            return (
              <div key={i} className={`slot ${p ? "full" : ""}`} style={p ? { background: PALETTE[i % 6] } : undefined} title={p?.name}>
                {p ? p.name.slice(0, 1).toUpperCase() : "?"}
              </div>
            );
          })}
        </div>
        <div className="hint">{state.public ? `Raqiblar qidirilmoqda… ${state.players.length}/${state.size}` : `${state.players.length} / ${state.size} o'yinchi`}</div>
        <ul className="players">{state.players.map((p) => <li key={p.id}>{p.name}{p.id === state.host && " 👑"}</li>)}</ul>
        {bot && !state.public && (
          <button className="btn alt" onClick={() => (tg ? tg.openTelegramLink(link) : window.open(link))}>📨 Do'stlarni taklif qilish</button>
        )}
        {isHost
          ? <button className="btn" disabled={state.players.length < 2} onClick={() => send({ type: "start" })}>{state.public ? "Hozir boshlash" : "Boshlash"}</button>
          : <p className="hint">Boshlanishini kuting…</p>}
        <button className="link" onClick={() => send({ type: "leave" })}>Chiqish</button>
        {error && <div className="toast">{error}</div>}
      </div>
    );
  }

  // --- O'yin ---
  const g = state.game;
  const myTurn = g.turn === state.me && !g.winner;
  const meIdx = state.players.findIndex((p) => p.id === state.me);
  const ring = state.players.map((_, k) => state.players[(meIdx + k) % state.players.length]);
  const seats = ring.map((p, k) => {
    const a = 90 + (k * 360) / ring.length;
    const rad = (a * Math.PI) / 180;
    return { p, k, a, cos: Math.cos(rad), sin: Math.sin(rad) };
  });
  const pct = state.turn_total > 0 ? Math.min(100, (left / state.turn_total) * 100) : 0;
  const canCatch = g.vulnerable && g.vulnerable !== state.me && !g.winner;
  const lastOne = g.vulnerable === state.me && !g.winner;

  const play = (i) => {
    if (!myTurn || !g.playable[i]) return;
    if (g.hand[i].c === "W") return setPickFor(i);
    send({ type: "play", index: i, uno });
    setUno(false);
  };
  const chooseColor = (c) => { send({ type: "play", index: pickFor, color: c, uno }); setPickFor(null); setUno(false); };
  const onUno = () => (lastOne ? send({ type: "uno" }) : setUno(!uno));

  // qo'ldagi kartalarni yoy shaklida joylash
  const n = g.hand.length;
  const mid = (n - 1) / 2;
  const step = n > 1 ? Math.min(CW * 0.78, (w - 28 - CW) / (n - 1)) : 0;
  const ang = Math.min(6, 44 / Math.max(n - 1, 1));
  const rotations = [-14, 9, -3];

  return (
    <div className="game">
      <div className="tablewrap">
        <div className="rim" />
        <div className="felt" />

        {seats.map(({ p, k, a, cos, sin }) => {
          const isMe = k === 0;
          const cnt = g.counts[p.id];
          const active = g.turn === p.id && !g.winner;
          return (
            <div key={p.id} className="seat" style={{ left: `${50 + 40 * cos}%`, top: `${50 + 41 * sin}%` }}>
              {!isMe && (
                <div className="fan" style={{ transform: `translate(calc(-50% + ${-cos * 54}px), calc(-50% + ${-sin * 54}px)) rotate(${a + 90}deg)` }}>
                  {Array.from({ length: Math.min(cnt, 8) }).map((_, i) => <Card key={i} back small className="mini" />)}
                </div>
              )}
              <div className={`avwrap ${active ? "active" : ""}`}
                   style={active ? { background: `conic-gradient(#ffd54f ${pct}%, rgba(255,255,255,.22) 0)` } : undefined}>
                <div className="avatar" style={{ background: PALETTE[state.players.findIndex((x) => x.id === p.id) % 6] }}>
                  {p.name.slice(0, 1).toUpperCase()}
                </div>
                <span className="badge">{cnt}</span>
                {cnt === 1 && <span className="unotag">UNO!</span>}
              </div>
              <div className="pname">{isMe ? "Siz" : p.name}</div>
            </div>
          );
        })}

        <div className="middle">
          <svg className={`dir ${g.direction === 1 ? "cw" : "ccw"}`} viewBox="0 0 200 200">
            <g fill="none" stroke="rgba(130,255,230,.32)" strokeWidth="9" strokeLinecap="round">
              <path d="M38 100 A62 62 0 0 1 100 38" /><path d="M162 100 A62 62 0 0 1 100 162" />
            </g>
            <g fill="rgba(130,255,230,.32)"><polygon points="98,20 126,38 98,56" /><polygon points="102,144 74,162 102,180" /></g>
          </svg>
          <div className={`stack ${myTurn && g.drawn === null ? "can" : ""}`} onClick={() => myTurn && g.drawn === null && send({ type: "draw" })}>
            {[3, 2, 1, 0].map((d) => <div key={d} className="layer" style={{ transform: `translate(${-d * 1.6}px, ${-d * 1.6}px)` }}><Card back /></div>)}
            <small className="left">{g.draw_left}</small>
          </div>
          <div className="discard">
            {g.recent.map((c, i) => {
              const newest = i === g.recent.length - 1;
              return (
                <div key={newest ? `n${g.discard_n}` : `o${g.discard_n - (g.recent.length - 1 - i)}`}
                     className={`layer ${newest ? "drop" : ""}`}
                     style={{ transform: `rotate(${rotations[3 - g.recent.length + i]}deg)` }}>
                  <Card card={c} />
                </div>
              );
            })}
            <div className={`colordot c-${g.color}`} title={COLOR_NAMES[g.color]} />
          </div>
        </div>
      </div>

      <div className="ticker">{tickerText(g.last, nameOf) || " "}</div>
      <div className="info">
        {g.winner ? `🏆 ${nameOf(g.winner)} yutdi!`
          : myTurn ? `${g.drawn !== null ? "Tortilgan kartani o'ynang yoki o'tkazing" : "Sizning yuringiz!"} · ${Math.ceil(left)}s`
          : `${nameOf(g.turn)} yurmoqda… ${Math.ceil(left)}s`}
      </div>

      <div className="actions">
        {myTurn && g.drawn !== null && <button className="btn small" onClick={() => send({ type: "pass" })}>O'tkazish</button>}
        <button className={`unobtn ${uno || lastOne ? "on" : ""} ${lastOne ? "pulse" : ""}`} onClick={onUno}>UNO!</button>
        {canCatch && <button className="catch pulse" onClick={() => send({ type: "catch" })}>✋ {nameOf(g.vulnerable)} UNO demadi!</button>}
      </div>

      <div className="hand">
        {g.hand.map((c, i) => {
          const can = myTurn && g.playable[i];
          const dx = (i - mid) * step - CW / 2;
          const drop = Math.pow(i - mid, 2) * (n > 8 ? 1.1 : 2.4);
          return (
            <div key={i} className="hc" style={{ left: `calc(50% + ${dx}px)`, zIndex: i, transform: `translateY(${drop + (can ? -22 : 0)}px) rotate(${(i - mid) * ang}deg)` }}>
              <Card card={c} disabled={!can} onClick={() => play(i)} />
            </div>
          );
        })}
      </div>

      {g.winner && (
        <div className="modal">
          <div className="winner">
            <div className="trophy">🏆</div>
            <h2>{g.winner === state.me ? "Siz yutdingiz!" : `${nameOf(g.winner)} yutdi!`}</h2>
            {isHost && <button className="btn" onClick={() => send({ type: "rematch" })}>Qayta o'ynash</button>}
            {!isHost && <p className="hint">Xona egasi yangi o'yin boshlashini kuting…</p>}
            <button className="link" onClick={() => send({ type: "leave" })}>Chiqish</button>
          </div>
        </div>
      )}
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
