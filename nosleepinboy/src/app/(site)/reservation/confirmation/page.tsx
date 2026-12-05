import Link from "next/link";
import { notFound } from "next/navigation";
import { getBookingByRef, confirmBooking } from "@/lib/bookings";
import { getStripe, isDemo } from "@/lib/stripe";
import { euros, longDateTime, DEPOSIT_LABELS } from "@/lib/format";
import type Stripe from "stripe";

export const dynamic = "force-dynamic";

export default async function Confirmation({ searchParams }: { searchParams: Promise<{ ref?: string; session_id?: string }> }) {
  const { ref, session_id } = await searchParams;
  if (!ref) notFound();
  let b = await getBookingByRef(ref);
  if (!b) notFound();

  // Filet de sécurité si le webhook Stripe n'est pas encore arrivé.
  if (b.status === "pending" && session_id && !isDemo() && b.checkout_session_id === session_id) {
    const session = await getStripe().checkout.sessions.retrieve(session_id, { expand: ["payment_intent"] });
    if (session.payment_status === "paid") {
      const pi = session.payment_intent as Stripe.PaymentIntent | null;
      b =
        (await confirmBooking(b.id, {
          paymentIntentId: pi?.id ?? null,
          paymentMethodId: typeof pi?.payment_method === "string" ? pi.payment_method : (pi?.payment_method?.id ?? null),
          stripeCustomerId: typeof session.customer === "string" ? session.customer : null,
        })) ?? b;
    }
  }

  const ok = ["confirmed", "picked_up", "returned"].includes(b.status);
  return (
    <div className="relative overflow-hidden">
      <div className="sky absolute inset-0 -z-10 opacity-70" />
      <div className="mx-auto max-w-xl px-5 py-20 text-center">
        {ok ? (
          <>
            <div className="mx-auto grid h-20 w-20 place-items-center rounded-full bg-gradient-to-br from-pink to-orange text-4xl shadow-[0_0_60px_rgba(255,46,136,.7)]">🎮</div>
            <h1 className="font-display mt-6 text-6xl">C'est réservé !</h1>
            <p className="mt-3 text-soft">
              Merci {b.first_name}. Un email de confirmation avec ta facture vient de partir à <b className="text-white">{b.email}</b>.
            </p>
            <div className="glass mt-8 rounded-[1.75rem] p-6 text-left text-sm">
              <dl className="space-y-3">
                <div className="flex justify-between gap-4"><dt className="text-muted">Référence</dt><dd className="font-bold">{b.ref}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Retrait</dt><dd className="text-right font-semibold">{longDateTime(b.start_at)}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Retour</dt><dd className="text-right font-semibold">{longDateTime(b.end_at)}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Point de retrait</dt><dd className="text-right font-semibold">{b.pickup_point_label}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Payé</dt><dd className="font-semibold">{euros(b.price_cents)}</dd></div>
                <div className="flex justify-between gap-4"><dt className="text-muted">Caution {euros(b.deposit_cents)}</dt><dd className="text-right font-semibold">{DEPOSIT_LABELS[b.deposit_status]}</dd></div>
              </dl>
            </div>
            <p className="mt-6 text-sm text-soft">
              Ton espace client est créé : utilise le lien reçu par email pour suivre ta réservation, télécharger ta facture ou annuler.
            </p>
            <Link href="/" className="btn-sunset mt-8 inline-block rounded-full px-8 py-3 font-bold">Retour à l'accueil</Link>
          </>
        ) : b.status === "pending" ? (
          <>
            <h1 className="font-display text-5xl">Paiement en cours…</h1>
            <p className="mt-3 text-soft">On attend la confirmation de ta banque. Rafraîchis la page dans quelques secondes.</p>
          </>
        ) : (
          <>
            <h1 className="font-display text-5xl">Réservation non finalisée</h1>
            <p className="mt-3 text-soft">Statut : {b.status}. Si tu as été débité, contacte-nous avec la référence {b.ref}.</p>
            <Link href="/reserver" className="btn-sunset mt-8 inline-block rounded-full px-8 py-3 font-bold">Choisir un créneau</Link>
          </>
        )}
      </div>
    </div>
  );
}
