import { useEffect, useState } from "react";
import { LEVEL_STYLES, levelForScore } from "../utils/format";

/** Animated circular gauge for a 0-100 risk score. */
export default function RiskGauge({ score = 0, size = 220, label = "Risk score" }) {
  const [shown, setShown] = useState(0);
  const level = levelForScore(score) || "LOW";
  const color = LEVEL_STYLES[level].color;
  const stroke = 16;
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const arc = circ * 0.75; // 270 degree gauge
  const offset = arc - (arc * shown) / 100;

  useEffect(() => {
    let raf;
    const start = performance.now();
    const from = 0;
    const tick = (t) => {
      const k = Math.min(1, (t - start) / 900);
      const eased = 1 - Math.pow(1 - k, 3);
      setShown(Math.round(from + (score - from) * eased));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [score]);

  return (
    <div className="relative" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${score} of 100, ${level} risk`}>
      <svg width={size} height={size} className="rotate-[135deg]">
        <defs>
          <linearGradient id="gauge-track" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#10b981" />
            <stop offset="50%" stopColor="#f59e0b" />
            <stop offset="100%" stopColor="#ef4444" />
          </linearGradient>
        </defs>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth={stroke} strokeLinecap="round"
          className="stroke-slate-200 dark:stroke-white/10" strokeDasharray={`${arc} ${circ}`} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={`${arc} ${circ}`} strokeDashoffset={offset}
          style={{ filter: `drop-shadow(0 0 10px ${color}88)`, transition: "stroke .3s" }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-6xl font-bold text-slate-900 dark:text-white">{shown}</span>
        <span className="muted text-xs">out of 100</span>
        <span className="mt-2 rounded-full px-3 py-1 text-xs font-bold tracking-wider" style={{ background: `${color}22`, color }}>
          {level} RISK
        </span>
      </div>
    </div>
  );
}
