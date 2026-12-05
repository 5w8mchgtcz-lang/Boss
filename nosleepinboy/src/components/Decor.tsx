/** Éléments de décor du hero : palmiers, vagues de lumière, étoiles. Dessinés à la main en SVG. */

export function Palm({ className = "", flip = false }: { className?: string; flip?: boolean }) {
  return (
    <svg viewBox="0 0 300 520" className={className} style={flip ? { transform: "scaleX(-1)" } : undefined} aria-hidden>
      <g fill="#07051a">
        <path d="M150 520 C 152 420, 150 330, 168 230 C 176 190, 180 160, 178 128 L 186 128 C 190 162, 186 196, 178 236 C 162 330, 166 420, 170 520 Z" />
        <path d="M182 132 C 140 96, 80 92, 20 128 C 70 112, 120 116, 160 146 Z" />
        <path d="M182 132 C 150 70, 96 40, 40 46 C 92 64, 136 96, 166 144 Z" />
        <path d="M182 130 C 186 70, 170 26, 140 0 C 162 42, 170 86, 170 140 Z" />
        <path d="M182 130 C 220 78, 262 62, 300 70 C 258 84, 222 110, 194 146 Z" />
        <path d="M182 132 C 236 116, 274 136, 296 182 C 262 150, 226 142, 190 148 Z" />
        <path d="M180 134 C 160 160, 120 200, 104 250 C 128 206, 156 176, 190 150 Z" />
        <path d="M184 134 C 214 160, 236 196, 240 240 C 224 200, 202 172, 176 150 Z" />
      </g>
    </svg>
  );
}

export function LightWaves({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 1440 400" preserveAspectRatio="none" className={className} aria-hidden>
      <defs>
        <linearGradient id="lw1" x1="0" x2="1">
          <stop offset="0" stopColor="#21d4fd" stopOpacity="0" />
          <stop offset=".4" stopColor="#21d4fd" stopOpacity=".9" />
          <stop offset="1" stopColor="#3d7bff" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="lw2" x1="0" x2="1">
          <stop offset="0" stopColor="#b721ff" stopOpacity="0" />
          <stop offset=".6" stopColor="#ff2e88" stopOpacity=".8" />
          <stop offset="1" stopColor="#ff7a18" stopOpacity="0" />
        </linearGradient>
        <filter id="glow" x="-20%" y="-50%" width="140%" height="200%">
          <feGaussianBlur stdDeviation="6" result="b" />
          <feMerge>
            <feMergeNode in="b" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
      </defs>
      <g className="wave" filter="url(#glow)" fill="none" strokeLinecap="round">
        <path d="M-50 260 C 260 120, 520 340, 820 200 S 1300 80, 1500 180" stroke="url(#lw1)" strokeWidth="3" />
        <path d="M-50 290 C 300 160, 560 360, 860 230 S 1320 120, 1500 220" stroke="url(#lw1)" strokeWidth="1.5" opacity=".6" />
      </g>
      <g className="wave-2" filter="url(#glow)" fill="none" strokeLinecap="round">
        <path d="M-50 180 C 240 300, 600 80, 900 220 S 1280 320, 1500 140" stroke="url(#lw2)" strokeWidth="2.5" />
        <path d="M-50 210 C 280 320, 620 110, 940 250 S 1300 340, 1500 170" stroke="url(#lw2)" strokeWidth="1.2" opacity=".5" />
      </g>
    </svg>
  );
}

const STARS = Array.from({ length: 38 }, (_, i) => ({
  left: (i * 37.3) % 100,
  top: (i * 23.7) % 55,
  size: (i % 3) + 1,
  delay: (i % 7) * 0.6,
}));

export function Stars() {
  return (
    <div className="pointer-events-none absolute inset-0" aria-hidden>
      {STARS.map((s, i) => (
        <span
          key={i}
          className="particle"
          style={{ left: `${s.left}%`, top: `${s.top}%`, width: s.size, height: s.size, animationDelay: `${s.delay}s` }}
        />
      ))}
    </div>
  );
}

export function PackIcon({ name }: { name: "console" | "pad" | "hdmi" | "game" }) {
  const common = { fill: "none", stroke: "currentColor", strokeWidth: 1.6, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  switch (name) {
    case "console":
      return (
        <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden>
          <path {...common} d="M17 6c-3 0-4 2-4 5v26c0 3 1 5 4 5h3V6h-3zM31 6c3 0 4 2 4 5v26c0 3-1 5-4 5h-3V6h3z" />
          <rect {...common} x="20" y="10" width="8" height="30" rx="2" />
        </svg>
      );
    case "pad":
      return (
        <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden>
          <path {...common} d="M14 14h20c5 0 8 4 9 10l2 9c1 4-1 6-4 6-2 0-4-2-6-5l-2-3H15l-2 3c-2 3-4 5-6 5-3 0-5-2-4-6l2-9c1-6 4-10 9-10z" />
          <path {...common} d="M14 21v6M11 24h6" />
          <circle cx="33" cy="22" r="1.4" fill="currentColor" />
          <circle cx="36" cy="25" r="1.4" fill="currentColor" />
        </svg>
      );
    case "hdmi":
      return (
        <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden>
          <path {...common} d="M12 8h14v8l-2 3H14l-2-3V8zM19 19v8c0 8 6 10 12 10h5" />
          <path {...common} d="M16 12h6" />
          <rect {...common} x="36" y="32" width="6" height="10" rx="1" />
        </svg>
      );
    case "game":
      return (
        <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden>
          <circle {...common} cx="24" cy="24" r="17" />
          <circle {...common} cx="24" cy="24" r="4" />
          <path {...common} d="M24 11a13 13 0 0 1 13 13" opacity=".6" />
        </svg>
      );
  }
}
