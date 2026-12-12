import Link from "next/link";
import { visualLayers } from "@/lib/visuals";

/** Logo nosleepinboy : un soleil couchant néon + le nom en Unbounded. */
export function Mark({ className = "h-7 w-7" }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden>
      <defs>
        <linearGradient id="nsb-sun" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#ffd36b" />
          <stop offset=".5" stopColor="#ff9e3d" />
          <stop offset="1" stopColor="#ff3fb4" />
        </linearGradient>
        <clipPath id="nsb-clip">
          <circle cx="20" cy="20" r="17" />
        </clipPath>
      </defs>
      <circle cx="20" cy="20" r="17" fill="url(#nsb-sun)" />
      <g clipPath="url(#nsb-clip)" fill="#07050d">
        <rect x="0" y="22" width="40" height="2.2" />
        <rect x="0" y="27" width="40" height="2.8" />
        <rect x="0" y="32.5" width="40" height="3.4" />
      </g>
      <circle cx="20" cy="20" r="18.5" fill="none" stroke="#33f0ff" strokeOpacity=".55" strokeWidth="1" />
    </svg>
  );
}

export function Logo({ className = "", size = "md" }: { className?: string; size?: "md" | "lg" }) {
  const big = size === "lg";
  return (
    <Link href="/" className={`inline-flex items-center ${big ? "gap-3" : "gap-2"} ${className}`} aria-label="nosleepinboy, accueil">
      <Mark className={big ? "h-12 w-12" : "h-8 w-8"} />
      <span className={`font-display font-bold lowercase leading-none tracking-[-0.03em] text-white ${big ? "text-[22px]" : "text-[16px]"}`}>
        nosleepinboy
      </span>
    </Link>
  );
}

/**
 * Photo de profil : public/visuels/profil.jpg, cerclée de néon.
 * Tant que la photo manque, on voit le soleil du logo.
 */
export function Avatar({ className = "h-20 w-20" }: { className?: string }) {
  return (
    <span className={`relative block shrink-0 rounded-full p-[3px] shadow-[0_0_28px_rgba(255,63,180,.5)] [background:linear-gradient(135deg,#33f0ff,#ff3fb4_55%,#ff9e3d)] ${className}`}>
      <span className="relative block h-full w-full overflow-hidden rounded-full bg-night">
        <Mark className="absolute inset-0 h-full w-full" />
        <span
          role="img"
          aria-label="Photo de profil de nosleepinboy"
          className="absolute inset-0 bg-cover bg-center"
          style={{ backgroundImage: visualLayers("profil") }}
        />
      </span>
    </span>
  );
}
