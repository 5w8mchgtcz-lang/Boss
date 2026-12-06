import { NextResponse } from "next/server";
import type Stripe from "stripe";
import { getStripe } from "@/lib/stripe";
import { run, logEvent } from "@/lib/db";
import { confirmBooking, markDepositHeldFromCheckout, getBooking } from "@/lib/bookings";
import { getSettings } from "@/lib/settings";
import { adminInfo } from "@/lib/notifications";
import { syncSubscription, onInvoicePaid } from "@/lib/club-billing";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  const sig = req.headers.get("stripe-signature");
  const secret = process.env.STRIPE_WEBHOOK_SECRET;
  if (!sig || !secret) return NextResponse.json({ error: "non configuré" }, { status: 400 });
  let event: Stripe.Event;
  try {
    event = getStripe().webhooks.constructEvent(await req.text(), sig, secret);
  } catch {
    return NextResponse.json({ error: "signature invalide" }, { status: 400 });
  }

  try {
    switch (event.type) {
      case "checkout.session.completed":
      case "checkout.session.async_payment_succeeded": {
        const session = event.data.object as Stripe.Checkout.Session;
        if (session.metadata?.kind === "club") {
          const subId = typeof session.subscription === "string" ? session.subscription : session.subscription?.id;
          if (subId) await syncSubscription(await getStripe().subscriptions.retrieve(subId));
          break;
        }
        const bookingId = Number(session.metadata?.booking_id);
        if (!bookingId || (session.payment_status !== "paid" && session.metadata?.kind === "rental")) break;
        const piId = typeof session.payment_intent === "string" ? session.payment_intent : session.payment_intent?.id;
        if (!piId) break;
        if (session.metadata?.kind === "deposit") {
          await markDepositHeldFromCheckout(bookingId, piId);
        } else {
          const pi = await getStripe().paymentIntents.retrieve(piId);
          await confirmBooking(bookingId, {
            paymentIntentId: pi.id,
            paymentMethodId: typeof pi.payment_method === "string" ? pi.payment_method : (pi.payment_method?.id ?? null),
            stripeCustomerId: typeof session.customer === "string" ? session.customer : null,
          });
        }
        break;
      }
      case "checkout.session.expired": {
        const session = event.data.object as Stripe.Checkout.Session;
        if (session.metadata?.kind === "rental") {
          await run("UPDATE bookings SET status = 'expired' WHERE id = ? AND status = 'pending'", [Number(session.metadata.booking_id)]);
        }
        break;
      }
      case "customer.subscription.created":
      case "customer.subscription.updated":
      case "customer.subscription.deleted": {
        const sub = event.data.object as Stripe.Subscription;
        if (sub.metadata?.kind === "club") await syncSubscription(sub);
        break;
      }
      case "invoice.paid": {
        await onInvoicePaid(event.data.object as Stripe.Invoice);
        break;
      }
      case "payment_intent.canceled": {
        // Une empreinte de caution expirée (≈7 jours) est annulée automatiquement par la banque.
        const pi = event.data.object as Stripe.PaymentIntent;
        if (pi.metadata?.kind !== "deposit") break;
        const id = Number(pi.metadata.booking_id);
        const r = await run("UPDATE bookings SET deposit_status = 'expired' WHERE id = ? AND deposit_status = 'held' AND deposit_pi_id = ?", [id, pi.id]);
        if (r.rowsAffected) {
          await logEvent(id, "deposit_expired", "L'empreinte de caution a expiré côté banque.");
          const b = await getBooking(id);
          if (b) await adminInfo(b, await getSettings(), `Caution expirée, ${b.ref}`, "L'empreinte de caution a expiré. Tu peux en reposer une depuis l'admin si la console n'est pas encore rendue.");
        }
        break;
      }
    }
  } catch (e) {
    console.error("Webhook Stripe", e);
    return NextResponse.json({ error: "erreur" }, { status: 500 });
  }
  return NextResponse.json({ received: true });
}
