import { NextResponse } from "next/server";
import { getStripe, isDemo } from "@/lib/stripe";
import { syncSubscription } from "@/lib/club-billing";
import { loginCustomer } from "@/lib/auth";
import { siteUrl } from "@/lib/settings";

export const dynamic = "force-dynamic";

/** Retour de la page de paiement Stripe : on active l'abonnement et on connecte le membre. */
export async function GET(req: Request) {
  const id = new URL(req.url).searchParams.get("session_id");
  const fail = NextResponse.redirect(`${siteUrl()}/club/rejoindre?annule=1`);
  if (!id || isDemo()) return fail;
  try {
    const session = await getStripe().checkout.sessions.retrieve(id, { expand: ["subscription"] });
    const fresh = Date.now() / 1000 - session.created < 24 * 3600;
    const customerId = Number(session.metadata?.customer_id);
    if (session.metadata?.kind !== "club" || session.status !== "complete" || !fresh || !customerId) return fail;
    if (session.subscription && typeof session.subscription !== "string") await syncSubscription(session.subscription);
    await loginCustomer(customerId);
    return NextResponse.redirect(`${siteUrl()}/club?bienvenue=1`);
  } catch (e) {
    console.error("Retour abonnement club", e);
    return fail;
  }
}
