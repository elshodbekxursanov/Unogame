import { useEffect } from "react";
import { TopBar } from "./ui.jsx";

// Faqat admin uchun: /start statistikasi, onlayn ko'rsatkichlar, reklama manbalari
export default function Admin({ data, send, go }) {
  useEffect(() => {
    send({ type: "admin_stats" });
    const t = setInterval(() => send({ type: "admin_stats" }), 8000);
    return () => clearInterval(t);
  }, []); // eslint-disable-line
  const s = data?.starts, o = data?.stats;
  const Row = ({ k, v }) => <div className="panel rankrow"><span className="rn">{k}</span><span className="rw">{v}</span></div>;
  return (
    <div className="screen">
      <TopBar title="Statistika" onBack={() => go("home")} />
      <div className="list">
        {!data && <div className="empty">Yuklanmoqda…</div>}
        {data && <>
          <Row k="▶️ /start bosganlar" v={s.total} />
          <Row k="Bugun yangi" v={`+${s.today}`} />
          <Row k="7 kunda yangi" v={`+${s.week}`} />
          <Row k="📱 Mini App'ni ochgan" v={s.opened} />
          <Row k="🎮 O'ynagan" v={s.played} />
          <Row k="👥 Jami o'yinchilar" v={data.players} />
          <Row k="🟢 Onlayn" v={o.online} />
          <Row k="O'yinda / ochiq xonalar" v={`${o.playing} / ${o.open_rooms}`} />
          {data.sources.length > 0 && <div className="empty" style={{ padding: "10px 0 0" }}>📈 Manbalar (kirgan / o'ynagan)</div>}
          {data.sources.map((r) => <Row key={r.source} k={r.source} v={`${r.users} / ${r.played}`} />)}
        </>}
      </div>
    </div>
  );
}
