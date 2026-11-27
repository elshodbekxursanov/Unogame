// Haqiqiy UNO kartasiga o'xshash SVG karta (viewBox 100x150)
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
        <rect key={i} x={-9 + (i - (cs.length - 1) / 2) * 11} y={-24 + (i % 2) * 4} width="17" height="26" rx="3" fill={c} stroke="#fff" strokeWidth="1.5"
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
  if (v === "+2") return <g transform={`scale(${scale})`}><Plus fill={fill} /><text y="36" textAnchor="middle" fontSize="22" fontWeight="900" fill={fill}>+2</text></g>;
  if (v === "+4") return <g transform={`scale(${scale})`}><Plus colors={[INK.B, INK.G, INK.Y, INK.R]} /><text y="36" textAnchor="middle" fontSize="22" fontWeight="900" fill="#fff" stroke="#000" strokeWidth="1.2" paintOrder="stroke">+4</text></g>;
  if (v === "wild") return null;
  return <text textAnchor="middle" dominantBaseline="central" fontSize={64 * scale} fontWeight="900" fill={ink} stroke="#00000066" strokeWidth="1.5" paintOrder="stroke" fontFamily="Arial Black, Arial, sans-serif">{v}</text>;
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
  const h = r * 1.35;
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
        <rect x="6" y="6" width="88" height="138" rx="7" fill="#111" />
        <defs><linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".3" /><stop offset=".55" stopColor="#fff" stopOpacity="0" /></linearGradient></defs>
        <rect x="6" y="6" width="88" height="138" rx="7" fill="url(#gl)" />
        <ellipse cx="50" cy="75" rx="32" ry="50" fill="#e0241b" transform="rotate(32 50 75)" />
        <text x="50" y="75" textAnchor="middle" dominantBaseline="central" fontSize="30" fontWeight="900" fontStyle="italic"
              fill="#f7c600" stroke="#111" strokeWidth="1.6" paintOrder="stroke" transform="rotate(-10 50 75)" fontFamily="Arial Black, Arial, sans-serif">UNO</text>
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
      {/* oq qiyshiq oval (wild kartada 4 rangli) */}
      {wild
        ? <g transform="translate(50 75) rotate(32)"><WildOval r={31} /></g>
        : <ellipse cx="50" cy="75" rx="31" ry="46" fill="#fff" transform="rotate(32 50 75)" />}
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
