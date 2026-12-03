import { t } from "./i18n.js";
import { useEffect, useRef, useState } from "react";
import { Avatar, BOT, StakePicker, TopBar, shareLink } from "./ui.jsx";
import { RepCounter } from "./repCounter.js";
import { haptic, sfx } from "./sfx.js";

const MODEL = "/models/pose_landmarker_lite.task";
const BONES = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24], [23, 25], [24, 26]];
const LEAGUE_ICON = ["🥉", "🛡", "⚔️", "👑", "🔥"];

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

function LeagueCard({ me }) {
  const lg = me?.league || { name: "Rookie", idx: 0, lp: 0 };
  return (
    <div className="pu-league panel">
      <div className="pu-emblem">{LEAGUE_ICON[lg.idx] || "🥉"}</div>
      <div className="pu-lginfo">
        <b>{lg.name.toUpperCase()} <span>{lg.lp} LP</span></b>
        <div className="pu-lp"><i style={{ width: `${lg.lp}%` }} /></div>
        <small>{me?.elo ?? 1300} elo · {t("{n} g'alaba", { n: me?.wins ?? 0 })} / {t("{n} o'yin", { n: me?.games ?? 0 })} · {t("rekord")} {me?.best ?? 0}</small>
      </div>
    </div>
  );
}

function Lobby({ data, go, profile, onBoss, busy, solo, send, err }) {
  const me = data?.me;
  const [stake, setStake] = useState(0);
  const [code, setCode] = useState("");
  return (
    <div className="screen">
      <TopBar title={`💪 ${t("Surilish dueli")}`} onBack={solo ? null : () => go("home")} />
      <LeagueCard me={me} />
      <button className="btn y wide" disabled={busy} onClick={onBoss}>🤖 {busy ? t("Yuklanmoqda…") : t("«Boss»ga qarshi")}<small>{t("Bepul mashq, tanga va XP olasiz")}</small></button>

      <div className="lbl">⚔️ {t("1vs1: haqiqiy raqib bilan")}</div>
      <div className="panel pu-pvp">
        <StakePicker value={stake} onChange={setStake} coins={profile?.coins ?? 0} />
        <button className="btn p wide" onClick={() => send({ type: "duel_quick", stake })}>⚡ {t("Raqib qidirish")}</button>
        <button className="btn b wide" onClick={() => send({ type: "duel_create", stake })}>🏠 {t("Xona yaratish")}</button>
        <div className="pu-join">
          <input value={code} maxLength={5} placeholder={t("Xona kodi")} onChange={(e) => setCode(e.target.value.replace(/[^A-Za-z]/g, "").toUpperCase())} />
          <button className="btn b small" disabled={code.length !== 5} onClick={() => send({ type: "duel_join", code })}>{t("Kirish")}</button>
        </div>
      </div>

      <ul className="botnotes">
        <li>{t("Telefonni yerga qo'ying: yelka, tirsak va qo'llaringiz kadrda ko'rinsin.")}</li>
        <li>{t("{n} soniyada raqibdan ko'proq surilish qiling. Kamera surilishlarni o'zi sanaydi.", { n: data?.duration ?? 30 })}</li>
        <li>{t("«Boss»ga qarshi: 🪙 +40 va ✨ +60 XP (yutqazsangiz +10 / +20), kuniga {n} ta duel.", { n: data?.daily ?? 10 })}</li>
        <li>{t("1vs1 tikish: ikkalangiz tikasiz, g'olib hammasini oladi, durang bo'lsa qaytariladi.")}</li>
      </ul>
      {!!data?.top?.length && (
        <>
          <div className="lbl">{t("Eng kuchlilar")}</div>
          <div className="panel pu-top">
            {data.top.map((r, i) => (
              <div key={r.id} className={"pu-row" + (r.id === profile?.id ? " me" : "")}>
                <span>{i + 1}</span><Avatar p={r} size={30} /><b>{r.name}</b><small>{r.league}</small><em>{r.elo}</em>
              </div>
            ))}
          </div>
        </>
      )}
      {err && <div className="toast">{err}</div>}
    </div>
  );
}

// Jang ekrani. mode "boss": raqib hisobi Boss jadvalidan; mode "duel": raqib hisobi serverdan (oppReps), boshlanish vaqti serverdan.
function Battle({ mode, boss, duel, oppReps, oppName, duration, profile, onDone, onFail, onRep, onReady, onLeave }) {
  const video = useRef(null), canvas = useRef(null);
  const [phase, setPhase] = useState("setup");      // setup | wait | count | go
  const [count, setCount] = useState(3);
  const [left, setLeft] = useState(duration);
  const [reps, setReps] = useState(0);
  const [bossReps, setBossReps] = useState(0);
  const [hint, setHint] = useState("");
  const [camOk, setCamOk] = useState(false);
  const st = useRef({ goAt: null, counter: new RepCounter(), stream: null, raf: 0, done: false, seen: 0, pose: null });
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
                g.lineWidth = 6; g.strokeStyle = "#5eead4"; g.fillStyle = "#5eead4";
                for (const [a, b] of BONES) { g.beginPath(); g.moveTo(lm[a].x * c.width, lm[a].y * c.height); g.lineTo(lm[b].x * c.width, lm[b].y * c.height); g.stroke(); }
                for (const i of [11, 12, 13, 14, 15, 16]) { g.beginPath(); g.arc(lm[i].x * c.width, lm[i].y * c.height, 8, 0, 7); g.fill(); }
                if (s.counter.update(lm, el)) { setReps(s.counter.reps); cb.current.onRep?.(s.counter.reps); sfx.play(); haptic("light"); }
              }
              setHint(now - s.seen > 1500 ? t("Sizni ko'rmayapman: yelka va qo'llar kadrda bo'lsin") : "");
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
    <div className="pu-battle">
      <video ref={video} playsInline muted className="pu-video" />
      <canvas ref={canvas} className="pu-canvas" />
      <div className="pu-hud">
        <div className="pu-hudtop">
          <div className="pu-who"><Avatar p={profile} size={34} /><small>{t("Siz")}</small></div>
          <div className="pu-time"><b>{phase === "go" ? `${left}s` : `${duration}s`}</b></div>
          <div className="pu-who"><Avatar p={{ id: "opp", name: oppName }} size={34} /><small>{oppName}</small></div>
        </div>
        <div className="pu-scorebar">
          <span className="a">{reps}</span>
          <div><i style={{ width: `${(reps / total) * 100}%` }} /></div>
          <span className="b">{opp}</span>
        </div>
        {mode === "boss" && <div className="pu-elo"><small>{boss.elo} elo</small></div>}
        {mode === "duel" && duel?.stake > 0 && <div className="pu-elo"><small>🎯 {duel.stake} 🪙</small></div>}
      </div>
      {phase === "setup" && <div className="pu-center"><div className="pu-spin" /><p>{t("Kamera va model tayyorlanmoqda…")}</p>{mode === "duel" && <button className="link" onClick={onLeave}>{t("Chiqish")}</button>}</div>}
      {phase === "wait" && (
        <div className="pu-center">
          <h3>{t("Xona kodi:")} <b className="code">{duel?.code}</b></h3>
          {duel?.stake > 0 && <div className="stakebadge big">🎯 {t("Tikish")}: {duel.stake} 🪙</div>}
          <p>{full ? t("Raqib: {n}", { n: oppName }) : t("Raqib kutilmoqda…")}</p>
          {!full && !duel?.quick && BOT && <button className="btn b small" onClick={() => shareLink(t("Surilish duelida bellashamiz! Xona: {c}", { c: duel.code }), duel.code)}>📨 {t("Do'stni taklif qilish")}</button>}
          <button className="btn y" disabled={!full || me2 || !camOk} onClick={onReady}>{me2 ? t("Raqib tayyorlanmoqda…") : `✅ ${t("Tayyorman")}`}</button>
          <button className="link" onClick={onLeave}>{t("Chiqish")}</button>
        </div>
      )}
      {phase === "count" && <div className="pu-center"><div className="pu-count" key={count}>{count}</div><p>{t("Surilishga tayyorlaning!")}</p></div>}
      {hint && phase === "go" && <div className="pu-warn">{hint}</div>}
    </div>
  );
}

function Result({ r, profile, opp, go, again, solo }) {
  const lg = r.league, up = lg.idx > r.old_league.idx, down = lg.idx < r.old_league.idx;
  const title = r.result === "win" ? "VICTORY" : r.result === "draw" ? "DRAW" : "DEFEAT";
  const oppReps = r.boss_reps ?? r.opp_reps;
  const net = r.stake ? (r.result === "win" ? r.stake : r.result === "draw" ? 0 : -r.stake) : null;
  return (
    <div className="screen pu-result">
      <div className="pu-brand">{t("Surilish dueli")}</div>
      <h1 className={"pu-title " + r.result}>{title}</h1>
      <div className="pu-emblem big">{LEAGUE_ICON[lg.idx]}</div>
      <div className="pu-lgname">{lg.name.toUpperCase()} <span>{lg.lp} LP</span> <em className={r.delta >= 0 ? "up" : "dn"}>{r.delta >= 0 ? "+" : ""}{r.delta} elo</em></div>
      <div className="pu-lp wide"><i style={{ width: `${lg.lp}%` }} /></div>
      {(up || down) && <div className="pu-promo">{up ? "⬆" : "⬇"} {t("Daraja:")} {lg.name}</div>}
      {(net !== null || r.rewarded !== undefined) && <div className="pu-reward">
        {net !== null ? <>🎯 {net > 0 ? "+" : ""}{net} 🪙{r.result === "draw" && <small> {t("(tikish qaytarildi)")}</small>}</>
          : r.rewarded ? <>🪙 +{r.coins} · ✨ +{r.xp} XP</> : <small>{t("Bugungi mukofotli duellar tugadi (faqat reyting)")}</small>}
      </div>}
      <div className="pu-vs">
        <div><Avatar p={profile} size={64} /><small>{t("Siz")}</small><b className="a">{r.reps}</b></div>
        <span>VS</span>
        <div><Avatar p={opp} size={64} /><small>{opp?.name}</small><b className="b">{oppReps}</b></div>
      </div>
      <button className="btn y wide" onClick={again}>↻ {t("Yana bir duel")}</button>
      {!solo && <button className="btn b wide" onClick={() => go("home")}>{t("Bosh sahifa")}</button>}
    </div>
  );
}

export default function Pushup({ pu, du, send, go, profile, solo }) {
  const [stage, setStage] = useState("lobby");   // lobby | wait | battle | submit | result | duel
  const [err, setErr] = useState("");
  const [boss, setBoss] = useState(null);
  const [res, setRes] = useState(null);          // {r, opp}
  const [mode, setMode] = useState("boss");
  const [oppReps, setOppReps] = useState(0);
  const duel = du?.state?.duel;
  const inDuel = stage === "duel" || (mode === "duel" && ["submit", "result"].includes(stage));
  useEffect(() => { send({ type: "pushup_info" }); send({ type: "duel_state" }); }, []); // eslint-disable-line
  useEffect(() => {      // Boss duel
    if (pu?.start && stage === "wait") { setBoss(pu.start.boss); setMode("boss"); setStage("battle"); }
  }, [pu?.start]); // eslint-disable-line
  useEffect(() => {
    if (pu?.result && stage === "submit" && mode === "boss") {
      setRes({ r: pu.result.res, opp: { id: "boss", name: boss?.name || "Boss" } }); setStage("result");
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
      setRes({ r: m.res, opp: m.res.opp }); setStage("result");
      (m.res.result === "win" ? sfx.win : sfx.lose)();
      haptic(m.res.result === "win" ? "success" : "error");
    }
  }, [du?.result]); // eslint-disable-line

  const lobby = () => { setStage("lobby"); setMode("boss"); send({ type: "pushup_info" }); };
  const fail = (m) => { setErr(m); if (mode === "duel") send({ type: "duel_leave" }); lobby(); };
  const startBoss = () => { setErr(""); setMode("boss"); if (send({ type: "pushup_start" })) setStage("wait"); };
  const oppName = mode === "duel" ? (duel?.players?.find((p) => p.id !== profile?.id)?.name || "?") : boss?.name;

  if (stage === "result" && res) return <Result r={res.r} profile={profile} opp={res.opp} go={go} again={() => { if (mode === "duel") send({ type: "duel_state" }); lobby(); }} solo={solo} />;
  if (stage === "submit") return <div className="screen centered"><div className="pu-spin" /><p className="hint">{t("Natija hisoblanmoqda…")}</p></div>;
  if ((stage === "battle" && boss) || (stage === "duel" && duel)) {
    return <Battle key={mode + (duel?.code || "")} mode={mode} boss={boss} duel={duel} oppReps={oppReps} oppName={oppName} duration={mode === "duel" ? duel.duration : pu.start.duration}
                   profile={profile} onFail={fail}
                   onRep={(n) => mode === "duel" && send({ type: "duel_rep", n })}
                   onReady={() => send({ type: "duel_ready" })}
                   onLeave={() => { send({ type: "duel_leave" }); lobby(); }}
                   onDone={(reps) => { setStage("submit"); send({ type: mode === "duel" ? "duel_done" : "pushup_done", reps, n: reps }); }} />;
  }
  return <Lobby data={pu?.info} go={go} profile={profile} onBoss={startBoss} busy={stage === "wait"} solo={solo} send={send} err={err} />;
}
