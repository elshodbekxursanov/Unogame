import { t } from "./i18n.js";
import { Logo } from "./ui.jsx";

const tg = window.Telegram?.WebApp;

export default function Subscribe({ channels, send }) {
  const open = (url) => {
    if (tg?.openTelegramLink && /^https:\/\/t\.me\//.test(url)) tg.openTelegramLink(url);
    else window.open(url, "_blank");
  };
  return (
    <div className="screen centered">
      <Logo size={170} />
      <h2>{t("Kanalga obuna bo'ling")}</h2>
      <p className="hint">{channels.length > 1 ? t("O'ynash uchun quyidagi kanallarga obuna bo'ling, so'ng «Tekshirish» tugmasini bosing.") : t("O'ynash uchun quyidagi kanalga obuna bo'ling, so'ng «Tekshirish» tugmasini bosing.")}</p>
      <div className="rows subrows">
        {channels.map((c) => (
          <button key={c.url} className="panel row" onClick={() => open(c.url)}><span>📢 {c.name}</span><i>›</i></button>
        ))}
      </div>
      <button className="btn y wide" onClick={() => send({ type: "check_sub" })}>✅ {t("Tekshirish")}</button>
    </div>
  );
}
