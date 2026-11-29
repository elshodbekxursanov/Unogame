import { BRAND } from "./brand.js";
// SVG o'yin kartasi (viewBox 100x150). Brend: brand.js
const HEX = { R: "#e0241b", Y: "#f7c600", G: "#2a9c3f", B: "#0a63b8", W: "#1a1a1a" };
const INK = { R: "#e0241b", Y: "#f7c600", G: "#2a9c3f", B: "#0a63b8" };

function Reverse({ fill }) {
  const arrow = "M-17 5 L-17 -5 L1 -5 L1 -13 L19 0 L1 13 L1 5 Z";
  return (
    <g fill={fill} transform="rotate(-38)">
      <path d={arrow} transform="translate(0 -13)" />
      <path d={arrow} transform="translate(0 13) rotate(180)" />
    </g>
  );
}
function Skip({ fill }) {
  return (
    <g fill="none" stroke={fill} strokeWidth="7">
      <circle r="19" />
      <line x1="-13" y1="13" x2="13" y2="-13" />
    </g>
  );
}
function Plus({ n, fill, colors }) {
  // +2 / +4: bir-birining ustiga qo'yilgan kichik kartalar
  const cs = colors ?? [fill, fill];
  return (
    <g>
      {cs.map((c, i) => (
        <rect key={i} x={-9 + (i - (cs.length - 1) / 2) * 11} y={-21 + (i % 2) * 4} width="17" height="26" rx="3" fill={c} stroke="#fff" strokeWidth="1.5"
              transform={`rotate(${(i - (cs.length - 1) / 2) * 12})`} />
      ))}
    </g>
  );
}
function Symbol({ card, fill, scale = 1 }) {
  const { v, c } = card;
  const ink = c === "W" ? "#fff" : fill;
  if (v === "skip") return <g transform={`scale(${scale})`}><Skip fill={fill} /></g>;
  if (v === "reverse") return <g transform={`scale(${scale * 1.1})`}><Reverse fill={fill} /></g>;
  if (v === "+2") return <g transform={`scale(${scale})`}><Plus fill={fill} /><text y="29" textAnchor="middle" fontSize="20" fontWeight="900" fill={fill}>+2</text></g>;
  if (v === "+4") return <g transform={`scale(${scale})`}><Plus colors={[INK.B, INK.G, INK.Y, INK.R]} /><text y="29" textAnchor="middle" fontSize="20" fontWeight="900" fill="#fff" stroke="#000" strokeWidth="1.2" paintOrder="stroke">+4</text></g>;
  if (v === "wild") return null;
  return <text textAnchor="middle" dominantBaseline="central" fontSize={54 * scale} fontWeight="900" fill={ink} stroke="#00000066" strokeWidth="1.5" paintOrder="stroke" fontFamily="Arial Black, Arial, sans-serif">{v}</text>;
}

function Corner({ card }) {
  const { v, c } = card;
  const fill = "#fff";
  const text = v === "skip" || v === "reverse" || v === "wild" ? null : v;
  return (
    <g>
      {text ? (
        <text x="0" y="0" textAnchor="middle" dominantBaseline="central" fontSize={text.length > 1 ? 15 : 20} fontWeight="900" fill={fill}
              stroke="#0004" strokeWidth="0.6" fontFamily="Arial Black, Arial, sans-serif">{text}</text>
      ) : v === "wild" ? (
        <WildOval r={9} />
      ) : (
        <g transform="scale(.36)"><Symbol card={card} fill={fill} /></g>
      )}
    </g>
  );
}

function WildOval({ r = 30 }) {
  const h = r;
  return (
    <g>
      <clipPath id={`wo${r}`}><ellipse rx={r} ry={h} /></clipPath>
      <g clipPath={`url(#wo${r})`} transform="rotate(0)">
        <rect x={-r} y={-h} width={r} height={h} fill={INK.R} />
        <rect x={0} y={-h} width={r} height={h} fill={INK.B} />
        <rect x={-r} y={0} width={r} height={h} fill={INK.Y} />
        <rect x={0} y={0} width={r} height={h} fill={INK.G} />
      </g>
      <ellipse rx={r} ry={h} fill="none" stroke="#fff" strokeWidth={r / 10} />
    </g>
  );
}

export default function Card({ card, onClick, disabled, small, back, style, className = "" }) {
  const cls = `ucard ${small ? "small" : ""} ${disabled ? "dim" : ""} ${onClick && !disabled ? "can" : ""} ${className}`;
  if (back) {
    return (
      <svg className={cls} viewBox="0 0 100 150" style={style}>
        <rect x="1" y="1" width="98" height="148" rx="10" fill="#fff" />
        <defs>
          <linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".3" /><stop offset=".55" stopColor="#fff" stopOpacity="0" /></linearGradient>
          <pattern id="bk" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0H14M0 0V14" style={{ stroke: "var(--bk-ac, #ffd84a)" }} strokeOpacity=".3" strokeWidth="1.4" fill="none" /></pattern>
        </defs>
        <rect x="6" y="6" width="88" height="138" rx="7" style={{ fill: "var(--bk-bg, #2b1466)" }} />
        <rect x="6" y="6" width="88" height="138" rx="7" fill="url(#bk)" />
        <rect x="6" y="6" width="88" height="138" rx="7" fill="url(#gl)" />
        <circle cx="50" cy="75" r="27" style={{ fill: "var(--bk-ac, #f7c600)" }} stroke="#fff" strokeWidth="3" />
        <text x="50" y="76" textAnchor="middle" dominantBaseline="central" fontSize="25" fontWeight="900" style={{ fill: "var(--bk-bg, #2b1466)" }} stroke="#fff" strokeWidth=".8" paintOrder="stroke" fontFamily="Arial Black, Arial, sans-serif">{BRAND.mono}</text>
      </svg>
    );
  }
  const bg = HEX[card.c];
  const wild = card.c === "W";
  const fill = wild ? "#fff" : INK[card.c];
  const svg = (
    <svg className={cls} viewBox="0 0 100 150" style={style} onClick={disabled ? undefined : onClick}>
      <rect x="1" y="1" width="98" height="148" rx="10" fill="#fff" />
      <rect x="6" y="6" width="88" height="138" rx="7" fill={bg} />
      <defs><linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".3" /><stop offset=".55" stopColor="#fff" stopOpacity="0" /></linearGradient></defs>
      {/* oq doira (wild kartada 4 rangli) */}
      {wild
        ? <g transform="translate(50 75) rotate(45)"><WildOval r={34} /></g>
        : <circle cx="50" cy="75" r="34" fill="#fff" />}
      <g transform="translate(50 75)">
        {wild ? (card.v === "+4" ? <Symbol card={card} fill="#fff" scale={1.0} /> : null) : <Symbol card={card} fill={fill} />}
      </g>
      <rect x="6" y="6" width="88" height="138" rx="7" fill="url(#gl)" />
      <g transform="translate(19 21)"><Corner card={card} /></g>
      <g transform="translate(81 129) rotate(180)"><Corner card={card} /></g>
    </svg>
  );
  return svg;
}
