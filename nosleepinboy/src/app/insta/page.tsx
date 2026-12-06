import Link from "next/link";
import type { Metadata } from "next";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Nosleepinboy, le lien de l'Insta",
  description: "La PS5 chez toi pour 24 h, avec 5 jeux et 2 manettes. Réserve en ligne.",
};

const LIME = "#95bf47";
const WHITE = "#edf2f1";

/** Le perso du croquis : une liasse de billets dans une main, le téléphone dans l'autre. */
function BusinessScene() {
  const line = { fill: "none", stroke: LIME, strokeWidth: 3, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  return (
    <svg viewBox="0 0 360 230" className="block h-auto w-full" role="img" aria-label="Un personnage tient une liasse de billets et un téléphone">
      {/* Cheveux longs */}
      <path {...line} d="M150 96c-4-44 64-44 60 0" />
      <path {...line} d="M152 84c-12 40-6 80-12 112M208 84c12 40 6 80 12 112M160 72c-8 40-2 78-6 108M200 72c8 40 2 78 6 108" />
      {/* Visage */}
      <circle cx="180" cy="98" r="27" fill="#0a0c0c" stroke={WHITE} strokeWidth="3" />
      <path d="M165 95q6 4 12 0M183 95q6 4 12 0M170 110q10 8 20 0" fill="none" stroke={WHITE} strokeWidth="3" strokeLinecap="round" />
      {/* Corps */}
      <path d="M180 125v14" stroke={WHITE} strokeWidth="3" strokeLinecap="round" />
      <path d="M146 158q34-22 68 0l8 72H138z" fill="#1f2a14" stroke={LIME} strokeWidth="3" strokeLinejoin="round" />
      {/* Bras */}
      <path d="M152 154c-28-4-44-24-50-58" fill="none" stroke={WHITE} strokeWidth="3" strokeLinecap="round" />
      <path d="M208 154c28-4 42-22 46-52" fill="none" stroke={WHITE} strokeWidth="3" strokeLinecap="round" />
      {/* Liasse de billets */}
      <g>
        {[-22, -10, 2].map((r) => (
          <g key={r} transform={`rotate(${r} 100 96)`}>
            <rect x="66" y="58" width="68" height="34" rx="4" fill={LIME} stroke="#04120d" strokeWidth="2" />
            <circle cx="100" cy="75" r="10" fill="none" stroke="#04120d" strokeWidth="2" />
            <text x="100" y="80" textAnchor="middle" fontSize="14" fontWeight="700" fill="#04120d" fontFamily="Space Grotesk, sans-serif">€</text>
          </g>
        ))}
      </g>
      <circle cx="102" cy="96" r="7" fill="#0a0c0c" stroke={WHITE} strokeWidth="3" />
      {/* Téléphone */}
      <rect x="236" y="26" width="50" height="86" rx="9" fill="#0a0c0c" stroke={WHITE} strokeWidth="3" />
      <rect x="243" y="36" width="36" height="62" rx="4" fill="#1f2a14" />
      <path d="M252 68l7 7 13-15" fill="none" stroke={LIME} strokeWidth="3.5" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="252" y="44" width="18" height="4" rx="2" fill={LIME} opacity=".6" />
      <circle cx="254" cy="104" r="7" fill="#0a0c0c" stroke={WHITE} strokeWidth="3" />
    </svg>
  );
}

/** Console debout et manette, au trait. */
function PackScene() {
  const s = { fill: "none", stroke: WHITE, strokeWidth: 2.5, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  return (
    <svg viewBox="0 0 150 120" className="block h-auto w-full" role="img" aria-label="Une console PS5 et deux manettes">
      <path {...s} d="M18 10c-6 0-9 4-9 10v84c0 5 3 8 8 8h16V10z" />
      <path {...s} d="M45 10c6 0 9 4 9 10v84c0 5-3 8-8 8H30V10z" />
      <rect x="27" y="14" width="9" height="94" rx="3" fill="#1f2a14" stroke={LIME} strokeWidth="2.5" />
      <path {...s} d="M74 62h44c9 0 14 7 16 17l3 14c2 7-2 11-7 11-4 0-7-3-10-8l-3-5H75l-3 5c-3 5-6 8-10 8-5 0-9-4-7-11l3-14c2-10 7-17 16-17z" />
      <path d="M78 74v10M73 79h10" stroke={LIME} strokeWidth="2.5" strokeLinecap="round" />
      <circle cx="111" cy="75" r="2.3" fill={LIME} />
      <circle cx="117" cy="81" r="2.3" fill={LIME} />
      <text x="134" y="56" textAnchor="end" fontSize="15" fontWeight="700" fill={LIME} fontFamily="Space Grotesk, sans-serif">×2</text>
    </svg>
  );
}

export default async function InstaPage() {
  const s = await getSettings();
  const [first, ...rest] = s.games;
  const handle = s.instagram.replace(/\/+$/, "").split("/").pop() || "nosleepinboy";

  return (
    <main className="halo min-h-dvh px-4 pb-10 pt-8">
      <div className="mx-auto flex max-w-[440px] flex-col gap-6">
        <header className="flex flex-col items-center gap-3 text-center">
          <span aria-hidden className="block h-[50px] w-[63px] rounded-[50%] bg-lime" />
          <a href={s.instagram} className="font-grotesk text-[19px] font-semibold tracking-[0.02em] text-white hover:text-lime">
            @{handle}
          </a>
        </header>

        {/* Carte 1 : le business */}
        <a
          href={`https://ig.me/m/${handle}`}
          className="group block overflow-hidden rounded-[22px] border border-line bg-ink transition hover:border-lime-line"
        >
          <div className="relative border-b border-line px-4 pt-4">
            <BusinessScene />
            <span className="pill absolute bottom-3 right-3 px-3 py-1 text-[14px]">50 € / mois</span>
          </div>
          <div className="flex items-center justify-between gap-3 px-5 py-4">
            <p className="font-display text-[1.75rem] leading-[1.05]">
              Possède ton business <em>en&nbsp;24&nbsp;h</em>.
            </p>
            <span aria-hidden className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-lime text-xl text-on-lime transition group-hover:translate-x-0.5">→</span>
          </div>
        </a>

        {/* Carte 2 : la location */}
        <Link
          href="/reserver"
          className="group block overflow-hidden rounded-[22px] border border-line bg-ink transition hover:border-lime-line"
        >
          <div className="grid grid-cols-[1.25fr_1fr_1fr] border-b border-line">
            <div className="row-span-3 flex flex-col justify-between gap-2 border-r border-line p-3">
              <span className="font-block text-[1.35rem] leading-none text-lime">{first}</span>
              <PackScene />
            </div>
            {rest.map((g, i) => (
              <div
                key={g}
                className={`flex min-h-[64px] items-center justify-center border-line p-2 text-center font-block text-[1rem] leading-tight text-white ${i % 2 === 0 ? "border-r" : ""} border-b`}
              >
                {g}
              </div>
            ))}
            <div className="col-span-2 flex flex-col justify-center gap-1 bg-lime-deep px-3 py-2.5 font-grotesk text-[14px] leading-snug">
              <span><b className="text-lime">{euros(s.weekdayPriceCents)}</b> <span className="text-soft">en semaine</span></span>
              <span><b className="text-lime">{euros(s.weekendPriceCents)}</b> <span className="text-soft">le week-end</span></span>
              <span className="text-[12px] text-muted">les 24 h</span>
            </div>
          </div>
          <div className="flex items-center justify-between gap-3 px-5 py-4">
            <p className="font-display text-[1.75rem] leading-[1.05]">
              PS5 + {s.games.length} jeux <em>et 2 manettes</em>.
            </p>
            <span aria-hidden className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-lime text-xl text-on-lime transition group-hover:translate-x-0.5">→</span>
          </div>
        </Link>

        <Link href="/reserver" className="btn-lime block rounded-full py-4 text-center text-[17px] font-bold">
          Réserver ma PS5
        </Link>

        <nav className="flex flex-wrap justify-center gap-x-5 gap-y-2 text-[13px] text-muted">
          <Link href="/" className="hover:text-white">Comment ça marche</Link>
          <Link href="/compte" className="hover:text-white">Mon espace</Link>
          <Link href="/cgl" className="hover:text-white">CGL</Link>
          <Link href="/mentions-legales" className="hover:text-white">Mentions légales</Link>
        </nav>
      </div>
    </main>
  );
}
