import Link from "next/link";
import { Visual } from "@/components/Visual";
import { euros, dayRange, weekdayList } from "@/lib/format";
import type { Settings } from "@/lib/settings";

const Arrow = () => (
  <span aria-hidden className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-lime text-xl text-on-lime shadow-[0_0_24px_rgba(51,240,255,.45)] transition group-hover:translate-x-0.5">
    →
  </span>
);

/**
 * Les 2 cases : en haut le business en 24 h (abonnement mensuel),
 * un « ou » au milieu, puis la location de la PS5.
 */
export function OfferCards({ s }: { s: Settings }) {
  return (
    <div className="flex flex-col gap-5">
      {/* Case 1 : le business */}
      <Link href="/club" className="group block overflow-hidden rounded-[26px] border border-line bg-ink transition hover:border-lime-line">
        <Visual
          name="business"
          label="Nosleepinboy, une liasse de billets dans une main et le téléphone dans l'autre"
          position="center 30%"
          shade="linear-gradient(180deg, rgba(7,5,13,0) 50%, rgba(7,5,13,.9) 100%)"
          className="relative aspect-[4/3.4] sm:aspect-[16/10]"
        >
          <span className="absolute right-3 top-3 rounded-full bg-black/60 px-3.5 py-1.5 font-grotesk text-[15px] font-bold text-white backdrop-blur">
            {euros(s.clubPriceCents)} <span className="font-medium text-soft">/ mois</span>
          </span>
          <p className="font-display absolute bottom-4 left-5 right-5 text-[1.6rem] leading-[1.08] sm:text-[2.1rem]">
            Lance ton business <em>en&nbsp;24&nbsp;h.</em>
          </p>
        </Visual>
        <div className="flex items-center justify-between gap-3 px-5 py-4">
          <p className="text-[0.98rem] leading-snug text-soft">
            <b className="text-white">Arrête de regarder les autres réussir.</b> Rejoins ceux qui passent à l'action : formations, entraide, résultats, récompenses. {euros(s.clubPriceCents)} / mois, sans engagement.
          </p>
          <Arrow />
        </div>
      </Link>

      {/* Séparateur entre les deux offres */}
      <div className="flex items-center gap-4" aria-hidden>
        <span className="h-px flex-1 bg-gradient-to-r from-transparent to-white/25" />
        <span className="font-display text-[1.5rem] text-white">ou</span>
        <span className="h-px flex-1 bg-gradient-to-l from-transparent to-white/25" />
      </div>

      {/* Case 2 : la location */}
      <Link href="/reserver" className="group block overflow-hidden rounded-[26px] border border-line bg-ink transition hover:border-lime-line">
        <Visual
          name="console"
          label="La PS5 et ses deux manettes devant une ville néon"
          position="60% center"
          shade="linear-gradient(180deg, rgba(7,5,13,0) 40%, rgba(7,5,13,.92) 100%)"
          className="relative aspect-[16/11] sm:aspect-[16/9]"
        >
          <div className="absolute inset-x-4 bottom-4">
            <p className="font-display text-[1.6rem] leading-[1.08] sm:text-[2.1rem]">
              Loue la PS5 <em>pour 24&nbsp;h.</em>
            </p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {s.games.map((g) => (
                <span key={g} className="rounded-full bg-black/60 px-2.5 py-1 font-grotesk text-[12.5px] font-semibold text-white backdrop-blur">
                  {g}
                </span>
              ))}
            </div>
          </div>
        </Visual>
        <p className="border-t border-line px-5 pt-4 text-[0.98rem] leading-snug text-soft">
          <b className="text-white">Ce soir, c'est toi qui fais la loi.</b> {s.packItems.join(", ")} et {s.games.length} jeux prêts à lancer.
        </p>
        <div className="flex items-center justify-between gap-3 px-5 pb-4 pt-3">
          <div className="flex gap-6 font-grotesk">
            <p>
              <span className="text-[1.35rem] font-bold text-white">{euros(s.weekdayPriceCents)}</span>
              <span className="block text-[13px] text-muted">{dayRange(weekdayList(s.weekendDays))}</span>
            </p>
            <p>
              <span className="text-[1.35rem] font-bold text-lime">{euros(s.weekendPriceCents)}</span>
              <span className="block text-[13px] text-muted">{dayRange(s.weekendDays)}</span>
            </p>
          </div>
          <Arrow />
        </div>
      </Link>
    </div>
  );
}
