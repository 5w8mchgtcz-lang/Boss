/** Icônes du pack, dessinées en SVG (trait fin, couleur courante). */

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
