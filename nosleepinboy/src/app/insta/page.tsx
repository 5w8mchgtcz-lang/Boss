import Link from "next/link";
import type { Metadata } from "next";
import { Mark } from "@/components/Logo";
import { Visual } from "@/components/Visual";
import { OfferCards } from "@/components/OfferCards";
import { getSettings } from "@/lib/settings";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Nosleepinboy, le lien de l'Insta",
  description: "Lance ton business en 24 h, ou loue la PS5 pour 24 h avec 5 jeux et 2 manettes.",
};

/** Page du lien de la bio Instagram : les 2 cases, sans menu. */
export default async function InstaPage() {
  const s = await getSettings();
  const handle = s.instagram.replace(/\/+$/, "").split("/").pop() || "nosleepinboy";

  return (
    <Visual
      name="ville"
      shade="linear-gradient(180deg, rgba(7,5,13,.2) 0%, rgba(7,5,13,.75) 30%, rgba(7,5,13,.97) 52%, #07050d 100%)"
      position="center top"
      className="min-h-dvh bg-night px-4 pb-10 pt-10"
    >
      <div className="mx-auto flex max-w-[460px] flex-col gap-5">
        <header className="flex flex-col items-center gap-3 pb-2 text-center">
          {/* Emplacement de la photo de profil (avatar néon) */}
          <Mark className="h-16 w-16 drop-shadow-[0_0_24px_rgba(255,63,180,.55)]" />
          <a href={s.instagram} className="font-display text-[1.35rem] font-bold text-white hover:text-lime">
            @{handle}
          </a>
        </header>

        <OfferCards s={s} />

        <nav className="flex flex-wrap justify-center gap-x-5 gap-y-2 pt-1 text-[13px] text-muted">
          <Link href="/location" className="hover:text-white">Comment ça marche</Link>
          <Link href="/compte" className="hover:text-white">Mon espace</Link>
          <Link href="/cgl" className="hover:text-white">CGL</Link>
          <Link href="/mentions-legales" className="hover:text-white">Mentions légales</Link>
        </nav>
      </div>
    </Visual>
  );
}
