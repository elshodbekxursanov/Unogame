import { t } from "./i18n.js";
import { useEffect, useState } from "react";
import { Avatar, TitleBadge as Ti, TopBar } from "./ui.jsx";
import { nameCls } from "./cosmetics.js";

const fmtLeft = (sec) => { const d = Math.floor(sec / 86400), h = Math.floor((sec % 86400) / 3600); return d > 0 ? `${d} ${t("kun")} ${h} ${t("soat")}` : `${h} ${t("soat")} ${Math.floor((sec % 3600) / 60)} ${t("daq")}`; };

export default function Rank({ rank, send, go, me, weekly, season }) {
  const [tab, setTab] = useState("all");
  useEffect(() => { send({ type: "rank" }); send({ type: "weekly" }); send({ type: "season" }); }, []); // eslint-disable-line
  const rows = rank?.rows ?? [];
  const mine = rank?.me;
  const inTop = rows.some((r) => r.id === me);
  return (
    <div className="screen">
      <TopBar title={t("Reyting")} onBack={() => go("home")} />
      <div className="tabs">
        <button className={tab === "all" ? "on" : ""} onClick={() => setTab("all")}>{t("Umumiy")}</button>
        <button className={tab === "season" ? "on" : ""} onClick={() => setTab("season")}>👑 {t("Sezon")}</button>
        <button className={tab === "week" ? "on" : ""} onClick={() => setTab("week")}>🏆 {t("Haftalik")}</button>
      </div>
      {tab === "season" && (
        <div className="list">
          <div className="panel wdbox seasonbox">
            <b>👑 {t("{n}-sezon", { n: season?.number ?? 1 })}</b>
            <div className="prizes">{(season?.prizes ?? [10000, 7500, 5000]).map((c, i) => <span key={i}>{["🥇", "🥈", "🥉"][i]} {c.toLocaleString()} 🪙</span>)}</div>
            {season && <small>⏳ {t("Sezon tugashiga:")} {fmtLeft(season.left)}</small>}
            <small>{t("Ball = XP + ochko (g'alaba +50, qatnashish +10). Faqat odamlar bilan o'yinlar hisoblanadi.")}</small>
            {season && <small>{t("Sizning ballingiz:")} <b>{season.me.score}</b>{season.me.rank ? ` · #${season.me.rank}` : ""}</small>}
          </div>
          {season && season.rows.length === 0 && <div className="empty">{t("Bu sezonda hali ball yo'q.")}<br />{t("Birinchi bo'ling!")}</div>}
          {(season?.rows ?? []).map((r, i) => (
            <div key={r.id} className={`panel rankrow ${r.id === me ? "me" : ""}`}>
              <b className="place">{["🥇", "🥈", "🥉"][i] ?? i + 1}</b>
              <Avatar p={r} size={38} />
              <span className="rn"><span className={nameCls(r.nfx)}>{r.name}</span><Ti id={r.title} /></span>
              <span className="rw">{r.score}<small> {t("ball")}</small></span>
            </div>
          ))}
        </div>
      )}
      {tab === "week" && (
        <div className="list">
          <div className="panel wdbox">
            <b>{weekly?.prize ? `🎁 ${t("Sovrin:")} ${weekly.prize}` : `🎁 ${t("Haftalik g'oliblarga sovrin")}`}</b>
            {weekly && <small>⏳ {t("Hafta tugashiga:")} {fmtLeft(weekly.left)}. {t("Hisobga faqat odamlar bilan g'alabalar kiradi.")}</small>}
          </div>
          {weekly && weekly.rows.length === 0 && <div className="empty">{t("Bu hafta hali g'olib yo'q.")}<br />{t("Birinchi bo'ling!")}</div>}
          {(weekly?.rows ?? []).map((r, i) => (
            <div key={r.id} className={`panel rankrow ${r.id === me ? "me" : ""}`}>
              <b className="place">{["🥇", "🥈", "🥉"][i] ?? i + 1}</b>
              <Avatar p={r} size={38} />
              <span className="rn"><span className={nameCls(r.nfx)}>{r.name}</span><Ti id={r.title} /></span>
              <span className="rw">🏆 {r.wins}</span>
            </div>
          ))}
        </div>
      )}
      <div className="list" style={{ display: tab === "all" ? undefined : "none" }}>
        {rank && rows.length === 0 && <div className="empty">{t("Hali hech kim o'ynamagan.")}<br />{t("Birinchi g'olib bo'ling!")}</div>}
        {rows.map((r, i) => (
          <div key={r.id} className={`panel rankrow ${r.id === me ? "me" : ""}`}>
            <b className="place">{["🥇", "🥈", "🥉"][i] ?? i + 1}</b>
            <Avatar p={r} size={38} />
            <span className="rn"><span className={nameCls(r.nfx)}>{r.name}</span><Ti id={r.title} /></span>
            <span className="rw">🏆 {r.wins}<small>/{r.games}</small></span>
          </div>
        ))}
        {rank && !inTop && mine?.games > 0 && (
          <div className="panel rankrow me">
            <b className="place">{mine.rank}</b><Avatar p={mine} size={38} /><span className="rn"><span className={nameCls(mine.equip?.name)}>{mine.name}</span><Ti id={mine.equip?.title} /></span>
            <span className="rw">🏆 {mine.wins}<small>/{mine.games}</small></span>
          </div>
        )}
      </div>
    </div>
  );
}
