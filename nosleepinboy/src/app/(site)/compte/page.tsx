import type { Metadata } from "next";
import Link from "next/link";
import { currentCustomer } from "@/lib/auth";
import { all } from "@/lib/db";
import { getSettings } from "@/lib/settings";
import { refundPolicy } from "@/lib/rental";
import { euros, longDateTime, STATUS_LABELS, DEPOSIT_LABELS } from "@/lib/format";
import type { Booking } from "@/lib/bookings";
import { LoginForm } from "./LoginForm";
import { cancelMyBooking, logout } from "./actions";
import { ConfirmButton } from "@/components/ConfirmButton";
import { getMember, hasAccess } from "@/lib/club";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mon espace" };

export default async function Compte({ searchParams }: { searchParams: Promise<{ erreur?: string; annulee?: string }> }) {
  const sp = await searchParams;
  const me = await currentCustomer();

  if (!me) {
    return (
      <div className="mx-auto max-w-md px-5 py-20">
        <div className="card rounded-[2rem] p-8">
          <h1 className="font-display text-4xl">Mon espace</h1>
          <p className="mt-2 text-sm text-soft">
            Ton compte est créé à ta première réservation ou à ton inscription au club. Pas de mot de passe : on t'envoie un lien de connexion par email.
          </p>
          {sp.erreur === "lien" && (
            <p className="mt-4 rounded-xl border border-danger/50 bg-danger/10 px-3 py-2 text-sm text-danger">
              Ce lien est expiré ou déjà utilisé. Demandes-en un nouveau.
            </p>
          )}
          <LoginForm />
        </div>
      </div>
    );
  }

  const s = await getSettings();
  const member = await getMember(me.id);
  const bookings = await all<Booking>(
    "SELECT * FROM bookings WHERE customer_id = ? AND status NOT IN ('pending','expired') ORDER BY start_at DESC",
    [me.id],
  );

  return (
    <div className="mx-auto max-w-3xl px-5 py-14">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">[ Mon espace ]</p>
          <h1 className="font-display mt-1 text-5xl">Salut {me.first_name ?? ""} 👋</h1>
          <p className="text-sm text-soft">{me.email}</p>
        </div>
        <div className="flex gap-3">
          <Link href="/reserver" className="btn-lime rounded-full px-5 py-2.5 text-sm font-bold">Nouvelle réservation</Link>
          <form action={logout}><button className="card rounded-full px-5 py-2.5 text-sm">Déconnexion</button></form>
        </div>
      </div>

      {member && (
        <Link href={hasAccess(member) ? "/club" : "/club/rejoindre"} className="card mt-6 flex items-center justify-between gap-4 rounded-[1.75rem] p-5 hover:border-lime-line">
          <span>
            <span className="font-display block text-xl">Le club</span>
            <span className="text-sm text-soft">{hasAccess(member) ? "Formations, fil, récompenses" : member.status === "pending" ? "Finalise ton inscription au club" : "Ton abonnement est terminé : rejoins à nouveau le club"}</span>
          </span>
          <span className="text-2xl text-lime">→</span>
        </Link>
      )}

      {sp.annulee && (
        <p className="mt-6 rounded-2xl border border-lime/30 bg-lime/10 px-5 py-3 text-sm text-lime">
          Réservation {sp.annulee} annulée. Le remboursement éventuel arrive sous 5 à 10 jours sur ta carte.
        </p>
      )}

      <div className="mt-8 space-y-4">
        {bookings.length === 0 && <p className="text-soft">Aucune réservation pour l'instant.</p>}
        {bookings.map((b) => {
          const policy = refundPolicy(b.start_at, b.price_cents, s);
          return (
            <article key={b.id} className="card rounded-[1.75rem] p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-bold">{b.ref}</p>
                <span className="rounded-full bg-white/10 px-3 py-1 text-xs font-semibold">{STATUS_LABELS[b.status] ?? b.status}</span>
              </div>
              <dl className="mt-4 grid gap-2 text-sm sm:grid-cols-2">
                <div><dt className="text-muted">Retrait</dt><dd className="font-semibold">{longDateTime(b.start_at)}</dd></div>
                <div><dt className="text-muted">Retour</dt><dd className="font-semibold">{longDateTime(b.end_at)}</dd></div>
                <div><dt className="text-muted">Point de retrait</dt><dd className="font-semibold">{b.pickup_point_label}</dd></div>
                <div><dt className="text-muted">Payé</dt><dd className="font-semibold">{euros(b.price_cents)}{b.refunded_cents > 0 && `, remboursé ${euros(b.refunded_cents)}`}</dd></div>
                <div><dt className="text-muted">Caution</dt><dd className="font-semibold">{DEPOSIT_LABELS[b.deposit_status]}</dd></div>
              </dl>
              <div className="mt-5 flex flex-wrap gap-3 text-sm">
                {b.invoice_number && <a href={`/facture/${b.ref}`} className="rounded-full bg-white/10 px-4 py-2 hover:bg-white/15">📄 Facture</a>}
                {b.credit_note_number && <a href={`/facture/${b.ref}?type=avoir`} className="rounded-full bg-white/10 px-4 py-2 hover:bg-white/15">📄 Avoir</a>}
                {b.deposit_status === "action_required" && b.deposit_token && (
                  <a href={`/caution/${b.deposit_token}`} className="btn-lime rounded-full px-4 py-2 font-bold">Valider ma caution</a>
                )}
                {b.status === "confirmed" && (
                  <form action={cancelMyBooking}>
                    <input type="hidden" name="ref" value={b.ref} />
                    <ConfirmButton
                      className="rounded-full border border-danger/50 px-4 py-2 text-danger hover:bg-danger/10"
                      message={`Annuler la réservation ${b.ref} ? Remboursement : ${euros(policy.cents)} (${policy.percent} %).`}
                    >
                      Annuler ({policy.percent > 0 ? `remboursé ${euros(policy.cents)}` : "non remboursable"})
                    </ConfirmButton>
                  </form>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
