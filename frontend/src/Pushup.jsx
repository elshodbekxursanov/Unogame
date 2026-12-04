import { t } from "./i18n.js";
import { useEffect, useMemo, useRef, useState } from "react";
import { Avatar, BOT, GameSwitch, shareLink } from "./ui.jsx";
import { EXERCISES, EX_KEYS, makeCounter } from "./repCounter.js";
import { haptic, sfx } from "./sfx.js";
import "./fit.css";

const MODEL = "/models/pose_landmarker_lite.task";
const BONES = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24], [23, 25], [24, 26], [25, 27], [26, 28]];
const STAKES = [0, 100, 400, 800, 2000];
const LG_COL = [["#e0a070", "#8a4d1f"], ["#8ec1ff", "#3a6fd1"], ["#ffd36b", "#c98a12"], ["#d6a2ff", "#7d3fd0"], ["#ff9a6b", "#d12a1a"]];

let posePromise = null;   // model bir marta yuklanadi
function loadPose() {
  if (!posePromise) {
    posePromise = (async () => {
      const { FilesetResolver, PoseLandmarker } = await import("@mediapipe/tasks-vision");
      const fs = await FilesetResolver.forVisionTasks("/mediapipe/wasm");
      const opts = (delegate) => ({ baseOptions: { modelAssetPath: MODEL, delegate }, runningMode: "VIDEO", numPoses: 1 });
      try { return await PoseLandmarker.createFromOptions(fs, opts("GPU")); }
      catch { return await PoseLandmarker.createFromOptions(fs, opts("CPU")); }
    })().catch((e) => { posePromise = null; throw e; });
  }
  return posePromise;
}

// Do'kondan olinadigan uslublar: liga qalqoni ranglari va skelet rangi (jang paytida chiziladi)
const LG_SKIN = { lg_gold: ["#ffe27a", "#c98a12"], lg_neon: ["#4dfcff", "#b13dff"], lg_flame: ["#ffd36b", "#e5320f"], lg_ice: ["#d6f6ff", "#4aa3d9"] };
const SKEL = { skel_mint: "#3ddc97", skel_orange: "#ff7a18", skel_blue: "#4aa3ff", skel_pink: "#ff6fb5", skel_gold: "#ffc83d", skel_red: "#ff4d5e", skel_purple: "#b36bff", skel_cyan: "#4df0ff", skel_lime: "#b6ff3d", skel_white: "#ffffff", skel_neon: "#39ff14" };
const HERO = { hero_athlete: "💪", hero_karate: "🥋", hero_ninja: "🥷", hero_robot: "🤖", hero_zombie: "🧟", hero_wolf: "🐺", hero_pirate: "🏴‍☠️", hero_lion: "🦁", hero_alien: "👽", hero_dino: "🦖", hero_vampire: "🧛", hero_mage: "🧙", hero_dragon: "🐉", hero_eagle: "🦅", hero_tiger: "🐯", hero_prince: "🤴", hero_super: "🦸", hero_flame: "🔥", hero_devil: "😈", hero_king: "👑", hero_ghost: "👻", hero_titan: "🗿" };
const ARENA = {
  arena_dark: "radial-gradient(ellipse at 50% -8%, #5a2aa8 0%, transparent 55%), linear-gradient(#1a0836,#0d0420)",
  arena_purple: "radial-gradient(ellipse at 50% -8%, #b04bff 0%, transparent 60%), linear-gradient(#3a0d6b,#160430)",
  arena_blue: "radial-gradient(ellipse at 50% -8%, #2f7bff 0%, transparent 60%), linear-gradient(#08265a,#030d24)",
  arena_green: "radial-gradient(ellipse at 50% -8%, #1fbf7a 0%, transparent 60%), linear-gradient(#0a3b2a,#031610)",
  arena_red: "radial-gradient(ellipse at 50% -8%, #ff3d4d 0%, transparent 60%), linear-gradient(#4a0a14,#1c0307)",
  arena_sunset: "linear-gradient(#ff7a3d,#b0306e 45%,#2a0f5a)",
  arena_gold: "radial-gradient(ellipse at 50% -8%, #ffd84a 0%, transparent 60%), linear-gradient(#5a3a05,#1c1202)",
  arena_galaxy: "radial-gradient(circle at 20% 20%, #7a3dff 0, transparent 40%), radial-gradient(circle at 80% 60%, #ff3da8 0, transparent 40%), #080318",
};
const arenaBg = (id) => ARENA[id] || ARENA.arena_dark;
function Hero({ id, size = 46 }) { return <div className="hero" style={{ width: size, height: size, fontSize: size * 0.55 }}>{HERO[id] || "💪"}</div>; }
function TabBar({ tab, setTab, dot }) {
  const tabs = [["fight", "🥊", "Jang"], ["tasks", "🎯", "Vazifa"], ["tour", "🏆", "Turnir"], ["hero", "🦸", "Qahramon"], ["shop", "🛍", "Do'kon"]];
  return <div className="tabbar">{tabs.map(([k, ic, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}><span>{ic}</span>{t(l)}{k === "tasks" && dot && <i className="dot" />}</button>)}</div>;
}
const skelColor = (id, now = 0) => (id === "skel_rainbow" ? `hsl(${(now / 8) % 360} 90% 60%)` : id === "skel_fire" ? `hsl(${20 + Math.abs(Math.sin(now / 160)) * 25} 100% 55%)` : SKEL[id] || SKEL.skel_mint);

function Badge({ idx = 0, cls = "lgbadge", skin }) {
  const [a, b] = LG_SKIN[skin] || LG_COL[idx] || LG_COL[0];
  const id = "lg" + idx + (skin || "") + cls.replace(/\s/g, "");
  return (
    <svg className={cls} viewBox="0 0 60 80" role="img" aria-label="league">
      <defs><linearGradient id={id} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={a} /><stop offset="1" stopColor={b} /></linearGradient></defs>
      <path d="M30 2 56 12v28c0 18-14 30-26 38C18 70 4 58 4 40V12Z" fill={`url(#${id})`} stroke="#fff" strokeOpacity=".5" strokeWidth="1.5" />
      <path d="M30 9 50 17v23c0 13-10 22-20 29C20 62 10 53 10 40V17Z" fill="none" stroke="#000" strokeOpacity=".22" strokeWidth="1.5" />
      {Array.from({ length: idx + 1 }).map((_, i) => <path key={i} d={`M19 ${28 + i * 8} 30 ${22 + i * 8} 41 ${28 + i * 8}`} fill="none" stroke="#fff" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />)}
    </svg>
  );
}

function ExIcon({ ex }) { return <svg viewBox="0 0 24 24"><path d={EXERCISES[ex].icon} /></svg>; }

const exName = (ex) => t(EXERCISES[ex]?.name || "Otjimaniya");

const leftText = (s) => { const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600); return d > 0 ? t("{d} kun {h} soat", { d, h }) : t("{h} soat", { h: Math.max(1, h) }); };
const MEDAL = ["🥇", "🥈", "🥉"];

function Tournament({ data, profile }) {
  const wk = data?.weekly || [];
  const prizes = data?.prizes || [];
  const mine = wk.findIndex((r) => r.id === profile?.id);
  const last = data?.last?.rows || [];
  const won = last.find((r) => r.id === profile?.id);
  return (
    <div className="card tour">
      <div className="lbl"><span>🏆 {t("Haftalik turnir")}</span><span>⏳ {leftText(data?.week_left ?? 0)}</span></div>
      {won && <div className="won">{MEDAL[won.place - 1]} {t("O'tgan hafta {n}-o'rin! Sovrin: +{c} 🪙", { n: won.place, c: won.coins })}</div>}
      <div className="prizes">{prizes.map((c, i) => <b key={i}>{MEDAL[i]} {c} 🪙</b>)}</div>
      {wk.slice(0, 5).map((r, i) => (
        <div key={r.id} className={"row" + (r.id === profile?.id ? " me" : "")}>
          <span className="n">{i + 1}</span><Avatar p={r} size={28} /><b>{r.name}</b><small>{t("{n} duel", { n: r.duels })}</small><em>{r.reps}</em>
        </div>
      ))}
      {!wk.length && <p className="tip">{t("Bu hafta hali hech kim o'ynamagan. Birinchi bo'ling!")}</p>}
      {mine > 4 && <div className="row me"><span className="n">{mine + 1}</span><b>{t("Siz")}</b><small>{t("{n} duel", { n: wk[mine].duels })}</small><em>{wk[mine].reps}</em></div>}
      <p className="tip" style={{ marginTop: 8 }}>{t("Hafta davomida eng ko'p takror qilgan 3 kishi sovrin oladi (kamida {n} duel). Sovrin tangasi do'konda ishlatiladi.", { n: data?.min_duels ?? 3 })}</p>
      {last.length > 0 && !won && <p className="tip">{t("O'tgan hafta g'oliblari:")} {last.map((r) => `${MEDAL[r.place - 1]} ${r.name}`).join("  ")}</p>}
    </div>
  );
}

function FitShop({ shop, profile, send, go, tab, setTab, heroes }) {
  const all = shop?.fit_cats || { hero: "Qahramon", skel: "Skelet rangi", lgskin: "Liga qalqoni", arena: "Arena" };
  const cats = heroes ? { hero: all.hero } : Object.fromEntries(Object.entries(all).filter(([k]) => k !== "hero"));
  const [cat0, setCat] = useState(heroes ? "hero" : "skel");
  const cat = cats[cat0] ? cat0 : Object.keys(cats)[0];
  useEffect(() => { send({ type: "shop" }); }, []); // eslint-disable-line
  const owned = new Set(profile?.owned || []);
  const eq = profile?.equip || {};
  const items = (shop?.items || []).filter((i) => i.cat === cat);
  return (
    <div className="fit" style={{ "--arena": arenaBg(eq.arena) }}><div className="fit-in">
      <div className="hd"><div className="brand">{heroes ? t("QAHRAMONLAR") : t("FIT DO'KON")}</div><div className="coinp">🪙 {(profile?.coins ?? 0).toLocaleString()}</div></div>
      {heroes && <div className="card me-card"><Hero id={eq.hero} size={64} /><div><b>{t(shop?.items?.find((i) => i.id === eq.hero)?.name || "Sportchi")}</b><small>{t("Tanlangan qahramon")}</small></div></div>}
      {!heroes && <div className="exs cats">
        {Object.entries(cats).map(([k, name]) => <button key={k} className={"ex" + (cat === k ? " on" : "")} onClick={() => setCat(k)}><b>{t(name)}</b></button>)}
      </div>}
      <div className="grid2">
        {items.map((it) => {
          const have = owned.has(it.id) || it.price === 0, on = eq[it.cat] === it.id;
          return (
            <div key={it.id} className={"card item" + (on ? " on" : "") + (it.price >= 2000 ? " r3" : it.price >= 1000 ? " r2" : it.price >= 500 ? " r1" : "")}>
              <div className="pv">
                {it.cat === "hero" ? <Hero id={it.id} size={74} />
                  : it.cat === "arena" ? <div className="arn" style={{ background: arenaBg(it.id) }} />
                  : it.cat === "skel"
                  ? <svg viewBox="0 0 60 60"><g stroke={it.id === "skel_rainbow" ? "url(#rb)" : skelColor(it.id)} strokeWidth="4" strokeLinecap="round" fill="none"><defs><linearGradient id="rb"><stop offset="0" stopColor="#ff4d5e" /><stop offset=".33" stopColor="#ffd84a" /><stop offset=".66" stopColor="#3ddc97" /><stop offset="1" stopColor="#4aa3ff" /></linearGradient></defs><path d="M30 12v22M14 20l16-4 16 4M30 34l-10 18M30 34l10 18" /><circle cx="30" cy="8" r="3.5" fill={it.id === "skel_rainbow" ? "#fff" : skelColor(it.id)} /></g></svg>
                  : <Badge idx={2} skin={it.id} cls="lgbadge sm" />}
              </div>
              <b>{t(it.name)}</b>
              {on ? <span className="pill">✓ {t("Tanlangan")}</span>
                : have ? <button className="sec" onClick={() => send({ type: "equip", item: it.id })}>{t("Tanlash")}</button>
                : <button className="sec buy" disabled={(profile?.coins ?? 0) < it.price} onClick={() => send({ type: "buy", item: it.id })}>🪙 {it.price}</button>}
            </div>
          );
        })}
      </div>
      <p className="tip">{t("Faqat ko'rinish: o'yin natijasiga ta'sir qilmaydi.")}</p>
      <p className="tip">{t("Uno va Push-up uchun tanga bitta: bu yerda ham, Uno do'konida ham shu balans ishlatiladi.")}</p>
      <button className="sec" style={{ width: "100%" }} onClick={() => { send({ type: "shop" }); go("shop"); }}>🃏 {t("Uno do'koni")}</button>
    </div><TabBar tab={tab} setTab={setTab} /></div>
  );
}

function Lobby({ data, du, tasks, go, profile, ex, setEx, onBoss, busy, send, err, tab, setTab }) {
  const me = data?.me;
  const lg = me?.league || { name: "Rookie", idx: 0, lp: 0 };
  const [stake, setStake] = useState(0);
  const [code, setCode] = useState("");
  const [listed, setListed] = useState(false);
  const fitTasks = (tasks?.tasks || []).filter((k) => k.key.startsWith("fit"));
  const rooms = (du?.rooms?.rooms || []).filter((r) => r.stake <= (profile?.coins ?? 0));
  useEffect(() => {
    send({ type: "tasks" });
    const i = setInterval(() => send({ type: "duel_rooms" }), 6000);
    send({ type: "duel_rooms" });
    return () => clearInterval(i);
  }, []); // eslint-disable-line
  return (
    <div className="fit" style={{ "--arena": arenaBg(profile?.equip?.arena) }}><div className="fit-in">
      <div className="hd">
        <div className="brand">FIT DUEL</div>
        <div className="hr"><div className="coinp">🪙 {(profile?.coins ?? 0).toLocaleString()}</div><GameSwitch game="pushup" go={go} /></div>
      </div>
      <div className="card me-card"><Hero id={profile?.equip?.hero} size={56} /><div><b>{profile?.name}</b><small>Lv.{profile?.level ?? 1}</small></div></div>

      {tab === "fight" && <>
      <div className="card rank">
        <Badge idx={lg.idx} skin={profile?.equip?.lgskin} />
        <div className="rk">
          <h2>{lg.name.toUpperCase()}<span>{lg.lp} LP</span></h2>
          <div className="bar"><i style={{ width: `${lg.lp}%` }} /></div>
          <div className="chips"><b>{me?.elo ?? 1300} ELO</b><b>{me?.wins ?? 0}W / {me?.games ?? 0}G</b><b>{t("rekord")} {me?.bests?.[ex] ?? 0}</b></div>
        </div>
      </div>

      <div className="exs">
        {EX_KEYS.map((k) => (
          <button key={k} className={"ex" + (ex === k ? " on" : "")} onClick={() => setEx(k)}>
            <ExIcon ex={k} /><b>{exName(k)}</b><small>{me?.bests?.[k] ?? 0} {t("rekord")}</small>
          </button>
        ))}
      </div>

      <button className="cta" disabled={busy} onClick={onBoss}>🤖 {busy ? t("Yuklanmoqda…") : t("«Boss»ga qarshi")}<small>{t("Bepul mashq, tanga va XP olasiz")}</small></button>

      <div className="card">
        <div className="lbl"><span>⚔️ {t("1vs1: haqiqiy raqib bilan")}</span></div>
        <div className="stakes">
          {STAKES.map((s) => <button key={s} className={stake === s ? "on" : ""} disabled={s > (profile?.coins ?? 0)} onClick={() => setStake(s)}>{s === 0 ? t("Bepul") : s}</button>)}
        </div>
        <div className="two">
          <button className="sec" onClick={() => send({ type: "duel_quick", stake, ex })}>⚡ {t("Raqib qidirish")}</button>
          <button className="sec" onClick={() => send({ type: "duel_create", stake, ex, listed })}>🏠 {t("Xona yaratish")}</button>
        </div>
        <label className="chk"><input type="checkbox" checked={listed} onChange={(e) => setListed(e.target.checked)} />{t("Ochiq xona (ro'yxatda ko'rinadi)")}</label>
        <div className="join">
          <input value={code} maxLength={5} placeholder={t("Xona kodi")} onChange={(e) => setCode(e.target.value.replace(/[^A-Za-z]/g, "").toUpperCase())} />
          <button className="sec" disabled={code.length !== 5} onClick={() => send({ type: "duel_join", code })}>{t("Kirish")}</button>
        </div>
        {stake > 0 && <p className="tip" style={{ marginTop: 10 }}>{t("Hamma {n} 🪙 tikadi, g'olib hammasini oladi.", { n: stake })}</p>}
      </div>

      </>}
      {tab === "fight" && rooms.length > 0 && (
        <div className="card">
          <div className="lbl"><span>🚪 {t("Ochiq xonalar")}</span></div>
          {rooms.map((r) => (
            <div className="row" key={r.code}>
              <span className="pill">{exName(r.ex)}</span><b>{r.host}</b>
              <small>{r.stake ? `🎯 ${r.stake}` : t("Bepul")}</small>
              <button className="sec" style={{ padding: "6px 12px" }} onClick={() => send({ type: "duel_join", code: r.code })}>{t("Kirish")}</button>
            </div>
          ))}
        </div>
      )}

      {tab === "tasks" && fitTasks.length > 0 && (
        <div className="card">
          <div className="lbl"><span>🎯 {t("Bugungi topshiriqlar")}</span></div>
          {fitTasks.map((k) => (
            <div key={k.key} className={"task" + (k.claimed ? " done" : "")}>
              <div className="t1"><span>{t(k.title)}</span>
                {k.claimed ? <small>✓</small> : k.n >= k.goal ? <button onClick={() => send({ type: "claim_task", key: k.key })}>+{k.reward} 🪙</button> : <small>{k.n}/{k.goal} · +{k.reward} 🪙</small>}
              </div>
              <div className="bar"><i style={{ width: `${Math.min(100, (k.n / k.goal) * 100)}%` }} /></div>
            </div>
          ))}
        </div>
      )}

      {tab === "tasks" && !fitTasks.length && <p className="tip">{t("Yuklanmoqda…")}</p>}
      {tab === "tour" && <Tournament data={data} profile={profile} />}

      {tab === "tour" && !!data?.top?.length && (
        <div className="card">
          <div className="lbl"><span>🏆 {t("Reyting")}</span><span>ELO</span></div>
          {data.top.map((r, i) => (
            <div key={r.id} className={"row" + (r.id === profile?.id ? " me" : "")}>
              <span className="n">{i + 1}</span><Avatar p={r} size={28} /><b>{r.name}</b><small>{r.league}</small><em>{r.elo}</em>
            </div>
          ))}
        </div>
      )}

      {tab === "fight" && <p className="tip">{t(EXERCISES[ex].tip)}</p>}
      {err && <div className="toast2">{err}</div>}
    </div><TabBar tab={tab} setTab={setTab} dot={fitTasks.some((k) => !k.claimed && k.n >= k.goal)} /></div>
  );
}

// Jang ekrani. mode "boss": raqib hisobi Boss jadvalidan; mode "duel": raqib hisobi serverdan (oppReps), boshlanish vaqti serverdan.
function Battle({ mode, ex, boss, duel, oppReps, oppName, duration, profile, onDone, onFail, onRep, onReady, onLeave }) {
  const skel = profile?.equip?.skel;
  const video = useRef(null), canvas = useRef(null);
  const [phase, setPhase] = useState("setup");      // setup | wait | count | go
  const [count, setCount] = useState(3);
  const [left, setLeft] = useState(duration);
  const [reps, setReps] = useState(0);
  const [bossReps, setBossReps] = useState(0);
  const [hint, setHint] = useState("");
  const [camOk, setCamOk] = useState(false);
  const st = useRef({ goAt: null, counter: makeCounter(ex), stream: null, raf: 0, done: false, seen: 0, pose: null });
  const cb = useRef({}); cb.current = { onDone, onRep };

  // server «run» holatini yuborganda (duel): boshlanish vaqtini mahalliy soatga o'giramiz
  useEffect(() => {
    if (mode === "duel" && duel?.state === "run" && st.current.goAt == null) st.current.goAt = duel._at + duel.go_in * 1000;
  }, [duel?.state]); // eslint-disable-line

  useEffect(() => {
    const s = st.current;
    let dead = false;
    (async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: 640, height: 480 }, audio: false });
        if (dead) return stream.getTracks().forEach((x) => x.stop());
        s.stream = stream;
        video.current.srcObject = stream;
        await video.current.play();
        s.pose = await loadPose();
        if (dead) return;
        setCamOk(true);
        if (mode === "boss") s.goAt = performance.now() + 3000; else setPhase("wait");
        let lastCount = 0;
        const loop = () => {
          if (dead) return;
          const now = performance.now();
          const v = video.current, c = canvas.current;
          if (s.goAt != null && now < s.goAt) {
            const n = Math.ceil((s.goAt - now) / 1000);
            setPhase("count"); setCount(n);
            if (n !== lastCount) { lastCount = n; sfx.play(); haptic("light"); }
          } else if (s.goAt != null) {
            setPhase("go");
            const el = (now - s.goAt) / 1000;
            if (v && c && v.readyState >= 2) {
              const res = s.pose.detectForVideo(v, now);
              const lm = res?.landmarks?.[0];
              if (c.width !== v.videoWidth) { c.width = v.videoWidth; c.height = v.videoHeight; }
              const g = c.getContext("2d"); g.clearRect(0, 0, c.width, c.height);
              if (lm) {
                s.seen = now;
                const col = skelColor(skel, now);
                const fl = Math.max(0, 1 - (now - (s.flashAt || 0)) / 380);        // takror sanalganda skelet "chaqnaydi"
                const W = c.width, H = c.height;
                g.lineCap = "round"; g.lineJoin = "round";
                g.shadowColor = col; g.shadowBlur = 14 + fl * 28; g.lineWidth = 5 + fl * 5; g.strokeStyle = fl > 0.45 ? "#fff" : col;
                for (const [a, b] of BONES) { if ((lm[a].visibility ?? 1) < 0.3 || (lm[b].visibility ?? 1) < 0.3) continue; g.beginPath(); g.moveTo(lm[a].x * W, lm[a].y * H); g.lineTo(lm[b].x * W, lm[b].y * H); g.stroke(); }
                // bosh (burun atrofida aylana)
                if ((lm[0].visibility ?? 1) > 0.3) { g.lineWidth = 4; g.beginPath(); g.arc(lm[0].x * W, lm[0].y * H, 20 + fl * 6, 0, 7); g.stroke(); }
                // qo'l izi (tez harakatda uzun, sekin harakatda qisqa)
                s.trail = (s.trail || []).filter((p) => now - p.t < 520);
                for (const i of [15, 16]) if ((lm[i].visibility ?? 1) > 0.3) s.trail.push({ x: lm[i].x * W, y: lm[i].y * H, t: now });
                g.shadowBlur = 0;
                for (const p of s.trail) { const k = 1 - (now - p.t) / 520; g.globalAlpha = k * 0.55; g.fillStyle = col; g.beginPath(); g.arc(p.x, p.y, 3 + k * 7, 0, 7); g.fill(); }
                g.globalAlpha = 1;
                // bo'g'imlar: pulsatsiya qiladigan nuqtalar
                const pulse = 1 + 0.18 * Math.sin(now / 170);
                for (const i of [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]) {
                  if ((lm[i].visibility ?? 1) < 0.3) continue;
                  const x = lm[i].x * W, y = lm[i].y * H;
                  g.fillStyle = "#fff"; g.beginPath(); g.arc(x, y, 7 * pulse + fl * 5, 0, 7); g.fill();
                  g.strokeStyle = col; g.lineWidth = 3; g.beginPath(); g.arc(x, y, 11 * pulse + fl * 8, 0, 7); g.stroke();
                }
                // burchak yozuvi (tirsak yoki tizza); kanvas ko'zguli, shuning uchun matnni teskari chizamiz
                const jt = ex === "squat" ? [23, 25, 27] : ex === "pushup" ? [11, 13, 15] : null;
                if (jt && jt.every((i) => (lm[i].visibility ?? 1) > 0.4)) {
                  const [A, B, C] = jt.map((i) => lm[i]);
                  let ang = Math.abs(Math.atan2(C.y - B.y, C.x - B.x) - Math.atan2(A.y - B.y, A.x - B.x)) * 180 / Math.PI; if (ang > 180) ang = 360 - ang;
                  g.save(); g.translate(B.x * W + 18, B.y * H - 14); g.scale(-1, 1);
                  g.font = "800 22px system-ui"; g.fillStyle = "#fff"; g.strokeStyle = "rgba(0,0,0,.6)"; g.lineWidth = 4; g.textAlign = "right";
                  g.strokeText(`${Math.round(ang)}°`, 0, 0); g.fillText(`${Math.round(ang)}°`, 0, 0); g.restore();
                }
                if (s.counter.update(lm, el)) { s.flashAt = now; setReps(s.counter.reps); cb.current.onRep?.(s.counter.reps); sfx.play(); haptic("light"); }
              }
              setHint(now - s.seen > 1500 ? t("Sizni ko'rmayapman: tana kadrda bo'lsin") : "");
            }
            setLeft(Math.max(0, Math.ceil(duration - el)));
            if (boss) setBossReps(boss.times.filter((x) => x <= el).length);
            if (el >= duration) { if (!s.done) { s.done = true; cb.current.onDone(s.counter.reps); } return; }
          }
          s.raf = requestAnimationFrame(loop);
        };
        s.raf = requestAnimationFrame(loop);
      } catch (e) {
        if (!dead) onFail(e?.name === "NotAllowedError" ? t("Kameraga ruxsat bering") : t("Kamera yoki model yuklanmadi. Internetni tekshiring"));
      }
    })();
    return () => { dead = true; cancelAnimationFrame(s.raf); s.stream?.getTracks().forEach((x) => x.stop()); };
  }, []); // eslint-disable-line

  const opp = mode === "duel" ? (oppReps || 0) : bossReps;
  const total = Math.max(1, reps + opp);
  const me2 = duel?.ready?.includes(profile?.id);
  const full = duel?.players?.length === 2;
  return (
    <div className="fit fit-battle">
      <video ref={video} playsInline muted />
      <canvas ref={canvas} />
      <div className="hud">
        <div className="top">
          <div className="who"><Hero id={profile?.equip?.hero} size={34} /><span>{t("Siz")}</span></div>
          <div className="time">{phase === "go" ? `${left}s` : `${duration}s`}</div>
          <div className="who r"><Avatar p={{ id: "opp", name: oppName }} size={34} /><span>{oppName}</span></div>
        </div>
        <div className="score">
          <b className="a" key={"a" + reps}>{reps}</b><div className="vs"><i style={{ width: `${(reps / total) * 100}%` }} /></div><b className="b" key={"b" + opp}>{opp}</b>
        </div>
        <div className="meta">{exName(ex)}{mode === "boss" && ` · ${boss.elo} elo`}{mode === "duel" && duel?.stake > 0 && ` · 🎯 ${duel.stake} 🪙`}</div>
      </div>
      {phase === "setup" && <div className="ov"><div className="spin" /><p>{t("Kamera va model tayyorlanmoqda…")}</p>{mode === "duel" && <button className="link" onClick={onLeave}>{t("Chiqish")}</button>}</div>}
      {phase === "wait" && (
        <div className="ov">
          <h3>{t("Xona kodi:")}</h3><div className="code">{duel?.code}</div>
          <p>{exName(ex)}{duel?.stake > 0 && ` · 🎯 ${duel.stake} 🪙`}</p>
          <p>{full ? t("Raqib: {n}", { n: oppName }) : t("Raqib kutilmoqda…")}</p>
          {!full && !duel?.quick && BOT && <button className="sec" style={{ padding: "10px 16px" }} onClick={() => shareLink(t("Push-up duelida bellashamiz! Xona: {c}", { c: duel.code }), duel.code)}>📨 {t("Do'stni taklif qilish")}</button>}
          <button className="cta" style={{ maxWidth: 280 }} disabled={!full || me2 || !camOk} onClick={onReady}>{me2 ? t("Raqib tayyorlanmoqda…") : `✅ ${t("Tayyorman")}`}</button>
          <button className="link" onClick={onLeave}>{t("Chiqish")}</button>
        </div>
      )}
      {phase === "count" && <div className="ov"><div className="count" key={count}>{count}</div><p>{t("Tayyorlaning!")}</p></div>}
      {phase === "go" && <div className={"tbar" + (left <= 5 ? " hot" : "")}><i style={{ width: `${(left / duration) * 100}%` }} /></div>}
      {phase === "go" && left <= 5 && left > 0 && <div className="tick" key={left}>{left}</div>}
      {phase === "go" && reps > 0 && <div className="pop" key={reps}>+1</div>}
      {phase === "go" && reps > 0 && <div className="edge" key={"e" + reps} />}
      {phase === "go" && reps > 0 && reps % 5 === 0 && <div className="mile" key={"m" + reps}>{reps >= 30 ? "🔥 LEGEND!" : reps >= 20 ? "⚡ ZO'R!" : reps >= 10 ? "💪 AJOYIB!" : "👏 BARAKALLA!"}</div>}
      {phase === "go" && left >= duration - 1 && <div className="gogo">GO!</div>}
      {hint && phase === "go" && <div className="warn">{hint}</div>}
    </div>
  );
}

function Confetti() {
  const bits = useMemo(() => Array.from({ length: 46 }, (_, i) => ({ l: Math.random() * 100, d: Math.random() * 0.9, s: 6 + Math.random() * 8, c: ["#f7c600", "#ff4d5e", "#3ddc97", "#4aa3ff", "#b36bff"][i % 5], r: Math.random() * 360, t: 1.8 + Math.random() * 1.6 })), []);
  return <div className="confetti" aria-hidden="true">{bits.map((b, i) => <i key={i} style={{ left: `${b.l}%`, width: b.s, height: b.s * 1.5, background: b.c, animationDelay: `${b.d}s`, animationDuration: `${b.t}s`, transform: `rotate(${b.r}deg)` }} />)}</div>;
}
function useCountUp(n, ms = 900) {
  const [v, setV] = useState(0);
  useEffect(() => { let raf, t0 = performance.now(); const f = (x) => { const k = Math.min(1, (x - t0) / ms); setV(Math.round(n * (1 - (1 - k) ** 3))); if (k < 1) raf = requestAnimationFrame(f); }; raf = requestAnimationFrame(f); return () => cancelAnimationFrame(raf); }, [n, ms]);
  return v;
}

function Result({ r, profile, opp, ex, again, go }) {
  const lg = r.league, up = lg.idx > r.old_league.idx, down = lg.idx < r.old_league.idx;
  const title = r.result === "win" ? "VICTORY" : r.result === "draw" ? "DRAW" : "DEFEAT";
  const oppReps = r.boss_reps ?? r.opp_reps;
  const net = r.stake ? (r.result === "win" ? r.stake : r.result === "draw" ? 0 : -r.stake) : null;
  const myN = useCountUp(r.reps), opN = useCountUp(oppReps ?? 0);
  return (
    <div className="fit" style={{ "--arena": arenaBg(profile?.equip?.arena) }}>{r.result === "win" && <Confetti />}<div className="fit-in res">
      <div className="brand">FIT DUEL · {exName(ex).toUpperCase()}</div>
      <h1 className={r.result}>{title}</h1>
      <Badge idx={lg.idx} cls="lgbadge big" skin={profile?.equip?.lgskin} />
      <div><b style={{ fontSize: 18, letterSpacing: ".06em" }}>{lg.name.toUpperCase()}</b> <span style={{ color: "#ffb53d", fontWeight: 800 }}>{lg.lp} LP</span>
        <span className={"delta " + (r.delta >= 0 ? "up" : "dn")}>{r.delta >= 0 ? "+" : ""}{r.delta} ELO</span></div>
      <div className="bar" style={{ width: "70%" }}><i style={{ width: `${lg.lp}%` }} /></div>
      {(up || down) && <div style={{ fontWeight: 900, color: "#ffb53d" }}>{up ? "⬆" : "⬇"} {t("Daraja:")} {lg.name}</div>}
      {(net !== null || r.rewarded !== undefined) && <div className="reward">
        {net !== null ? <>🎯 {net > 0 ? "+" : ""}{net} 🪙{r.result === "draw" && <small>{t("(tikish qaytarildi)")}</small>}</>
          : r.rewarded ? <>🪙 +{r.coins} · ✨ +{r.xp} XP</> : <small>{t("Bugungi mukofotli duellar tugadi (faqat reyting)")}</small>}
      </div>}
      <div className="vsrow">
        <div><div className={r.result === "win" ? "bounce" : ""}><Hero id={profile?.equip?.hero} size={64} /></div><small>{t("Siz")}</small><b className="a">{myN}</b></div>
        <span>VS</span>
        <div><Avatar p={opp} size={60} /><small>{opp?.name}</small><b className="b">{opN}</b></div>
      </div>
      <button className="cta" onClick={again}>↻ {t("Yana bir duel")}</button>
      <button className="link" onClick={() => go("home")}>{t("Bosh sahifa")}</button>
    </div></div>
  );
}

export default function Pushup({ pu, du, tasks, shop, send, go, profile }) {
  const [stage, setStage] = useState("lobby");   // lobby | wait | battle | submit | result | duel
  const [tab, setTab] = useState("fight");     // fight | tasks | tour | hero | shop
  const [err, setErr] = useState("");
  const [boss, setBoss] = useState(null);
  const [res, setRes] = useState(null);          // {r, opp, ex}
  const [mode, setMode] = useState("boss");
  const [oppReps, setOppReps] = useState(0);
  const [ex, setExState] = useState(() => { try { const e = localStorage.getItem("kj-ex"); return EXERCISES[e] ? e : "pushup"; } catch { return "pushup"; } });
  const setEx = (e) => { setExState(e); try { localStorage.setItem("kj-ex", e); } catch { /* xotira yopiq */ } };
  const duel = du?.state?.duel;
  const curEx = mode === "duel" ? (duel?.ex || ex) : ex;
  useEffect(() => { send({ type: "pushup_info" }); send({ type: "duel_state" }); }, []); // eslint-disable-line
  useEffect(() => {      // Boss duel
    if (pu?.start && stage === "wait") { setBoss(pu.start.boss); setMode("boss"); setStage("battle"); }
  }, [pu?.start]); // eslint-disable-line
  useEffect(() => {
    if (pu?.result && stage === "submit" && mode === "boss") {
      setRes({ r: pu.result.res, opp: { id: "boss", name: boss?.name || "Boss" }, ex }); setStage("result");
      (pu.result.res.result === "win" ? sfx.win : sfx.lose)();
      haptic(pu.result.res.result === "win" ? "success" : "error");
    }
  }, [pu?.result]); // eslint-disable-line
  useEffect(() => {      // 1vs1: server holati
    const d = du?.state?.duel;
    if (!d) return;
    if (d.state === "wait" && stage !== "battle" && stage !== "duel") { setMode("duel"); setOppReps(0); setStage("duel"); }
    else if (stage === "lobby" || stage === "wait") { setMode("duel"); setStage("duel"); }
  }, [du?.state]); // eslint-disable-line
  useEffect(() => { if (du?.rep) setOppReps(du.rep.n); }, [du?.rep]);
  useEffect(() => {
    if (du?.left && ["duel", "wait"].includes(stage)) { setStage("lobby"); send({ type: "pushup_info" }); }
  }, [du?.left]); // eslint-disable-line
  useEffect(() => {
    const m = du?.result;
    if (m && mode === "duel" && ["duel", "submit"].includes(stage)) {
      setRes({ r: m.res, opp: m.res.opp, ex: curEx }); setStage("result");
      (m.res.result === "win" ? sfx.win : sfx.lose)();
      haptic(m.res.result === "win" ? "success" : "error");
    }
  }, [du?.result]); // eslint-disable-line

  const lobby = () => { setStage("lobby"); setTab("fight"); setMode("boss"); send({ type: "pushup_info" }); send({ type: "tasks" }); };
  const fail = (m) => { setErr(m); setTimeout(() => setErr(""), 3500); if (mode === "duel") send({ type: "duel_leave" }); lobby(); };
  const startBoss = () => { setErr(""); setMode("boss"); if (send({ type: "pushup_start", ex })) setStage("wait"); };
  const oppName = mode === "duel" ? (duel?.players?.find((p) => p.id !== profile?.id)?.name || "?") : boss?.name;

  if (stage === "lobby" && (tab === "hero" || tab === "shop")) return <FitShop shop={shop} profile={profile} send={send} go={go} tab={tab} setTab={setTab} heroes={tab === "hero"} />;
  if (stage === "result" && res) return <Result r={res.r} profile={profile} opp={res.opp} ex={res.ex} go={go} again={() => { if (mode === "duel") send({ type: "duel_state" }); lobby(); }} />;
  if (stage === "submit") return <div className="fit"><div className="fit-in" style={{ minHeight: "80vh", justifyContent: "center", alignItems: "center" }}><div className="spin" /><p className="tip">{t("Natija hisoblanmoqda…")}</p></div></div>;
  if ((stage === "battle" && boss) || (stage === "duel" && duel)) {
    return <Battle key={mode + (duel?.code || "")} mode={mode} ex={curEx} boss={boss} duel={duel} oppReps={oppReps} oppName={oppName} duration={mode === "duel" ? duel.duration : pu.start.duration}
                   profile={profile} onFail={fail}
                   onRep={(n) => mode === "duel" && send({ type: "duel_rep", n })}
                   onReady={() => send({ type: "duel_ready" })}
                   onLeave={() => { send({ type: "duel_leave" }); lobby(); }}
                   onDone={(reps) => { setStage("submit"); send({ type: mode === "duel" ? "duel_done" : "pushup_done", reps, n: reps }); }} />;
  }
  return <Lobby data={pu?.info} du={du} tasks={tasks} go={go} profile={profile} ex={ex} setEx={setEx} onBoss={startBoss} busy={stage === "wait"} send={send} err={err} tab={tab} setTab={setTab} />;
}
