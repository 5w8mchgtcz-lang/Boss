import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { Avatar } from "@/components/Logo";
import { OfferCards } from "@/components/OfferCards";

export const dynamic = "force-dynamic";

/** Accueil : les 2 cases, le business en haut, la location juste en dessous. */
export default async function Home() {
  const s = await getSettings();
  return (
    <section className="halo">
      <div className="mx-auto max-w-[620px] px-4 pb-16 pt-10 sm:pt-14">
        <header className="mb-8 flex flex-col items-center gap-3 text-center">
          <Avatar className="h-24 w-24" />
          <h1 className="font-display text-[1.9rem] sm:text-[2.4rem]">nosleepinboy</h1>
          <p className="font-display max-w-[30ch] text-[1.35rem] leading-[1.15] sm:text-[1.6rem]">
            Pendant qu'ils dorment, <em>toi tu construis.</em>
          </p>
          {s.instagram && (
            <a href={s.instagram} target="_blank" rel="noreferrer" className="font-grotesk text-[1rem] text-soft hover:text-lime">
              @nosleepinboy sur Instagram
            </a>
          )}
        </header>
        <OfferCards s={s} />
        <p className="mt-8 text-center text-[0.95rem] text-muted">
          Caution, retrait, annulation :{" "}
          <Link href="/location" className="font-semibold text-white underline decoration-pink underline-offset-4 hover:text-lime">
            comment marche la location
          </Link>
          .
        </p>
      </div>
    </section>
  );
}
