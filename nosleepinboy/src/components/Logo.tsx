import Link from "next/link";

/** Logo nosleepinboy : ovale vert + nom en minuscules (charte PROTOCOLE). */
export function Logo({ className = "", size = "md" }: { className?: string; size?: "md" | "lg" }) {
  const big = size === "lg";
  return (
    <Link href="/" className={`inline-flex items-end gap-2.5 ${className}`} aria-label="nosleepinboy, accueil">
      <span className={`block rounded-[50%] bg-lime ${big ? "h-14 w-[4.4rem]" : "h-7 w-9"}`} />
      <span className={`font-grotesk font-medium lowercase leading-none tracking-wide text-white ${big ? "text-xl" : "text-[0.95rem]"}`}>
        nosleepinboy
      </span>
    </Link>
  );
}
