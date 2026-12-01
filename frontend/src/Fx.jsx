import { useMemo } from "react";

const seeded = (seed) => { let s = seed; return () => ((s = (s * 16807) % 2147483647) / 2147483647); };
const RAINBOW = ["#ff5252", "#ffd54f", "#69f0ae", "#40c4ff", "#b388ff", "#ff7eb6"];

// Karta tashlanganda tashlama kartasi atrofida chiqadigan effekt
export function PlayFx({ cfg, loop = false }) {
  const parts = useMemo(() => {
    const r = seeded(11);
    return Array.from({ length: cfg.count }).map((_, i) => {
      const a = (i / cfg.count) * Math.PI * 2 + r() * 0.6, d = 34 + r() * 46;
      return { g: cfg.glyphs[i % cfg.glyphs.length], c: cfg.colors[i % cfg.colors.length], dx: Math.cos(a) * d, dy: Math.sin(a) * d, rot: (r() - 0.5) * 320, s: (cfg.size || 14) * (0.7 + r() * 0.7), dl: r() * 0.12 };
    });
  }, [cfg]);
  return (
    <div className={`pfx ${loop ? "loop" : ""} ${cfg.hue ? "hue" : ""}`}>
      {cfg.flash && <b className="flash" />}
      {cfg.ring && <b className="ring" style={{ borderColor: cfg.ring, boxShadow: `0 0 14px ${cfg.ring}` }} />}
      {parts.map((p, i) => (
        <i key={i} style={{ color: p.c, fontSize: p.s, "--dx": `${p.dx}px`, "--dy": `${p.dy}px`, "--rot": `${p.rot}deg`, animationDelay: `${p.dl}s` }}>{p.g}</i>
      ))}
    </div>
  );
}

// G'alaba paytida butun ekranda chiqadigan effekt
export function WinFx({ cfg, small = false }) {
  const parts = useMemo(() => {
    const r = seeded(5);
    if (cfg.mode === "burst") {
      const centers = [[22, 26], [72, 20], [48, 38], [84, 44], [14, 52]];
      return centers.flatMap(([x, y], ci) => Array.from({ length: 14 }).map((_, i) => {
        const a = (i / 14) * Math.PI * 2, d = 46 + r() * 34;
        return { x, y, dx: Math.cos(a) * d, dy: Math.sin(a) * d, c: cfg.colors[(ci + i) % cfg.colors.length], g: cfg.glyphs[i % cfg.glyphs.length], dl: ci * 0.55 + r() * 0.1, s: 12 + r() * 6 };
      }));
    }
    return Array.from({ length: cfg.count }).map((_, i) => ({
      x: r() * 100, y: cfg.mode === "flash" ? r() * 80 : 0, c: cfg.colors[i % cfg.colors.length], g: cfg.glyphs[i % cfg.glyphs.length],
      dl: r() * 3.2, du: 2.4 + r() * 2.2, s: (cfg.size || 16) * (0.7 + r() * 0.8), dx: (r() - 0.5) * 60,
    }));
  }, [cfg]);
  return (
    <div className={`winfx ${cfg.mode} ${cfg.hue ? "hue" : ""} ${small ? "small" : ""}`}>
      {cfg.mode === "flash" && <b className="wflash" />}
      {parts.map((p, i) => (
        <i key={i} style={{ left: `${p.x}%`, top: cfg.mode === "burst" || cfg.mode === "flash" ? `${p.y}%` : undefined, color: p.c, fontSize: p.s, animationDelay: `${p.dl}s`, animationDuration: p.du ? `${p.du}s` : undefined, "--dx": `${p.dx}px`, "--dy": `${p.dy}px` }}>{p.g}</i>
      ))}
    </div>
  );
}

export { RAINBOW };
