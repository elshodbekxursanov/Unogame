import { t } from "./i18n.js";
import Card from "./Card.jsx";
import { Logo } from "./ui.jsx";

const flying = [
  { c: "B", v: "5", x: 6, y: 6, r: -24 }, { c: "Y", v: "3", x: 66, y: 4, r: 22 },
  { c: "R", v: "7", x: 2, y: 62, r: 18 }, { c: "G", v: "+2", x: 70, y: 56, r: -20 },
  { c: "W", v: "wild", x: 30, y: 66, r: 8 },
];

export default function Splash() {
  return (
    <div className="splash">
      {flying.map((c, i) => (
        <div key={i} className="fly" style={{ left: `${c.x}%`, top: `${c.y}%`, transform: `rotate(${c.r}deg)`, animationDelay: `${i * 0.25}s` }}>
          <Card card={c} />
        </div>
      ))}
      <Logo size={300} />
      <div className="loadwrap">
        <div className="loadtxt">{t("Yuklanmoqda…")}</div>
        <div className="loadbar"><i /></div>
      </div>
    </div>
  );
}
