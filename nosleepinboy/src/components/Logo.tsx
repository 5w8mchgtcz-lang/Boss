import Link from "next/link";

/** Logo nosleepinboy, d'après le PDF PROTOCOLE : ovale #95bf47 (≈ 79 × 63) + nom en Space Grotesk SemiBold. */
export function Logo({ className = "", size = "md" }: { className?: string; size?: "md" | "lg" }) {
  const big = size === "lg";
  return (
    <Link href="/" className={`inline-flex items-end ${big ? "gap-3" : "gap-2"} ${className}`} aria-label="nosleepinboy, accueil">
      <span className={`block shrink-0 rounded-[50%] bg-lime ${big ? "h-[63px] w-[79px]" : "h-[26px] w-[33px]"}`} />
      <span className={`font-grotesk font-semibold lowercase leading-none tracking-[0.02em] text-white ${big ? "pb-[3px] text-[17px]" : "pb-[1px] text-[14px]"}`}>
        nosleepinboy
      </span>
    </Link>
  );
}
