import type { Metadata } from "next";
import Link from "next/link";
import { Logo } from "@/components/Logo";
import { isAdmin } from "@/lib/auth";
import { isDemo } from "@/lib/stripe";
import { adminLogout } from "./actions";

export const metadata: Metadata = { title: "Admin", robots: { index: false } };

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  const admin = await isAdmin();
  return (
    <div className="min-h-dvh bg-night">
      {admin && (
        <header className="sticky top-0 z-40 border-b border-white/5 bg-night/80 backdrop-blur-xl">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-3">
            <div className="flex items-center gap-3">
              <Logo />
              <span className="rounded-full bg-white/10 px-2.5 py-0.5 text-xs font-bold uppercase tracking-wider text-soft">Admin</span>
              {isDemo() && <span className="rounded-full bg-lime px-2.5 py-0.5 text-xs font-bold text-night">DÉMO</span>}
            </div>
            <nav className="flex flex-wrap items-center gap-1 text-sm">
              {[
                ["/admin", "Tableau de bord"],
                ["/admin/reservations", "Réservations"],
                ["/admin/calendrier", "Calendrier"],
                ["/admin/club", "Club"],
                ["/admin/reglages", "Réglages"],
                ["/admin/emails", "Emails"],
              ].map(([href, label]) => (
                <Link key={href} href={href} className="rounded-full px-3 py-1.5 text-soft hover:bg-white/10 hover:text-white">
                  {label}
                </Link>
              ))}
              <Link href="/" className="rounded-full px-3 py-1.5 text-soft hover:bg-white/10 hover:text-white">Voir le site ↗</Link>
              <form action={adminLogout}>
                <button className="rounded-full px-3 py-1.5 text-muted hover:text-white">Déconnexion</button>
              </form>
            </nav>
          </div>
        </header>
      )}
      <main className="mx-auto max-w-6xl px-5 py-8">{children}</main>
    </div>
  );
}
