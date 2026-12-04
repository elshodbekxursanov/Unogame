import { useEffect, useRef, useState } from "react";
import Gallery from "./Gallery.jsx";
import { DemoSocket } from "./demo.js";
import Splash from "./Splash.jsx";
import Home from "./Home.jsx";
import Rooms from "./Rooms.jsx";
import Bots from "./Bots.jsx";
import CreateRoom from "./CreateRoom.jsx";
import Waiting from "./Waiting.jsx";
import Game from "./Game.jsx";
import Profile from "./Profile.jsx";
import Admin from "./Admin.jsx";
import Rank from "./Rank.jsx";
import Shop from "./Shop.jsx";
import Withdraw from "./Withdraw.jsx";
import Quick from "./Quick.jsx";
import Rewards from "./Rewards.jsx";
import Pushup from "./Pushup.jsx";
import { applyTheme } from "./cosmetics.js";
import { getLang, setLang, t, tmsg } from "./i18n.js";
import Settings from "./Settings.jsx";
import Subscribe from "./Subscribe.jsx";
import { haptic, sfx } from "./sfx.js";

const tg = window.Telegram?.WebApp;
const params = new URLSearchParams(location.search);
// Telegramsiz sinash: ?dev=1&name=Ali&id=5
const devUser = params.get("dev")
  ? { id: params.get("id") || String(Math.floor(Math.random() * 1e6)), name: params.get("name") || "Dev" }
  : null;
const MAX_TRIES = 12;

export default function App() {
  if (params.get("gallery")) return <Gallery />;

  const ws = useRef(null);
  const alive = useRef(true);        // sahifa ochiq: qayta ulanish mumkin
  const fatal = useRef(false);       // sessiya eskirgan: qayta ulanish befoyda
  const tries = useRef(0);
  const first = useRef(true);
  const [state, setState] = useState(null);       // xona holati (xonada bo'lsa)
  const pendingGo = useRef(null);                 // o'yindan chiqqach qaysi ekranga o'tish ("coins": tanga olish)
  const entry = useRef(null);                     // obuna to'sib qo'ygan amal: obuna bo'lgach o'zi bajariladi
  const inRoom = useRef(false);                   // qayta ulanishda: xona yo'qolganini bilish uchun
  const [screen, setScreen] = useState(() => { try { return localStorage.getItem("kj-game") === "pushup" && !__OFFLINE__ ? "pushup" : "home"; } catch { return "home"; } });
  const [profile, setProfile] = useState(null);
  const [rooms, setRooms] = useState(null);
  const [rank, setRank] = useState(null);
  const [adminStats, setAdminStats] = useState(null);
  const [shop, setShop] = useState(null);
  const [wd, setWd] = useState(null);
  const [tp, setTp] = useState(null);
  const [tasks, setTasks] = useState(null);
  const [spin, setSpin] = useState(null);
  const [weekly, setWeekly] = useState(null);
  const [season, setSeason] = useState(null);
  const [du, setDu] = useState({});               // 1vs1 duel: {state, rep, result, left}
  const [pu, setPu] = useState({});               // surilish dueli: {info, start, result}
  const [lang, setLangState] = useState(getLang());
  const onLang = (l) => { setLang(l); setLangState(l); ws.current?.send?.(JSON.stringify({ type: "lang", lang: l })); };
  const [stats, setStats] = useState(null);       // onlayn ko'rsatkichlar
  const [needSub, setNeedSub] = useState([]);      // majburiy obuna: hali obuna bo'linmagan kanallar
  const [error, setError] = useState("");
  useEffect(() => { applyTheme(profile?.equip); }, [profile?.equip]);   // do'kondan tanlangan karta orqasi, stol, fon
  const [status, setStatus] = useState("connecting"); // connecting | open | reconnecting | closed | fatal
  const [minSplash, setMinSplash] = useState(false);

  inRoom.current = !!state;

  const send = (m) => {
    if (ws.current?.readyState === 1) {
      if (["create", "join", "quick", "solo"].includes(m.type)) entry.current = m;
      ws.current.send(JSON.stringify(m));
      return true;
    }
    setError(t("Aloqa tiklanmoqda, biroz kuting…"));
    return false;
  };
  const go = (s) => {
    setScreen(s);
    if (s === "profile" || s === "home") send({ type: "profile" });
  };

  useEffect(() => {
    tg?.ready();
    tg?.expand();
    tg?.setHeaderColor?.("#1a0836");
    tg?.setBackgroundColor?.("#0d0420");
    const splash = setTimeout(() => setMinSplash(true), 1100);
    let retry = null;

    const connect = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const sock = __OFFLINE__ ? new DemoSocket() : new WebSocket(`${proto}://${location.host}/ws`);
      ws.current = sock;
      sock.onopen = () => {
        tries.current = 0;
        sock.send(JSON.stringify(devUser ? { dev: devUser } : { initData: tg?.initData || "" }));
        setStatus("open");
        if (first.current) {  // havola yoki tugma bilan kelgan bo'lsa, shu amalni bajaramiz
          first.current = false;
          const code = params.get("room") || tg?.initDataUnsafe?.start_param;
          if (code) { entry.current = { type: "join", code: code.toUpperCase() }; sock.send(JSON.stringify(entry.current)); }
          else if (params.get("solo")) setScreen("bots");
          else if (params.get("pushup")) setScreen("pushup");
          else if (params.get("quick")) { entry.current = { type: "quick" }; sock.send(JSON.stringify(entry.current)); }
        }
      };
      sock.onmessage = (e) => {
        const m = JSON.parse(e.data);
        if (m.type === "hello") {
          setProfile(m.profile);
          sock.send(JSON.stringify({ type: "lang", lang: getLang() }));   // bot xabarlari ham shu tilda
          if (m.stats) setStats(m.stats);
          setNeedSub(m.need_sub || []);
          if (m.in_room === false && inRoom.current) { setState(null); setScreen("home"); }  // xona yo'qolgan (masalan server qayta ishga tushgan)
        } else if (m.type === "profile") { setProfile(m.profile); if (m.daily) window.dispatchEvent(new CustomEvent("kj-daily", { detail: m.daily })); }
        else if (m.type === "state") { setState(m); setError(""); entry.current = null; }
        else if (m.type === "sub") {
          setNeedSub(m.need_sub || []);
          if (m.need_sub?.length) setError(t("Hali obuna bo'lmagansiz"));
          else if (entry.current) { sock.send(JSON.stringify(entry.current)); entry.current = null; }  // obuna bo'ldi: kutilgan amalni bajaramiz
        }
        else if (m.type === "rooms") { setRooms(m.rooms); if (m.stats) setStats(m.stats); }
        else if (m.type === "rank") setRank(m);
        else if (m.type === "invoice") {
          if (tg?.openInvoice) tg.openInvoice(m.url, (status) => { if (status === "paid") { sock.send(JSON.stringify({ type: "shop" })); haptic("medium"); } });
          else setError(t("To'lov faqat Telegram ichida ishlaydi"));
        }
        else if (m.type === "topup") setTp(m);
        else if (m.type === "tasks") { setTasks(m); setProfile(m.profile); if (m.got) haptic("medium"); }
        else if (m.type === "spin") { setSpin({ ...m, k: Date.now() }); setProfile(m.profile); }
        else if (m.type === "pushup") { setPu((p) => ({ ...p, [m.kind]: m })); if (m.profile) setProfile(m.profile); }
        else if (m.type === "duel") {
          setDu((p) => ({ ...p, [m.kind]: m.kind === "state" ? { ...m, duel: { ...m.duel, _at: performance.now() } } : m }));
          if (m.kind === "state") setScreen("pushup");
          if (m.profile) setProfile(m.profile);
        }
        else if (m.type === "weekly") setWeekly(m);
        else if (m.type === "season") setSeason(m);
        else if (m.type === "withdraw") { setWd(m); setProfile(m.profile); }
        else if (m.type === "shop") { setShop(m); setProfile(m.profile); }
        else if (m.type === "react") window.dispatchEvent(new CustomEvent("kj-react", { detail: m }));
        else if (m.type === "admin_stats") setAdminStats(m);
        else if (m.type === "stats") setStats(m.stats);
        else if (m.type === "left") { setState(null); setScreen(pendingGo.current || "home"); pendingGo.current = null; sock.send(JSON.stringify({ type: "profile" })); }
        else if (m.type === "error") {
          setError(tmsg(m.message)); sfx.error(); haptic("error");
          if (m.code === "auth") { fatal.current = true; setStatus("fatal"); }
        }
      };
      sock.onclose = () => {
        if (!alive.current || fatal.current) return;
        if (tries.current >= MAX_TRIES) { setStatus("closed"); return; }
        setStatus("reconnecting");
        retry = setTimeout(connect, Math.min(1000 * 2 ** tries.current, 8000));
        tries.current += 1;
      };
    };
    connect();

    // telefon uyg'onganda yoki internet qaytganda darhol qayta ulanamiz
    const wake = () => {
      if (ws.current?.readyState === 3 && alive.current && !fatal.current) { clearTimeout(retry); tries.current = 0; connect(); }
    };
    window.addEventListener("online", wake);
    document.addEventListener("visibilitychange", wake);
    return () => {
      alive.current = false;
      clearTimeout(splash); clearTimeout(retry);
      window.removeEventListener("online", wake);
      document.removeEventListener("visibilitychange", wake);
      ws.current?.close();
    };
  }, []);

  useEffect(() => { if (error) { const t = setTimeout(() => setError(""), 2800); return () => clearTimeout(t); } }, [error]);

  if (status === "fatal") {
    return <div className="screen centered"><h3>{t("Sessiya eskirgan")}</h3><p className="hint">{t("Ilovani Telegram'dan qayta oching.")}</p></div>;
  }
  if (status === "closed") {
    return (
      <div className="screen centered">
        <h3>{t("Aloqa uzildi")}</h3>
        <p className="hint">{t("Internetni tekshiring va qayta urinib ko'ring.")}</p>
        <button className="btn y" onClick={() => location.reload()}>{t("Qayta ulanish")}</button>
      </div>
    );
  }
  if (!profile || !minSplash) return <Splash />;
  if (needSub.length) {
    return (
      <>
        <Subscribe channels={needSub} send={send} />
        {error && <div className="toast">{error}</div>}
      </>
    );
  }

  let view;
  if (state?.started) view = <Game state={state} send={send} emojis={profile?.emojis} onBuy={() => { pendingGo.current = "coins"; send({ type: "leave" }); }} />;
  else if (state) view = <Waiting state={state} send={send} />;
  else if (screen === "rooms") view = <Rooms rooms={rooms} stats={stats} send={send} go={go} />;
  else if (screen === "pushup") view = <Pushup du={du} tasks={tasks} shop={shop} pu={{ info: pu.info, start: pu.start, result: pu.result }} send={send} go={go} profile={profile} />;

  else if (screen === "quick") view = <Quick go={go} send={send} profile={profile} />;
  else if (screen === "bots") view = <Bots go={go} send={send} profile={profile} />;
  else if (screen === "create") view = <CreateRoom go={go} send={send} defaultName={profile.name} profile={profile} />;
  else if (screen === "profile") view = <Profile profile={profile} go={go} />;
  else if (screen === "rank") view = <Rank rank={rank} send={send} go={go} me={profile.id} weekly={weekly} season={season} />;
  else if (screen === "admin") view = <Admin data={adminStats} send={send} go={go} />;
  else if (screen === "rewards") view = <Rewards data={tasks} send={send} go={go} profile={profile} spin={spin} />;
  else if (screen === "withdraw") view = <Withdraw data={wd} send={send} go={go} profile={profile} />;
  else if (screen === "shop") view = <Shop data={shop} send={send} go={go} tp={tp} />;
  else if (screen === "coins") view = <Shop data={shop} send={send} go={go} tp={tp} initial="coins" />;
  else if (screen === "settings") view = <Settings go={go} onLang={onLang} />;
  else view = <Home profile={profile} stats={stats} go={go} send={send} demo={__OFFLINE__} />;

  return (
    <>
      <div key={lang} style={{ display: "contents" }}>{view}</div>
      {status === "reconnecting" && <div className="reconnect">⟳ {t("Qayta ulanmoqda…")}</div>}
      {error && <div className="toast">{error}</div>}
    </>
  );
}
