import { t } from "./i18n.js";
import { useEffect, useRef, useState } from "react";
import { Avatar, TopBar } from "./ui.jsx";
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

function Lobby({ data, go, profile, onStart, busy, solo }) {
  const me = data?.me;
  return (
    <div className="screen">
      <TopBar title={`💪 ${t("Surilish dueli")}`} onBack={solo ? null : () => go("home")} />
      <LeagueCard me={me} />
      <ul className="botnotes">
        <li>{t("Telefonni yerga qo'ying: yelka, tirsak va qo'llaringiz kadrda ko'rinsin.")}</li>
        <li>{t("{n} soniyada «Boss»dan ko'proq surilish qiling. Kamera surilishlarni o'zi sanaydi.", { n: data?.duration ?? 30 })}</li>
        <li>{t("G'alaba: 🪙 +40 va ✨ +60 XP, yutqazish: +10 / +20. Kuniga {n} ta duel mukofot beradi.", { n: data?.daily ?? 10 })}</li>
      </ul>
      <button className="btn y wide" disabled={busy} onClick={onStart}>▶ {busy ? t("Yuklanmoqda…") : t("Duelni boshlash")}</button>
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
    </div>
  );
}

function Battle({ boss, duration, profile, onDone, onFail }) {
  const video = useRef(null), canvas = useRef(null);
  const [phase, setPhase] = useState("setup");      // setup | count | go
  const [count, setCount] = useState(3);
  const [left, setLeft] = useState(duration);
  const [reps, setReps] = useState(0);
  const [bossReps, setBossReps] = useState(0);
  const [hint, setHint] = useState("");
  const st = useRef({ phase: "setup", t0: 0, counter: new RepCounter(), stream: null, raf: 0, done: false, seen: 0 });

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
        const pose = await loadPose();
        if (dead) return;
        // 3-2-1
        s.phase = "count"; setPhase("count");
        for (let n = 3; n >= 1; n--) { setCount(n); sfx.play(); haptic("light"); await new Promise((r) => setTimeout(r, 1000)); if (dead) return; }
        s.phase = "go"; setPhase("go"); s.t0 = performance.now(); haptic("medium");
        let lastTs = -1;
        const loop = () => {
          if (dead) return;
          const now = performance.now(), el = (now - s.t0) / 1000;
          const v = video.current, c = canvas.current;
          if (v && c && v.readyState >= 2 && now !== lastTs) {
            lastTs = now;
            const res = pose.detectForVideo(v, now);
            const lm = res?.landmarks?.[0];
            if (c.width !== v.videoWidth) { c.width = v.videoWidth; c.height = v.videoHeight; }
            const g = c.getContext("2d"); g.clearRect(0, 0, c.width, c.height);
            if (lm) {
              s.seen = now;
              g.lineWidth = 6; g.strokeStyle = "#5eead4"; g.fillStyle = "#5eead4";
              for (const [a, b] of BONES) { g.beginPath(); g.moveTo(lm[a].x * c.width, lm[a].y * c.height); g.lineTo(lm[b].x * c.width, lm[b].y * c.height); g.stroke(); }
              for (const i of [11, 12, 13, 14, 15, 16]) { g.beginPath(); g.arc(lm[i].x * c.width, lm[i].y * c.height, 8, 0, 7); g.fill(); }
              if (s.counter.update(lm, el)) { setReps(s.counter.reps); sfx.play(); haptic("light"); }
            }
            setHint(now - s.seen > 1500 ? t("Sizni ko'rmayapman: yelka va qo'llar kadrda bo'lsin") : "");
          }
          setLeft(Math.max(0, Math.ceil(duration - el)));
          setBossReps(boss.times.filter((x) => x <= el).length);
          if (el >= duration) { if (!s.done) { s.done = true; onDone(s.counter.reps); } return; }
          s.raf = requestAnimationFrame(loop);
        };
        s.raf = requestAnimationFrame(loop);
      } catch (e) {
        if (!dead) onFail(e?.name === "NotAllowedError" ? t("Kameraga ruxsat bering") : t("Kamera yoki model yuklanmadi. Internetni tekshiring"));
      }
    })();
    return () => { dead = true; cancelAnimationFrame(s.raf); s.stream?.getTracks().forEach((x) => x.stop()); };
  }, []); // eslint-disable-line

  const total = Math.max(1, reps + bossReps);
  return (
    <div className="pu-battle">
      <video ref={video} playsInline muted className="pu-video" />
      <canvas ref={canvas} className="pu-canvas" />
      <div className="pu-hud">
        <div className="pu-hudtop">
          <div className="pu-who"><Avatar p={profile} size={34} /><small>{t("Siz")}</small></div>
          <div className="pu-time"><b>{phase === "go" ? `${left}s` : `${duration}s`}</b></div>
          <div className="pu-who"><Avatar p={{ id: "boss", name: boss.name }} size={34} /><small>{boss.name}</small></div>
        </div>
        <div className="pu-scorebar">
          <span className="a">{reps}</span>
          <div><i style={{ width: `${(reps / total) * 100}%` }} /></div>
          <span className="b">{bossReps}</span>
        </div>
        <div className="pu-elo"><small>{boss.elo} elo</small></div>
      </div>
      {phase === "setup" && <div className="pu-center"><div className="pu-spin" /><p>{t("Kamera va model tayyorlanmoqda…")}</p></div>}
      {phase === "count" && <div className="pu-center"><div className="pu-count" key={count}>{count}</div><p>{t("Surilishga tayyorlaning!")}</p></div>}
      {hint && phase === "go" && <div className="pu-warn">{hint}</div>}
    </div>
  );
}

function Result({ r, profile, boss, go, again, solo }) {
  const lg = r.league, up = lg.idx > r.old_league.idx, down = lg.idx < r.old_league.idx;
  const title = r.result === "win" ? "VICTORY" : r.result === "draw" ? "DRAW" : "DEFEAT";
  return (
    <div className="screen pu-result">
      <div className="pu-brand">{t("Surilish dueli")}</div>
      <h1 className={"pu-title " + r.result}>{title}</h1>
      <div className="pu-emblem big">{LEAGUE_ICON[lg.idx]}</div>
      <div className="pu-lgname">{lg.name.toUpperCase()} <span>{lg.lp} LP</span> <em className={r.delta >= 0 ? "up" : "dn"}>{r.delta >= 0 ? "+" : ""}{r.delta} elo</em></div>
      <div className="pu-lp wide"><i style={{ width: `${lg.lp}%` }} /></div>
      {(up || down) && <div className="pu-promo">{up ? "⬆" : "⬇"} {t("Daraja:")} {lg.name}</div>}
      <div className="pu-reward">{r.rewarded ? <>🪙 +{r.coins} · ✨ +{r.xp} XP</> : <small>{t("Bugungi mukofotli duellar tugadi (faqat reyting)")}</small>}</div>
      <div className="pu-vs">
        <div><Avatar p={profile} size={64} /><small>{t("Siz")}</small><b className="a">{r.reps}</b></div>
        <span>VS</span>
        <div><Avatar p={{ id: "boss", name: boss.name }} size={64} /><small>{boss.name}</small><b className="b">{r.boss_reps}</b></div>
      </div>
      <button className="btn y wide" onClick={again}>↻ {t("Yana bir duel")}</button>
      {!solo && <button className="btn b wide" onClick={() => go("home")}>{t("Bosh sahifa")}</button>}
    </div>
  );
}

export default function Pushup({ pu, send, go, profile, solo }) {
  const [stage, setStage] = useState("lobby");   // lobby | wait | battle | submit | result
  const [err, setErr] = useState("");
  const [boss, setBoss] = useState(null);
  const [res, setRes] = useState(null);
  useEffect(() => { send({ type: "pushup_info" }); }, []); // eslint-disable-line
  useEffect(() => {
    if (pu?.start && stage === "wait") { setBoss(pu.start.boss); setStage("battle"); }
  }, [pu?.start]); // eslint-disable-line
  useEffect(() => {
    if (pu?.result && stage === "submit") {
      setRes(pu.result.res); setStage("result");
      (pu.result.res.result === "win" ? sfx.win : sfx.lose)();
      haptic(pu.result.res.result === "win" ? "success" : "error");
    }
  }, [pu?.result]); // eslint-disable-line

  const start = () => { setErr(""); if (send({ type: "pushup_start" })) setStage("wait"); };
  const lobby = () => { setStage("lobby"); send({ type: "pushup_info" }); };
  const fail = (m) => { setErr(m); lobby(); };

  if (stage === "battle" && boss) {
    return <Battle boss={boss} duration={pu.start.duration} profile={profile} onFail={fail}
                   onDone={(reps) => { setStage("submit"); send({ type: "pushup_done", reps }); }} />;
  }
  if (stage === "result" && res) return <Result r={res} profile={profile} boss={boss} go={go} again={lobby} solo={solo} />;
  if (stage === "submit") return <div className="screen centered"><div className="pu-spin" /><p className="hint">{t("Natija hisoblanmoqda…")}</p></div>;
  return (
    <>
      <Lobby data={pu?.info} go={go} profile={profile} onStart={start} busy={stage === "wait"} solo={solo} />
      {err && <div className="toast">{err}</div>}
    </>
  );
}
