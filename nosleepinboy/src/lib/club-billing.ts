import "server-only";
import type Stripe from "stripe";
import { all, one, run, nowIso, logEvent } from "./db";
import { getStripe, isDemo } from "./stripe";
import { getSettings, siteUrl } from "./settings";
import { createMagicLink } from "./auth";
import { sendEmail, layout, esc } from "./email";
import { euros, longDate } from "./format";
import { ACCESS_STATUSES, POINTS, award, getMember, type Member } from "./club";

const addMonth = (iso: string) => {
  const d = new Date(iso);
  d.setMonth(d.getMonth() + 1);
  return d.toISOString();
};

/** Crée la page de paiement Stripe de l'abonnement (ou renvoie vers la page de paiement simulé en démo). */
export async function startClubCheckout(customerId: number): Promise<string> {
  const m = await getMember(customerId);
  if (!m) throw new Error("Membre introuvable");
  if (isDemo()) return `/club/paiement-demo?t=${m.join_token}`;

  const s = await getSettings();
  const c = await one<{ email: string; first_name: string | null; stripe_customer_id: string | null }>(
    "SELECT email, first_name, stripe_customer_id FROM customers WHERE id = ?",
    [customerId],
  );
  if (!c) throw new Error("Client introuvable");
  const stripe = getStripe();
  let stripeCustomer = c.stripe_customer_id;
  if (!stripeCustomer) {
    const sc = await stripe.customers.create({ email: c.email, name: c.first_name ?? undefined, metadata: { customer_id: String(customerId) } });
    stripeCustomer = sc.id;
    await run("UPDATE customers SET stripe_customer_id = ? WHERE id = ?", [sc.id, customerId]);
  }
  const meta = { kind: "club", customer_id: String(customerId) };
  const session = await stripe.checkout.sessions.create({
    mode: "subscription",
    customer: stripeCustomer,
    client_reference_id: String(customerId),
    locale: "fr",
    allow_promotion_codes: true,
    line_items: [
      process.env.STRIPE_CLUB_PRICE_ID
        ? { price: process.env.STRIPE_CLUB_PRICE_ID, quantity: 1 }
        : {
            quantity: 1,
            price_data: {
              currency: "eur",
              unit_amount: s.clubPriceCents,
              recurring: { interval: "month" },
              product_data: { name: "Club Nosleepinboy, Lance ton business en 24 h" },
            },
          },
    ],
    metadata: meta,
    subscription_data: { metadata: meta },
    success_url: `${siteUrl()}/api/club/retour?session_id={CHECKOUT_SESSION_ID}`,
    cancel_url: `${siteUrl()}/club/rejoindre?annule=1`,
  });
  if (!session.url) throw new Error("Stripe n'a pas renvoyé de lien de paiement");
  return session.url;
}

/** Recopie l'état d'un abonnement Stripe sur le membre. */
export async function syncSubscription(sub: Stripe.Subscription) {
  let customerId = Number(sub.metadata?.customer_id) || 0;
  if (!customerId) {
    const r = await one<{ customer_id: number }>("SELECT customer_id FROM members WHERE stripe_subscription_id = ?", [sub.id]);
    customerId = r?.customer_id ?? 0;
  }
  const m = customerId ? await getMember(customerId) : null;
  if (!m) return;
  // Un ancien abonnement résilié ne doit pas écraser un nouvel abonnement actif.
  if (m.stripe_subscription_id && m.stripe_subscription_id !== sub.id && !ACCESS_STATUSES.includes(sub.status)) return;

  const periodEnd = Math.max(0, ...sub.items.data.map((i) => i.current_period_end ?? 0));
  await run(
    "UPDATE members SET status = ?, stripe_subscription_id = ?, current_period_end = ?, cancel_at_period_end = ? WHERE customer_id = ?",
    [
      sub.status,
      sub.id,
      periodEnd ? new Date(periodEnd * 1000).toISOString() : m.current_period_end,
      sub.cancel_at_period_end || sub.cancel_at ? 1 : 0,
      customerId,
    ],
  );
  if (m.status !== sub.status) await logEvent(null, "club_status", `${m.display_name} : ${m.status} → ${sub.status}`);
  if (ACCESS_STATUSES.includes(sub.status)) await onActivated(customerId);
}

/** Facture payée : +points du mois. */
export async function onInvoicePaid(invoice: Stripe.Invoice) {
  const subId = invoice.parent?.subscription_details?.subscription;
  const id = typeof subId === "string" ? subId : subId?.id;
  if (!id) return;
  const sub = await getStripe().subscriptions.retrieve(id);
  if (sub.metadata?.kind !== "club") return;
  await syncSubscription(sub);
  const customerId = Number(sub.metadata.customer_id);
  if (customerId) await award(customerId, POINTS.month, "month", `invoice:${invoice.id}`);
}

/** Première activation : date d'arrivée + email de bienvenue. */
async function onActivated(customerId: number) {
  const r = await run("UPDATE members SET joined_at = ? WHERE customer_id = ? AND joined_at IS NULL", [nowIso(), customerId]);
  if (!r.rowsAffected) return;
  const m = (await getMember(customerId))!;
  const c = await one<{ email: string }>("SELECT email FROM customers WHERE id = ?", [customerId]);
  await logEvent(null, "club_join", `Nouveau membre du club : ${m.display_name}`);
  if (!c) return;
  const s = await getSettings();
  await sendEmail({
    to: c.email,
    subject: "Bienvenue dans le club Nosleepinboy",
    html: layout({
      title: `Bienvenue ${m.display_name} !`,
      body: `<p>Ton abonnement est actif. Tu as maintenant accès aux formations, au fil de discussion, à l'espace Résultats et aux récompenses.</p>
<p>Par où commencer : la formation <b>« Démarrer ici »</b>, puis présente-toi dans le fil. Chaque action te rapporte des points.</p>
<p style="color:#9b90b8;font-size:13px">Abonnement de ${euros(s.clubPriceCents)} par mois, sans engagement. Tu peux le résilier à tout moment depuis ton profil.</p>`,
      cta: { label: "Entrer dans le club", url: await createMagicLink(c.email, 24 * 7) },
    }),
  });
  if (s.adminNotifyEmail) {
    await sendEmail({
      to: s.adminNotifyEmail,
      subject: `Nouveau membre du club : ${m.display_name}`,
      html: layout({ title: "Nouveau membre", body: `<p><b>${esc(m.display_name)}</b> (${esc(c.email)}) vient de rejoindre le club.</p>`, cta: { label: "Voir dans l'admin", url: `${siteUrl()}/admin/club` } }),
    });
  }
}

/** Mode démo : abonnement simulé d'un mois. */
export async function activateDemo(customerId: number) {
  const now = nowIso();
  await run(
    "UPDATE members SET status = 'active', demo = 1, current_period_end = ?, cancel_at_period_end = 0, join_token = NULL WHERE customer_id = ?",
    [addMonth(now), customerId],
  );
  await award(customerId, POINTS.month, "month", `demo-month:${customerId}:${now.slice(0, 7)}`);
  await onActivated(customerId);
}

/** Lien vers le portail Stripe (changer de carte, factures, résilier). */
export async function billingPortalUrl(customerId: number): Promise<string | null> {
  const c = await one<{ stripe_customer_id: string | null }>("SELECT stripe_customer_id FROM customers WHERE id = ?", [customerId]);
  if (!c?.stripe_customer_id) return null;
  const p = await getStripe().billingPortal.sessions.create({ customer: c.stripe_customer_id, return_url: `${siteUrl()}/club/profil`, locale: "fr" });
  return p.url;
}

/** Résilier (fin de période) ou reprendre l'abonnement. */
export async function setCancelAtPeriodEnd(m: Member, cancel: boolean) {
  if (m.demo || isDemo()) {
    await run("UPDATE members SET cancel_at_period_end = ? WHERE customer_id = ?", [cancel ? 1 : 0, m.customer_id]);
    return;
  }
  if (!m.stripe_subscription_id) return;
  const sub = await getStripe().subscriptions.update(m.stripe_subscription_id, { cancel_at_period_end: cancel });
  await syncSubscription(sub);
}

/** Tâche quotidienne : fait vivre les abonnements simulés du mode démo. */
export async function runClubTasks(): Promise<string[]> {
  const report: string[] = [];
  const now = nowIso();
  const ended = await run(
    "UPDATE members SET status = 'canceled' WHERE demo = 1 AND status = 'active' AND cancel_at_period_end = 1 AND current_period_end < ?",
    [now],
  );
  if (ended.rowsAffected) report.push(`${ended.rowsAffected} abonnement(s) démo terminé(s)`);
  const renew = await all<Member>("SELECT * FROM members WHERE demo = 1 AND status = 'active' AND cancel_at_period_end = 0 AND current_period_end < ?", [now]);
  for (const m of renew) {
    const next = addMonth(m.current_period_end!);
    await run("UPDATE members SET current_period_end = ? WHERE customer_id = ?", [next, m.customer_id]);
    await award(m.customer_id, POINTS.month, "month", `demo-month:${m.customer_id}:${m.current_period_end!.slice(0, 7)}`);
  }
  if (renew.length) report.push(`${renew.length} abonnement(s) démo renouvelé(s)`);
  return report;
}

export function renewalSentence(m: Member, priceCents: number) {
  if (!m.current_period_end) return "";
  return m.cancel_at_period_end
    ? `Résilié : ton accès reste ouvert jusqu'au ${longDate(m.current_period_end)}.`
    : `Prochain prélèvement de ${euros(priceCents)} le ${longDate(m.current_period_end)}.`;
}
