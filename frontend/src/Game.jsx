import { t } from "./i18n.js";
import { useEffect, useRef, useState } from "react";
import { TITLES, FX, WINFX, nameCls, theme } from "./cosmetics.js";
import { PlayFx, WinFx } from "./Fx.jsx";
import Card from "./Card.jsx";
import { Avatar } from "./ui.jsx";
import { Toggles } from "./Settings.jsx";
import { haptic, sfx } from "./sfx.js";
import { BRAND } from "./brand.js";

const COLOR_NAMES = { R: "Qizil", Y: "Sariq", G: "Yashil", B: "Ko'k" };
const VAL = { skip: "Skip", reverse: "Reverse", "+2": "+2", wild: "Wild", "+4": "+4" };
const CW = 64; // qo'ldagi karta kengligi (px)

const cardName = (c) => `${c.c === "W" ? "" : t(COLOR_NAMES[c.c]) + " "}${VAL[c.v] ?? c.v}`;

function tickerText(last, nameOf) {
  if (!last) return "";
  const n = nameOf(last.p);
  if (last.a === "play") {
    let out = `${n}: ${cardName(last.card)}`;
    if (last.card.c === "W") out += ` → ${t(COLOR_NAMES[last.color])}`;
    if (last.count > 1) out += ` ×${last.count}`;
    if (last.place) out += `  •  ${t("{name} {n}-o'rinni egalladi", { name: n, n: last.place })}`;
    if (last.victim && last.n > 0) out += `  •  ${t("{name} {n} ta oladi", { name: nameOf(last.victim), n: last.n })}`;
    if (last.victim && last.card.v === "skip") out += `  •  ${t("{name} o'tkazadi", { name: nameOf(last.victim) })}`;
    return out;
  }
  if (last.a === "draw") return t("{name} karta oldi", { name: n });
  if (last.a === "caught") return t("{by} {name} ni ushladi! +2 karta", { by: nameOf(last.by), name: n });
  return "";
}

const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.ceil(s % 60) % 60).padStart(2, "0")}`;

export default function Game({ state, send, emojis = [], onBuy }) {
  const g = state.game;
  const me = state.me;
  const isHost = state.host === me;
  const myTurn = g.turn === me && !g.winner;
  const [pickFor, setPickFor] = useState(null);
  const [multi, setMulti] = useState(null);         // bir xil qiymatli kartalar: nechta tashlashni tanlash {i, same}
  const [moreIdx, setMoreIdx] = useState([]);        // birga tashlanadigan qo'shimcha kartalar (rang tanlashdan keyin yuboriladi)
  const [uno, setUno] = useState(false);
  const [menu, setMenu] = useState(false);
  const [left, setLeft] = useState(0);
  const [w, setW] = useState(window.innerWidth);
  const prevN = useRef(g.discard_n);
  const [bubbles, setBubbles] = useState({});    // o'yinchi -> {e, k}: tepasida ko'rinadigan emoji-reaksiya
  const [emBar, setEmBar] = useState(false);
  const tableRef = useRef(null);
  const [burst, setBurst] = useState(null);     // maxsus karta tashlanganda markazda katta belgi
  const [fxShow, setFxShow] = useState(null);     // oxirgi tashlangan karta effekti
  const prevFx = useRef(g.discard_n);
  useEffect(() => {
    if (g.discard_n === prevFx.current) return;
    prevFx.current = g.discard_n;
    if (g.last?.a !== "play") return;
    const sym = { skip: "⊘", reverse: "⇄", "+2": "+2", "+4": "+4", wild: "🌈" }[g.last.card?.v];
    if (sym) { const k = Date.now(); setBurst({ sym, c: g.last.card.c === "W" ? (g.last.color || "B") : g.last.card.c, k }); setTimeout(() => setBurst((b) => (b?.k === k ? null : b)), 1500); }
    const cfg = FX[state.players.find((p) => p.id === g.last.p)?.fx];
    if (!cfg) return;
    const key = Date.now();
    setFxShow({ cfg, key });
    const t = setTimeout(() => setFxShow((f) => (f?.key === key ? null : f)), 1500);
    return () => clearTimeout(t);
  }, [g.discard_n]); // eslint-disable-line
  useEffect(() => {
    const on = (ev) => {
      const { from, e } = ev.detail;
      const k = Date.now() + Math.random();
      setBubbles((b) => ({ ...b, [from]: { e, k } }));
      setTimeout(() => setBubbles((b) => (b[from]?.k === k ? Object.fromEntries(Object.entries(b).filter(([x]) => x !== from)) : b)), 2300);
    };
    window.addEventListener("kj-react", on);
    return () => window.removeEventListener("kj-react", on);
  }, []);

  // o'yin boshida kartalar birdan emas, bittalab (tez, notekis ritmda) tarqatiladi
  const total0 = Object.values(g.counts).reduce((a, b) => a + b, 0);
  const fresh = useRef(!g.last && !g.winner && Object.values(g.counts).every((c) => c === 7) && total0 > 0);
  const [dealt, setDealt] = useState(fresh.current ? 0 : null);   // null = tarqatish tugagan
  const [vs, setVs] = useState(fresh.current);                     // o'yin boshida "VS" ekrani
  useEffect(() => { if (vs) { const t = setTimeout(() => setVs(false), 2200); return () => clearTimeout(t); } }, []); // eslint-disable-line
  useEffect(() => {
    if (dealt === null || vs) return;
    const need = state.players.length * 7;
    if (dealt >= need) { setDealt(null); return; }
    const t = setTimeout(() => { sfx.play(); setDealt(dealt + 1); }, (5500 / need) * (0.6 + Math.random() * 0.8));
    return () => clearTimeout(t);
  }, [dealt, vs]); // eslint-disable-line
  const dealing = dealt !== null;
  // dealt-ta karta aylana bo'ylab navbat bilan: k-o'yinchiga necha karta tushgan
  const shown = (idx) => {
    if (!dealing) return Infinity;
    const P = state.players.length;
    return Math.floor(dealt / P) + (idx < dealt % P ? 1 : 0);
  };

  useEffect(() => {
    const onResize = () => setW(window.innerWidth);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  // yurish taymeri
  useEffect(() => {
    if (g.winner) return;
    const end = Date.now() + state.turn_left * 1000;
    setLeft(state.turn_left);
    const t = setInterval(() => setLeft(Math.max(0, (end - Date.now()) / 1000)), 250);
    return () => clearInterval(t);
  }, [state]); // eslint-disable-line

  // tovushlar
  useEffect(() => { if (g.discard_n !== prevN.current) { prevN.current = g.discard_n; sfx.play(); } }, [g.discard_n]);
  useEffect(() => { if (myTurn) { sfx.turn(); haptic("medium"); } }, [myTurn]);
  useEffect(() => { if (g.winner) (g.winner === me || (g.ranked && (g.out ?? []).indexOf(me) < 3 && g.out.indexOf(me) >= 0) ? sfx.win() : sfx.lose()); }, [g.winner]); // eslint-disable-line
  useEffect(() => { if (!g.winner && (g.out ?? []).includes(me)) sfx.win(); }, [(g.out ?? []).length]); // eslint-disable-line

  const nameOf = (id) => (id === me ? t("Siz") : state.players.find((p) => p.id === id)?.name ?? id);
  const meIdx = state.players.findIndex((p) => p.id === me);
  const ring = state.players.map((_, k) => state.players[(meIdx + k) % state.players.length]);
  const seats = ring.map((p, k) => {
    const a = 90 + (k * 360) / ring.length;
    const rad = (a * Math.PI) / 180;
    return { p, k, a, cos: Math.cos(rad), sin: Math.sin(rad) };
  });
  const pct = state.turn_total > 0 ? Math.min(100, (left / state.turn_total) * 100) : 0;
  const canCatch = g.vulnerable && g.vulnerable !== me && !g.winner;
  const lastOne = g.vulnerable === me && !g.winner;

  // bir xil qiymatli kartalar guruhi: biri mos kelsa, hammasini birga tashlash mumkin (mos kelmaydigani ham bosiladigan bo'ladi)
  const groupOf = (i) => (g.drawn === null ? g.hand.map((c, j) => j).filter((j) => j !== i && g.hand[j].v === g.hand[i].v) : []);
  const canTap = (i) => g.playable[i] || groupOf(i).length > 0;   // bir xil qiymatli 2+ karta har doim birga tashlanadi
  const play = (i) => {
    if (dealing || !myTurn || !canTap(i)) return;
    haptic("light");
    const same = groupOf(i);
    if (same.length > 0) return setMulti({ i, same, solo: !!g.playable[i] });     // nechtasini tashlaysiz?
    launch(i, []);
  };
  const launch = (i, more) => {
    if (g.hand[i].c === "W") { setMoreIdx(more); return setPickFor(i); }
    send({ type: "play", index: i, more, uno });
    setUno(false);
  };
  const chooseColor = (c) => { send({ type: "play", index: pickFor, more: moreIdx, color: c, uno }); setPickFor(null); setMoreIdx([]); setUno(false); };
  const onUno = () => (lastOne ? send({ type: "uno" }) : setUno(!uno));

  // qo'ldagi kartalarni yoy shaklida joylash
  const myShown = shown(meIdx);
  const handShown = g.hand.map((c, i) => [c, i]).filter(([, i]) => i < myShown);
  const n = handShown.length;
  const mid = (n - 1) / 2;
  const step = n > 1 ? Math.min(CW * 0.78, (w - 28 - CW) / (n - 1)) : 0;
  const ang = Math.min(6, 44 / Math.max(n - 1, 1));
  const rotations = [-14, 9, -3];
  const iWon = g.winner === me;
  const MEDAL = ["🥇", "🥈", "🥉"];
  const medalOf = (i) => MEDAL[i] ?? `#${i + 1}`;
  const myPlace = (g.out ?? []).indexOf(me) + 1;          // do'stlar xonasida: kartam tugagan o'rnim (0 = hali o'ynayapman)
  // kartalar uchib borishi: o'yinchining o'rnidan markazga (tashlanganda) va kolodadan o'yinchiga (olinganda)
  const tw = tableRef.current?.offsetWidth || 360, th = tableRef.current?.offsetHeight || 420;
  const vecTo = (pid, base) => {
    const s = seats.find((x) => x.p.id === pid);
    if (!s) return null;
    return { x: s.cos * 0.4 * tw - base, y: s.sin * 0.41 * th + (s.k === 0 ? th * 0.3 : 0) };
  };
  const playVec = g.last?.a === "play" ? vecTo(g.last.p, 41) : null;     // karta tashlash markazi o'ngroqda (+41px)
  const drawVec = g.last?.a === "draw" ? vecTo(g.last.p, -41) : null;    // koloda markazdan chapda

  return (
    <div className="game">
      <div className="gamebar">
        <div className="timer">⏱ {g.winner ? "—" : mmss(left)}</div>
        <div className="gname">{state.name}{state.stake > 0 && <span className="stakebadge"> 🎯 {state.stake}</span>}</div>
        <button className="gear" onClick={() => setMenu(true)} aria-label={t("Sozlamalar")}>⚙️</button>
      </div>

      <div className="tablewrap" ref={tableRef}>
        <div className="rim" />
        <div className="felt" />

        {seats.map(({ p, k, a, cos, sin }) => {
          const isMe = k === 0;
          const cnt = Math.min(g.counts[p.id], shown(state.players.findIndex((x) => x.id === p.id)));
          const place = (g.out ?? []).indexOf(p.id) + 1;      // kartasi tugagan: o'rin
          const active = g.turn === p.id && !g.winner;
          return (
            <div key={p.id} className="seat" style={{ left: `${50 + 40 * cos}%`, top: `${50 + 41 * sin}%` }}>
              {!isMe && (
                <div className="fan" style={{ transform: `translate(calc(-50% + ${-cos * 54}px), calc(-50% + ${-sin * 54}px)) rotate(${a + 90}deg)` }}>
                  {Array.from({ length: Math.min(cnt, ring.length > 6 ? 4 : 8) }).map((_, i) => <Card key={i} back small className="mini" />)}
                </div>
              )}
              {bubbles[p.id] && (
                <div key={bubbles[p.id].k} className="react">
                  <span className="re">{bubbles[p.id].e}</span>
                  {Array.from({ length: 8 }).map((_, i) => {
                    const a = (i / 8) * Math.PI * 2 + 0.3, d = 44 + (i % 3) * 10;
                    return <i key={i} className="rb" style={{ "--dx": `${Math.cos(a) * d}px`, "--dy": `${Math.sin(a) * d}px`, "--rot": `${(i % 2 ? 1 : -1) * 40}deg`, animationDelay: `${0.12 + i * 0.03}s` }}>{bubbles[p.id].e}</i>;
                  })}
                </div>
              )}
              <div className={`avwrap ${active ? `active ${p.aura || ""}` : ""} ${p.id === state.host ? "host" : ""}`}
                   style={active ? { background: `conic-gradient(#ffd54f ${pct}%, rgba(255,255,255,.22) 0)` } : undefined}>
                <Avatar p={p} size={50} />
                {place > 0 ? <span className="badge medal">{medalOf(place - 1)}</span> : <span className="badge">{cnt}</span>}
                {cnt === 1 && <span className="unotag">{t(BRAND.call)}</span>}
              </div>
              <div className="pname">{p.title && p.title !== "title_new" && TITLES[p.title] && <span className="ti">{TITLES[p.title].icon}</span>}<span className={nameCls(p.nfx)}>{isMe ? t("Siz") : `${p.bot ? "🤖 " : ""}${p.name}`}</span></div>
            </div>
          );
        })}

        <div className="middle">
          <svg className={`dir ${g.direction === 1 ? "cw" : "ccw"}`} viewBox="0 0 200 200">
            <g fill="none" stroke="rgba(130,255,230,.34)" strokeWidth="9" strokeLinecap="round">
              <path d="M38 100 A62 62 0 0 1 100 38" /><path d="M162 100 A62 62 0 0 1 100 162" />
            </g>
            <g fill="rgba(130,255,230,.34)"><polygon points="98,20 126,38 98,56" /><polygon points="102,144 74,162 102,180" /></g>
          </svg>
          {myTurn && g.drawn === null && !dealing && <div className="drawarrow">▼</div>}
          <div className={`stack ${myTurn && g.drawn === null ? "can" : ""}`} onClick={() => !dealing && myTurn && g.drawn === null && send({ type: "draw" })}>
            {[3, 2, 1, 0].map((d) => <div key={d} className="layer" style={{ transform: `translate(${-d * 1.6}px, ${-d * 1.6}px)` }}><Card back /></div>)}
            {drawVec && <div key={`dr${g.draw_left}`} className="flydraw" style={{ "--ex": `${drawVec.x}px`, "--ey": `${drawVec.y}px` }}><Card back small /></div>}
            <small className="left">{g.draw_left}</small>
          </div>
          <div className="discard">
            {g.recent.map((c, i) => {
              const newest = i === g.recent.length - 1;
              return (
                <div key={newest ? `n${g.discard_n}` : `o${g.discard_n - (g.recent.length - 1 - i)}`}
                     className="layer"
                     style={{ transform: `rotate(${rotations[3 - g.recent.length + i]}deg)` }}>
                  <div className={newest && playVec ? "flyin" : ""}
                       style={newest && playVec ? { "--sx": `${playVec.x}px`, "--sy": `${playVec.y}px`, "--sr": `${playVec.x < 0 ? -50 : 50}deg` } : undefined}>
                    <Card card={c} />
                  </div>
                </div>
              );
            })}
            {fxShow && <PlayFx key={fxShow.key} cfg={fxShow.cfg} />}
            {burst && <div key={burst.k} className={`actburst c-${burst.c}`}>{burst.sym}</div>}
            <div className={`colordot c-${g.color}`} title={t(COLOR_NAMES[g.color])} />
          </div>
        </div>
      </div>

      <div className="ticker">{tickerText(g.last, nameOf) || " "}</div>
      <div className="info">
        {g.winner ? (g.ranked ? t("O'yin tugadi: natijalar") : t("🏆 {name} yutdi!", { name: nameOf(g.winner) }))
          : myPlace > 0 ? t("{n}-o'rinni egalladingiz! Qolganlar o'ynayapti…", { n: myPlace })
          : dealing ? t("Kartalar tarqatilmoqda…") : myTurn ? (g.drawn !== null ? t("Tortilgan kartani o'ynang yoki o'tkazing") : t("Sizning yuringiz!"))
          : t("{name} yurmoqda…", { name: nameOf(g.turn) })}
      </div>

      <div className="actions">
        {myTurn && g.drawn !== null && <button className="btn y small" onClick={() => send({ type: "pass" })}>{t("O'tkazish")}</button>}
        {canCatch && <button className="catch pulse" onClick={() => send({ type: "catch" })}>✋ {t("{name} «{call}» demadi!", { name: nameOf(g.vulnerable), call: t(BRAND.call).replace("!", "") })}</button>}
      </div>

      {!g.winner && emojis.length > 0 && (
        <>
          <button className="reactbtn" onClick={() => setEmBar(!emBar)} aria-label={t("Reaksiya")}>😀</button>
          {emBar && <div className="reactbar">{emojis.map((e) => <button key={e} onClick={() => { send({ type: "react", e }); setEmBar(false); }}>{e}</button>)}</div>}
        </>
      )}

      <button className={`calluno bs-${theme.btn} ${uno || lastOne ? "on" : ""} ${lastOne ? "pulse" : ""}`} onClick={onUno}><small>{t(BRAND.callHint)}</small>{t(BRAND.call)}</button>

      <div className="hand">
        {handShown.map(([c, i]) => {
          const can = !dealing && myTurn && canTap(i);
          const j = i;
          const dx = (j - mid) * step - CW / 2;
          const drop = Math.pow(j - mid, 2) * (n > 8 ? 1.1 : 2.4);
          return (
            <div key={i} className={`hc ${dealing ? "dealt" : ""}`} style={{ left: `calc(50% + ${dx}px)`, zIndex: i, transform: `translateY(${drop + (can ? -22 : 0)}px) rotate(${(j - mid) * ang}deg)` }}>
              <Card card={c} disabled={!can} onClick={() => play(i)} />
              {can && g.drawn === null && g.hand.filter((x) => x.v === c.v).length > 1 && <i className="mbadge">×{g.hand.filter((x) => x.v === c.v).length}</i>}
            </div>
          );
        })}
      </div>

      {vs && (
        <div className="vsscreen">
          <div className="vsside a">{state.players.filter((_, i) => i % 2 === 0).map((p) => <div key={p.id} className="vsp"><Avatar p={p} size={74} /><b>{p.id === me ? t("Siz") : p.name}</b></div>)}</div>
          <div className="vsmark">VS</div>
          <div className="vsside b">{state.players.filter((_, i) => i % 2 === 1).map((p) => <div key={p.id} className="vsp"><Avatar p={p} size={74} /><b>{p.name}</b></div>)}</div>
        </div>
      )}
      {g.winner && (
        <div className="modal winmodal">
          {iWon && WINFX[theme.win] && <WinFx cfg={WINFX[theme.win]} />}
          <div className="win">
            <div className="crown">{g.ranked ? medalOf(Math.max(0, myPlace - 1)) : "👑"}</div>
            <div className={`ribbon ${iWon ? "" : "lost"}`}>{g.ranked ? t("{n}-o'rin", { n: myPlace || (g.out ?? []).length }) : iWon ? t("SIZ YUTDINGIZ!") : t("{name} YUTDI!", { name: nameOf(g.winner).toUpperCase() })}</div>
            {g.ranked && (
              <div className="placelist panel">
                {(g.out ?? []).map((id, i) => <div key={id} className={`prow ${id === me ? "me" : ""}`}><b>{medalOf(i)}</b><span>{nameOf(id)}</span></div>)}
              </div>
            )}
            {state.reward && <div className="coinchip">🪙 +{state.reward.coins} &nbsp; ✨ +{state.reward.xp} XP</div>}
            {state.reward?.reduced && <div className="hint">⚠️ {t("Bir xil raqib bilan ko'p o'ynadingiz: mukofot kamaytirildi.")}</div>}
            {!iWon && state.reward?.stake > 0 && onBuy && (
              <div className="lossoffer">
                <b>{t("Yutqazdingiz. Tanga tugab qoldimi?")}</b>
                <button className="btn y wide shiny" onClick={onBuy}>🪙 {t("Tanga olib davom eting")}</button>
              </div>
            )}
            {state.reward?.stake > 0 && (
              <div className={`coinchip ${state.reward.stake_win ? "" : "lostchip"}`}>
                🎯 {state.reward.stake_win ? t("Tikish yutug'i: +{n} 🪙", { n: state.reward.stake_win }) : t("Tikish: -{n} 🪙", { n: state.reward.stake })}
              </div>
            )}
            {state.reward?.bonus > 0 && <div className="hint">🎁 {t("Do'st taklifi bonusi:")} +{state.reward.bonus} 🪙</div>}
            {isHost
              ? <button className="btn y" onClick={() => send({ type: "rematch" })}>▶ {t("Qayta o'ynash")}</button>
              : <p className="hint">{t("Xona egasi yangi o'yin boshlashini kuting…")}</p>}
            <button className="btn p" onClick={() => send({ type: "leave" })}>🏠 {t("Bosh sahifa")}</button>
          </div>
        </div>
      )}
      {multi && (
        <div className="modal" onClick={() => setMulti(null)}>
          <div className="sheet panel multisheet" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Nechta karta tashlaysiz?")}</h3>
            {Array.from({ length: multi.same.length + 1 }).map((_, k) => {
              const c = k + 1;
              if (c === 1 && !multi.solo) return null;       // bosilgan karta o'zi mos emas: kamida 2 ta tashlanadi
              return (
                <button key={c} className="btn y wide multibtn" onClick={() => { const more = multi.same.slice(0, c - 1); const i = multi.i; setMulti(null); launch(i, more); }}>
                  <span className="mcards">{Array.from({ length: Math.min(c, 4) }).map((_, q) => <Card key={q} card={g.hand[multi.i]} small />)}</span>
                  {c === 1 ? t("Faqat 1 ta") : c === multi.same.length + 1 ? t("Hammasi: {n} ta", { n: c }) : t("{n} ta", { n: c })}
                </button>
              );
            })}
            <button className="link" onClick={() => setMulti(null)}>{t("Bekor qilish")}</button>
          </div>
        </div>
      )}
      {pickFor !== null && (
        <div className="modal" onClick={() => setPickFor(null)}>
          <div className="picker" onClick={(e) => e.stopPropagation()}>
            {Object.keys(COLOR_NAMES).map((c) => <button key={c} className={`pick c-${c}`} onClick={() => chooseColor(c)}>{t(COLOR_NAMES[c])}</button>)}
          </div>
        </div>
      )}
      {menu && (
        <div className="modal" onClick={() => setMenu(false)}>
          <div className="sheet panel" onClick={(e) => e.stopPropagation()}>
            <h3>{t("Sozlamalar")}</h3>
            <Toggles />
            <button className="btn r" onClick={() => { setMenu(false); send({ type: "leave" }); }}>{t("O'yindan chiqish")}</button>
            <button className="link" onClick={() => setMenu(false)}>{t("Yopish")}</button>
          </div>
        </div>
      )}
    </div>
  );
}
