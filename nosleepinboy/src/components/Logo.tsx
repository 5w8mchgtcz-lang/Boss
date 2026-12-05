import Link from "next/link";

export function Logo({ className = "" }: { className?: string }) {
  return (
    <Link href="/" className={`group inline-flex items-center gap-2 ${className}`} aria-label="Nosleepinboy, accueil">
      <span className="relative grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-pink via-orange to-sun shadow-[0_0_24px_-4px_rgba(255,46,136,.8)]">
        <span className="font-display text-lg leading-none text-night">N</span>
      </span>
      <span className="font-display text-xl tracking-wide">
        NOSLEEPIN<span className="text-sunset">BOY</span>
      </span>
    </Link>
  );
}
