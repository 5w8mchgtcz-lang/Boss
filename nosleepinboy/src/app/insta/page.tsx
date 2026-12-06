import Link from "next/link";
import type { Metadata } from "next";
import { Mark } from "@/components/Logo";
import { Visual } from "@/components/Visual";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Nosleepinboy, le lien de l'Insta",
  description: "La PS5 chez toi pour 24 h, avec 5 jeux et 2 manettes. Réserve en ligne.",
};

const Arrow = () => (
  <span aria-hidden className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-lime text-xl text-on-lime shadow-[0_0_24px_rgba(51,240,255,.45)] transition group-hover:translate-x-0.5">
    →
  </span>
);

export default async function InstaPage() {
  const s = await getSettings();
  const handle = s.instagram.replace(/\/+$/, "").split("/").pop() || "nosleepinboy";

  return (
    <Visual
      name="ville"
      shade="linear-gradient(180deg, rgba(7,5,13,.2) 0%, rgba(7,5,13,.75) 32%, rgba(7,5,13,.97) 55%, #07050d 100%)"
      position="center top"
      className="min-h-dvh bg-night px-4 pb-10 pt-10"
    >
      <div className="mx-auto flex max-w-[440px] flex-col gap-5">
        <header className="flex flex-col items-center gap-3 pb-2 text-center">
          <Mark className="h-16 w-16 drop-shadow-[0_0_24px_rgba(255,63,180,.55)]" />
          <a href={s.instagram} className="font-display text-[1.35rem] font-bold tracking-[-0.03em] text-white hover:text-lime">
            @{handle}
          </a>
          <p className="text-[0.95rem] text-soft">Location de PS5 · 24 h · dès {euros(Math.min(s.weekdayPriceCents, s.weekendPriceCents))}</p>
        </header>

        {/* Carte 1 : le business */}
        <a href={`https://ig.me/m/${handle}`} className="group block overflow-hidden rounded-[24px] border border-line bg-ink transition hover:border-lime-line">
          <Visual
            name="business"
            label="Une personne tient une liasse de billets et un téléphone, dans une rue néon"
            position="center 30%"
            shade="linear-gradient(180deg, rgba(7,5,13,0) 55%, rgba(7,5,13,.85) 100%)"
            className="relative aspect-[4/3.4]"
          >
            <span className="pill absolute right-3 top-3 px-3 py-1 text-[14px] font-semibold">50 € / mois</span>
          </Visual>
          <div className="flex items-center justify-between gap-3 px-5 py-4">
            <p className="font-display text-[1.3rem] leading-[1.1]">
              Possède ton business <em>en&nbsp;24&nbsp;h.</em>
            </p>
            <Arrow />
          </div>
        </a>

        {/* Carte 2 : la location */}
        <Link href="/reserver" className="group block overflow-hidden rounded-[24px] border border-line bg-ink transition hover:border-lime-line">
          <Visual
            name="console"
            label="Une console et deux manettes devant une ville néon"
            position="60% center"
            shade="linear-gradient(180deg, rgba(7,5,13,0) 45%, rgba(7,5,13,.9) 100%)"
            className="relative aspect-[16/10]"
          >
            <div className="absolute inset-x-3 bottom-3 flex flex-wrap gap-1.5">
              {s.games.map((g) => (
                <span key={g} className="rounded-full bg-black/55 px-2.5 py-1 font-grotesk text-[12px] font-semibold text-white backdrop-blur">
                  {g}
                </span>
              ))}
            </div>
          </Visual>
          <div className="grid grid-cols-2 border-y border-line font-grotesk">
            <div className="border-r border-line px-4 py-3">
              <p className="text-[1.35rem] font-bold text-white">{euros(s.weekdayPriceCents)}</p>
              <p className="text-[13px] text-muted">en semaine, les 24 h</p>
            </div>
            <div className="px-4 py-3">
              <p className="text-[1.35rem] font-bold text-lime">{euros(s.weekendPriceCents)}</p>
              <p className="text-[13px] text-muted">le week-end, les 24 h</p>
            </div>
          </div>
          <div className="flex items-center justify-between gap-3 px-5 py-4">
            <p className="font-display text-[1.3rem] leading-[1.1]">
              PS5 + {s.games.length} jeux <em>et 2&nbsp;manettes.</em>
            </p>
            <Arrow />
          </div>
        </Link>

        <Link href="/reserver" className="btn-lime block rounded-full py-4 text-center text-[17px] font-bold">
          Réserver ma PS5
        </Link>

        <nav className="flex flex-wrap justify-center gap-x-5 gap-y-2 pt-1 text-[13px] text-muted">
          <Link href="/" className="hover:text-white">Comment ça marche</Link>
          <Link href="/compte" className="hover:text-white">Mon espace</Link>
          <Link href="/cgl" className="hover:text-white">CGL</Link>
          <Link href="/mentions-legales" className="hover:text-white">Mentions légales</Link>
        </nav>
      </div>
    </Visual>
  );
}
