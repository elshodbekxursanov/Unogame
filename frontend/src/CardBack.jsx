
// Karta orqasi san'ati (viewBox 100x150, ichki maydon x6 y6 88x138). id'lar backend/uno/shop.py bilan bir xil.
const rnd = (() => { let s = 7; return () => ((s = (s * 16807) % 2147483647) / 2147483647); })();
const STARS = Array.from({ length: 46 }, () => ({ x: 8 + rnd() * 84, y: 8 + rnd() * 134, r: 0.4 + rnd() * 1.3, o: 0.4 + rnd() * 0.6 }));

const Mono = ({ fill, ink, ring = "#fff", r = 24, y = 75 }) => (
  <g>
    <circle cx="50" cy={y} r={r} fill={fill} stroke={ring} strokeWidth="2.6" />
        <polygon points="0,-1 .29,-.4 .95,-.31 .47,.15 .59,.81 0,.5 -.59,.81 -.47,.15 -.95,-.31 -.29,-.4" transform={`translate(50 ${y}) scale(${r * 0.62})`} fill={ink} />
  </g>
);
const Grad = ({ id, stops, x2 = 1, y2 = 1 }) => (
  <linearGradient id={id} x1="0" y1="0" x2={x2} y2={y2}>{stops.map(([o, c], i) => <stop key={i} offset={o} stopColor={c} />)}</linearGradient>
);
const waves = (c) => [24, 44, 64, 84, 104, 124].map((y) => <path key={y} d={`M6 ${y} q11 -9 22 0 t22 0 t22 0 t22 0`} stroke={c} strokeWidth="1.6" fill="none" opacity=".38" />);

// har bir dizayn: { border, art(id, small), shine }
const ART = {
  back_classic: { art: () => (
    <g>
      <rect x="6" y="6" width="88" height="138" fill="#2b1466" />
      <defs><pattern id="pcl" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0H14M0 0V14" stroke="#ffd84a" strokeOpacity=".3" strokeWidth="1.4" fill="none" /></pattern></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#pcl)" />
      <Mono fill="#f7c600" ink="#2b1466" r={27} />
    </g>) },

  back_ocean: { art: () => (
    <g>
      <defs><Grad id="gOc" x2={0} stops={[[0, "#12a0c8"], [1, "#06263f"]]} /></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gOc)" />{waves("#bff3ff")}
      {[[20, 40, 3], [78, 58, 2.2], [30, 108, 2.6], [70, 124, 3.4], [16, 80, 1.8]].map(([x, y, r], i) => <circle key={i} cx={x} cy={y} r={r} fill="none" stroke="#dff9ff" strokeWidth="1" opacity=".7" />)}
      <Mono fill="#e8fbff" ink="#06385f" />
    </g>) },

  back_fire: { shine: true, art: () => (
    <g>
      <defs><Grad id="gFi" x2={0} stops={[[0, "#1a0303"], [0.55, "#8a1408"], [1, "#ff8a1f"]]} /></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gFi)" />
      <path d="M6 144 Q14 112 22 130 Q28 92 38 126 Q46 84 54 128 Q62 98 70 128 Q80 100 86 132 L94 144Z" fill="#ff6a00" opacity=".9" />
      <path d="M6 144 Q18 124 26 138 Q34 112 44 138 Q54 116 62 138 Q72 120 80 138 Q88 126 94 144Z" fill="#ffd84a" opacity=".9" />
      <Mono fill="#2a0603" ink="#ffb347" ring="#ffb347" y={62} />
    </g>) },

  back_forest: { art: () => (
    <g>
      <defs><Grad id="gFo" stops={[[0, "#1f8a3c"], [1, "#05260f"]]} />
        <pattern id="pLf" width="22" height="22" patternUnits="userSpaceOnUse"><ellipse cx="6" cy="6" rx="3.6" ry="8" transform="rotate(40 6 6)" fill="#b9ff9d" opacity=".28" /><ellipse cx="17" cy="17" rx="3.6" ry="8" transform="rotate(-40 17 17)" fill="#b9ff9d" opacity=".2" /></pattern></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gFo)" /><rect x="6" y="6" width="88" height="138" fill="url(#pLf)" />
      <Mono fill="#e8ffe0" ink="#0d4a2a" />
    </g>) },

  back_pink: { art: () => (
    <g>
      <defs><Grad id="gPk" stops={[[0, "#ff9ad0"], [1, "#7a1456"]]} />
        <pattern id="pFl" width="24" height="24" patternUnits="userSpaceOnUse">{[0, 72, 144, 216, 288].map((a) => <circle key={a} cx={12 + 4.6 * Math.cos((a * Math.PI) / 180)} cy={12 + 4.6 * Math.sin((a * Math.PI) / 180)} r="2.6" fill="#fff" opacity=".28" />)}<circle cx="12" cy="12" r="1.8" fill="#ffe27a" opacity=".6" /></pattern></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gPk)" /><rect x="6" y="6" width="88" height="138" fill="url(#pFl)" />
      <Mono fill="#fff0f8" ink="#8a1a5c" />
    </g>) },

  back_black: { art: () => (
    <g>
      <defs><pattern id="pCb" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#0b0b0d" /><rect width="4" height="4" fill="#202024" /><rect x="4" y="4" width="4" height="4" fill="#202024" /></pattern></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#pCb)" />
      <rect x="12" y="12" width="76" height="126" rx="5" fill="none" stroke="#c9c9c9" strokeWidth="1.2" opacity=".7" />
      <Mono fill="#dcdcdc" ink="#111" ring="#fff" />
    </g>) },

  back_ice: { shine: true, art: () => (
    <g>
      <defs><Grad id="gIc" stops={[[0, "#eafaff"], [1, "#4aa3dc"]]} /></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gIc)" />
      <g stroke="#fff" strokeWidth="3.4" strokeLinecap="round" transform="translate(50 75)">
        {[0, 60, 120].map((a) => <g key={a} transform={`rotate(${a})`}><line x1="0" y1="-38" x2="0" y2="38" /><path d="M-8 -26 L0 -18 L8 -26 M-8 26 L0 18 L8 26" fill="none" strokeWidth="2.4" /></g>)}
      </g>
      {[[20, 30], [80, 40], [24, 120], [78, 118], [14, 76]].map(([x, y], i) => <text key={i} x={x} y={y} fontSize="9" fill="#fff" textAnchor="middle" opacity=".85">✦</text>)}
      <Mono fill="#2d7fb8" ink="#fff" r={13} />
    </g>) },

  back_gold: { shine: true, border: "#f3d36a", art: () => (
    <g>
      <defs><Grad id="gGd" stops={[[0, "#fff3b0"], [0.45, "#d9a21b"], [1, "#fff0a0"]]} /></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gGd)" />
      {Array.from({ length: 11 }).map((_, i) => <g key={i} stroke="#8a5f00" strokeWidth="1" opacity=".3"><line x1={6 + i * 14 - 60} y1="6" x2={6 + i * 14 + 20} y2="144" /><line x1={6 + i * 14 + 30} y1="6" x2={6 + i * 14 - 50} y2="144" /></g>)}
      <rect x="11" y="11" width="78" height="128" rx="5" fill="none" stroke="#7a5200" strokeWidth="1.4" opacity=".7" />
      <Mono fill="#3d2a00" ink="#ffe27a" ring="#fff3b0" r={26} />
    </g>) },

  back_galaxy: { art: (id, small) => (
    <g>
      <defs><radialGradient id="gGx" cx=".5" cy=".42" r=".8"><stop offset="0" stopColor="#5b2aa8" /><stop offset=".55" stopColor="#1c0a4a" /><stop offset="1" stopColor="#05020f" /></radialGradient>
        <radialGradient id="gPl" cx=".35" cy=".3" r=".9"><stop offset="0" stopColor="#ffd2f6" /><stop offset=".6" stopColor="#c04ad0" /><stop offset="1" stopColor="#3a1170" /></radialGradient></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gGx)" />
      {(small ? STARS.slice(0, 16) : STARS).map((s, i) => <circle key={i} cx={s.x} cy={s.y} r={s.r} fill="#fff" opacity={s.o} />)}
      <ellipse cx="50" cy="75" rx="34" ry="9" fill="none" stroke="#9fe8ff" strokeWidth="3" transform="rotate(-24 50 75)" opacity=".9" />
      <circle cx="50" cy="75" r="19" fill="url(#gPl)" />
      <path d="M33 80 A34 9 0 0 0 67 70" fill="none" stroke="#9fe8ff" strokeWidth="3" transform="rotate(-24 50 75)" />
    </g>) },

  back_neon: { shine: true, art: () => (
    <g>
      <defs><linearGradient id="gNs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffe14a" /><stop offset="1" stopColor="#ff2bd6" /></linearGradient></defs>
      <rect x="6" y="6" width="88" height="138" fill="#09051a" />
      <circle cx="50" cy="56" r="24" fill="url(#gNs)" />
      {[48, 55, 62, 69].map((y) => <rect key={y} x="26" y={y} width="48" height={(y - 44) / 8} fill="#09051a" />)}
      <rect x="6" y="80" width="88" height="64" fill="#12062e" />
      {[84, 90, 98, 108, 120, 134].map((y) => <line key={y} x1="6" y1={y} x2="94" y2={y} stroke="#ff2bd6" strokeWidth="1.2" opacity=".8" />)}
      {Array.from({ length: 11 }).map((_, i) => <line key={i} x1="50" y1="80" x2={6 + i * 8.8} y2="144" stroke="#2bf0ff" strokeWidth="1.1" opacity=".75" />)}
      <rect x="9" y="9" width="82" height="132" rx="5" fill="none" stroke="#2bf0ff" strokeWidth="1.6" />
    </g>) },

  back_royal: { shine: true, border: "#e8c04a", art: () => (
    <g>
      <defs><Grad id="gRy" x2={0} stops={[[0, "#2a2f8f"], [1, "#0a0a2e"]]} />
        <pattern id="pRy" width="16" height="16" patternUnits="userSpaceOnUse"><path d="M8 1 L15 8 L8 15 L1 8Z" fill="none" stroke="#e8c04a" strokeWidth=".8" opacity=".3" /></pattern></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gRy)" /><rect x="6" y="6" width="88" height="138" fill="url(#pRy)" />
      <rect x="11" y="11" width="78" height="128" rx="5" fill="none" stroke="#e8c04a" strokeWidth="2" />
      <rect x="15" y="15" width="70" height="120" rx="3" fill="none" stroke="#e8c04a" strokeWidth=".7" />
      {[[15, 15], [85, 15], [15, 135], [85, 135]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r="3.4" fill="#e8c04a" />)}
      <path d="M30 70 L36 46 L44 62 L50 38 L56 62 L64 46 L70 70 Z" fill="#f3d36a" stroke="#fff3b0" strokeWidth="1.4" />
      <rect x="30" y="70" width="40" height="7" rx="2" fill="#e8c04a" />
      {[36, 50, 64].map((x) => <circle key={x} cx={x} cy={x === 50 ? 43 : 49} r="2.4" fill="#e0241b" />)}
    </g>) },

  back_dragon: { shine: true, border: "#d9a21b", art: () => (
    <g>
      <defs><Grad id="gDr" x2={0} stops={[[0, "#5a0a0a"], [1, "#120202"]]} />
        <pattern id="pSc" width="14" height="10" patternUnits="userSpaceOnUse"><path d="M0 10 Q7 -2 14 10" fill="none" stroke="#e0502c" strokeWidth="1.2" opacity=".6" /><path d="M-7 5 Q0 -7 7 5 M7 5 Q14 -7 21 5" fill="none" stroke="#e0502c" strokeWidth="1.2" opacity=".35" /></pattern>
        <radialGradient id="gEy" cx=".5" cy=".5" r=".6"><stop offset="0" stopColor="#fff3b0" /><stop offset="1" stopColor="#e08a00" /></radialGradient></defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#gDr)" /><rect x="6" y="6" width="88" height="138" fill="url(#pSc)" />
      <path d="M22 62 Q50 36 78 62 Q50 50 22 62Z" fill="#120202" stroke="#d9a21b" strokeWidth="2" />
      <ellipse cx="50" cy="75" rx="27" ry="14" fill="url(#gEy)" stroke="#d9a21b" strokeWidth="2.4" />
      <ellipse cx="50" cy="75" rx="4.6" ry="13" fill="#120202" />
      <path d="M22 88 Q50 112 78 88" fill="none" stroke="#d9a21b" strokeWidth="2" opacity=".8" />
    </g>) },

  back_diamond: { shine: true, border: "#cfe9ff", art: () => (
    <g>
      <defs><linearGradient id="gDm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#7df9ff" /><stop offset=".5" stopColor="#b388ff" /><stop offset="1" stopColor="#ff7eb6" /></linearGradient>
        <pattern id="pDm" width="16" height="22" patternUnits="userSpaceOnUse"><path d="M8 0 L16 11 L8 22 L0 11Z" fill="none" stroke="url(#gDm)" strokeWidth=".9" opacity=".55" /></pattern></defs>
      <rect x="6" y="6" width="88" height="138" fill="#05070f" /><rect x="6" y="6" width="88" height="138" fill="url(#pDm)" />
      <g stroke="#fff" strokeWidth="1.2" strokeLinejoin="round">
        <path d="M30 62 L40 46 L60 46 L70 62 L50 108Z" fill="url(#gDm)" />
        <path d="M30 62 L70 62 M40 46 L50 62 L60 46 M50 62 L50 108 M40 46 L30 62 L50 108 M60 46 L70 62 L50 108" fill="none" opacity=".75" />
        <path d="M40 46 L50 62 L60 46Z" fill="#fff" opacity=".4" />
      </g>
    </g>) },

  back_aurora: { shine: true, border: "#7df9ff", art: (id, small) => (
    <g>
      <rect x="6" y="6" width="88" height="138" fill="#050b1c" />
      {(small ? STARS.slice(0, 14) : STARS.slice(0, 30)).map((s, i) => <circle key={i} cx={s.x} cy={s.y} r={s.r * 0.8} fill="#fff" opacity={s.o} />)}
      {[[0, 48, "#3dffa8", "#3d9bff"], [1, 74, "#8a5bff", "#3dffa8"], [2, 100, "#ff5bd6", "#5bd8ff"]].map(([i, y, a, b]) => (
        <path key={i} d={`M6 ${y} C30 ${y - 28} 60 ${y + 24} 94 ${y - 10} L94 ${y + 18} C60 ${y + 46} 30 ${y} 6 ${y + 26}Z`} opacity=".62">
          <animate attributeName="fill" values={`${a};${b};${a}`} dur={`${5 + i}s`} repeatCount="indefinite" />
          <animateTransform attributeName="transform" type="translate" values={`0 0;0 ${6 - i * 3};0 0`} dur={`${4 + i}s`} repeatCount="indefinite" />
        </path>
      ))}
      <Mono fill="#07122b" ink="#9ffcff" ring="#9ffcff" r={17} y={122} />
    </g>) },

  back_holo: { shine: true, border: "url(#hgb)", art: () => (
    <g>
      <defs>
        <linearGradient id="hgb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#ff7eb6" /><stop offset=".33" stopColor="#7df9ff" /><stop offset=".66" stopColor="#ffe27a" /><stop offset="1" stopColor="#b388ff" /></linearGradient>
        <linearGradient id="hg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="100" y2="150">
          <stop offset="0" stopColor="#ff7eb6" /><stop offset=".25" stopColor="#ffe27a" /><stop offset=".5" stopColor="#7dffb5" /><stop offset=".75" stopColor="#7df9ff" /><stop offset="1" stopColor="#b388ff" />
          <animateTransform attributeName="gradientTransform" type="translate" values="-60 -90;60 90;-60 -90" dur="6s" repeatCount="indefinite" />
        </linearGradient>
        <pattern id="hp" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M6 0 L7.2 4.8 L12 6 L7.2 7.2 L6 12 L4.8 7.2 L0 6 L4.8 4.8Z" fill="#fff" opacity=".5" /></pattern>
      </defs>
      <rect x="6" y="6" width="88" height="138" fill="url(#hg)" /><rect x="6" y="6" width="88" height="138" fill="url(#hp)" />
      <polygon points="50,40 82,98 18,98" fill="rgba(255,255,255,.28)" stroke="#fff" strokeWidth="3" strokeLinejoin="round" />
      <polygon points="50,40 66,70 34,70" fill="rgba(255,255,255,.35)" />
      <path d="M2 82 L34 82 L50 69 L66 82 L98 82" fill="none" stroke="#fff" strokeWidth="2" opacity=".8" />
    </g>) },
};

export const BACK_IDS = Object.keys(ART);

export default function CardBack({ id, className, style, small }) {
  const d = ART[id] || ART.back_classic;
  return (
    <svg className={className} viewBox="0 0 100 150" style={style}>
      <defs><clipPath id="cbc"><rect x="6" y="6" width="88" height="138" rx="7" /></clipPath>
        <linearGradient id="cbs" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#fff" stopOpacity="0" /><stop offset=".5" stopColor="#fff" stopOpacity=".55" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></linearGradient>
        <linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".28" /><stop offset=".55" stopColor="#fff" stopOpacity="0" /></linearGradient></defs>
      <rect x="1" y="1" width="98" height="148" rx="10" fill={d.border || "#fff"} />
      <g clipPath="url(#cbc)">
        {d.art(id, small)}
        <rect x="6" y="6" width="88" height="138" fill="url(#cbg)" />
        {d.shine && !small && (
          <rect x="-40" y="0" width="26" height="150" fill="url(#cbs)" transform="skewX(-20)">
            <animate attributeName="x" from="-60" to="140" dur="3.8s" repeatCount="indefinite" />
          </rect>
        )}
      </g>
    </svg>
  );
}
