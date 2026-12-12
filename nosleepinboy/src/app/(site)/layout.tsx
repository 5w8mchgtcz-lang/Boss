import Link from "next/link";
import { Logo } from "@/components/Logo";
import { getSettings } from "@/lib/settings";
import { isDemo } from "@/lib/stripe";
import { EmailPopup } from "@/components/EmailPopup";

export default async function SiteLayout({ children }: { children: React.ReactNode }) {
  const s = await getSettings();
  return (
    <div className="flex min-h-dvh flex-col">
      {isDemo() && (
        <div className="bg-lime px-4 py-1.5 text-center text-xs font-semibold text-night">
          Mode démo : les paiements sont simulés, aucune carte n'est débitée.
        </div>
      )}
      <header className="sticky top-0 z-40 border-b border-white/5 bg-night/70 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
          <Logo />
          <nav className="hidden items-center gap-7 text-sm font-medium text-soft md:flex">
            <Link href="/club" className="hover:text-white">Le club</Link>
            <Link href="/location#pack" className="hover:text-white">Le pack</Link>
            <Link href="/location#tarifs" className="hover:text-white">Tarifs</Link>
            <Link href="/location#comment" className="hover:text-white">Comment ça marche</Link>
            <Link href="/location#faq" className="hover:text-white">FAQ</Link>
            <Link href="/compte" className="hover:text-white">Mon espace</Link>
          </nav>
          <div className="flex items-center gap-3">
            <Link href="/compte" className="hidden whitespace-nowrap text-sm font-medium text-soft hover:text-white sm:inline md:hidden">Mon espace</Link>
            <Link href="/reserver" className="btn-lime rounded-full px-5 py-2.5 text-sm font-bold">Réserver</Link>
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>
      <EmailPopup />

      <footer className="border-t border-white/5 bg-night-2">
        <div className="mx-auto grid max-w-6xl gap-10 px-5 py-12 md:grid-cols-3">
          <div>
            <Logo />
            <p className="mt-4 max-w-xs text-sm text-muted">{s.tagline}</p>
          </div>
          <div className="text-sm">
            <p className="mb-3 font-semibold text-white">Infos</p>
            <ul className="space-y-2 text-muted">
              <li><Link href="/club" className="hover:text-white">Le club : lance ton business</Link></li>
              <li><Link href="/reserver" className="hover:text-white">Réserver une PS5</Link></li>
              <li><Link href="/compte" className="hover:text-white">Mon espace / mes factures</Link></li>
              <li><Link href="/location#faq" className="hover:text-white">Questions fréquentes</Link></li>
              {s.contactEmail && <li><a href={`mailto:${s.contactEmail}`} className="hover:text-white">{s.contactEmail}</a></li>}
            </ul>
          </div>
          <div className="text-sm">
            <p className="mb-3 font-semibold text-white">Légal</p>
            <ul className="space-y-2 text-muted">
              <li><Link href="/cgl" className="hover:text-white">Conditions générales de location</Link></li>
              <li><Link href="/cgv-club" className="hover:text-white">Conditions de l'abonnement au club</Link></li>
              <li><Link href="/mentions-legales" className="hover:text-white">Mentions légales</Link></li>
              <li><Link href="/confidentialite" className="hover:text-white">Confidentialité &amp; données</Link></li>
            </ul>
            <div className="mt-5 flex gap-4 text-muted">
              {s.instagram && <a href={s.instagram} className="hover:text-white" target="_blank" rel="noreferrer">Instagram</a>}
              {s.tiktok && <a href={s.tiktok} className="hover:text-white" target="_blank" rel="noreferrer">TikTok</a>}
            </div>
          </div>
        </div>
        <p className="mx-auto max-w-6xl px-5 pb-8 text-xs text-muted/70">
          © {new Date().getFullYear()} {s.businessName}. « PS5 » et « PlayStation » sont des marques de Sony Interactive Entertainment.
          Les jeux cités appartiennent à leurs éditeurs respectifs. {s.businessName} est un service indépendant, non affilié à ces sociétés.
        </p>
      </footer>
    </div>
  );
}
