import { useEffect, useRef, useState } from "react";
import Gallery from "./Gallery.jsx";
import { LocalSocket } from "./offline.js";
import Splash from "./Splash.jsx";
import Home from "./Home.jsx";
import Rooms from "./Rooms.jsx";
import CreateRoom from "./CreateRoom.jsx";
import Waiting from "./Waiting.jsx";
import Game from "./Game.jsx";
import Profile from "./Profile.jsx";
import Rank from "./Rank.jsx";
import Settings from "./Settings.jsx";
import { haptic, sfx } from "./sfx.js";

const tg = window.Telegram?.WebApp;
const params = new URLSearchParams(location.search);
// Telegramsiz sinash: ?dev=1&name=Ali&id=5
const devUser = params.get("dev")
  ? { id: params.get("id") || String(Math.floor(Math.random() * 1e6)), name: params.get("name") || "Dev" }
  : null;

export default function App() {
  if (params.get("gallery")) return <Gallery />;

  const ws = useRef(null);
  const [state, setState] = useState(null);       // xona holati (xonada bo'lsa)
  const [screen, setScreen] = useState("home");
  const [profile, setProfile] = useState(null);
  const [rooms, setRooms] = useState(null);
  const [rank, setRank] = useState(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("connecting");
  const [minSplash, setMinSplash] = useState(false);

  const send = (m) => ws.current?.readyState === 1 && ws.current.send(JSON.stringify(m));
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
      if (m.type === "hello" || m.type === "profile") setProfile(m.profile);
      else if (m.type === "state") { setState(m); setError(""); }
      else if (m.type === "rooms") setRooms(m.rooms);
      else if (m.type === "rank") setRank(m);
      else if (m.type === "left") { setState(null); setScreen("home"); sock.send(JSON.stringify({ type: "profile" })); }
      else if (m.type === "error") { setError(m.message); sfx.error(); haptic("error"); }
    };
    sock.onclose = () => setStatus("closed");
    return () => { clearTimeout(splash); sock.close(); };
  }, []);

  useEffect(() => { if (error) { const t = setTimeout(() => setError(""), 2800); return () => clearTimeout(t); } }, [error]);

  if (status === "closed") return <div className="screen centered">Aloqa uzildi. Qayta oching.</div>;
  if (!profile || !minSplash) return <Splash />;

  let view;
  if (state?.started) view = <Game state={state} send={send} />;
  else if (state) view = <Waiting state={state} send={send} />;
  else if (screen === "rooms") view = <Rooms rooms={rooms} send={send} go={go} />;
  else if (screen === "create") view = <CreateRoom go={go} send={send} defaultName={profile.name} />;
  else if (screen === "profile") view = <Profile profile={profile} go={go} />;
  else if (screen === "rank") view = <Rank rank={rank} send={send} go={go} me={profile.id} />;
  else if (screen === "settings") view = <Settings go={go} />;
  else view = <Home profile={profile} go={go} send={send} offline={__OFFLINE__} />;

  return (
    <>
      {view}
      {error && <div className="toast">{error}</div>}
    </>
  );
}
