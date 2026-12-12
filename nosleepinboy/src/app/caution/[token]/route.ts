import { NextResponse } from "next/server";
import { one } from "@/lib/db";
import { getStripe, isDemo } from "@/lib/stripe";
import { siteUrl } from "@/lib/settings";
import { markDepositHeldFromCheckout, type Booking } from "@/lib/bookings";

export const dynamic = "force-dynamic";

/** Lien envoyé au client quand l'empreinte automatique a échoué : il la valide lui-même via Stripe. */
export async function GET(_req: Request, { params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  const b = await one<Booking>("SELECT * FROM bookings WHERE deposit_token = ?", [token]);
  if (!b || !["confirmed", "picked_up"].includes(b.status)) {
    return NextResponse.redirect(`${siteUrl()}/caution/merci?etat=invalide`);
  }
  if (b.deposit_status === "held") return NextResponse.redirect(`${siteUrl()}/caution/merci`);
  if (isDemo() || b.demo) {
    await markDepositHeldFromCheckout(b.id, "demo");
    return NextResponse.redirect(`${siteUrl()}/caution/merci`);
  }
  const session = await getStripe().checkout.sessions.create({
    mode: "payment",
    locale: "fr",
    customer: b.stripe_customer_id ?? undefined,
    customer_email: b.stripe_customer_id ? undefined : b.email,
    line_items: [
      {
        quantity: 1,
        price_data: {
          currency: "eur",
          unit_amount: b.deposit_cents,
          product_data: {
            name: `Caution location PS5, ${b.ref}`,
            description: "Empreinte bancaire : le montant est bloqué mais NON débité, puis libéré au retour de la console.",
          },
        },
      },
    ],
    payment_intent_data: {
      capture_method: "manual",
      description: `Caution (empreinte) location PS5 ${b.ref}`,
      metadata: { booking_id: String(b.id), ref: b.ref, kind: "deposit" },
    },
    metadata: { booking_id: String(b.id), ref: b.ref, kind: "deposit" },
    success_url: `${siteUrl()}/caution/merci`,
    cancel_url: `${siteUrl()}/compte`,
  });
  return NextResponse.redirect(session.url!);
}
