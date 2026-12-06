import "server-only";
import { randomBytes } from "node:crypto";
import { all, one, run, tx, nextCounter, logEvent, nowIso } from "./db";
import { getSettings, getPickupPoints, siteUrl, type Settings } from "./settings";
import { checkAvailability, refundPolicy } from "./rental";
import { getStripe, isDemo } from "./stripe";
import { randomToken } from "./auth";
import * as notify from "./notifications";
import { runClubTasks } from "./club-billing";

export type Booking = {
  id: number;
  ref: string;
  customer_id: number;
  pickup_point_id: number | null;
  pickup_point_label: string | null;
  start_at: string;
  end_at: string;
  days: number;
  price_cents: number;
  status: string;
  hold_expires_at: string | null;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  address: string;
  birth_date: string;
  is_minor: number;
  guardian_name: string | null;
  guardian_phone: string | null;
  guardian_email: string | null;
  checkout_session_id: string | null;
  payment_intent_id: string | null;
  payment_method_id: string | null;
  stripe_customer_id: string | null;
  paid_at: string | null;
  deposit_cents: number;
  deposit_status: string;
  deposit_pi_id: string | null;
  deposit_held_at: string | null;
  deposit_captured_cents: number;
  deposit_token: string | null;
  refunded_cents: number;
  cancelled_at: string | null;
  cancel_reason: string | null;
  picked_up_at: string | null;
  returned_at: string | null;
  reminder_sent_at: string | null;
  invoice_number: string | null;
  credit_note_number: string | null;
  admin_notes: string;
  demo: number;
  created_at: string;
};

export const getBooking = (id: number) => one<Booking>("SELECT * FROM bookings WHERE id = ?", [id]);
export const getBookingByRef = (ref: string) => one<Booking>("SELECT * FROM bookings WHERE ref = ?", [ref]);

const HOLD_MINUTES = 35;

function newRef() {
  const alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
  const bytes = randomBytes(6);
  return "NSB-" + Array.from(bytes, (b) => alphabet[b % alphabet.length]).join("");
}

export type NewBookingInput = {
  email: string;
  firstName: string;
  lastName: string;
  phone: string;
  address: string;
  birthDate: string;
  isMinor: boolean;
  guardianName?: string;
  guardianPhone?: string;
  guardianEmail?: string;
  pickupPointId: number;
  startIso: string;
  days: number;
  idDoc: { mime: string; filename: string; data: Buffer };
};

/** Crée la réservation « en attente de paiement » : le créneau est bloqué 35 min le temps de payer. */
export async function createPendingBooking(input: NewBookingInput) {
  const s = await getSettings();
  const points = await getPickupPoints();
  const point = points.find((p) => p.id === input.pickupPointId);
  if (!point) return { ok: false as const, error: "Point de retrait invalide." };

  const email = input.email.trim().toLowerCase();
  const now = nowIso();

  // Si le même client recommence (retour arrière depuis le paiement), on libère ses anciennes tentatives.
  await run(
    "UPDATE bookings SET status = 'expired' WHERE email = ? AND status = 'pending'",
    [email],
  );

  const avail = await checkAvailability(input.startIso, input.days, s);
  if (!avail.ok) return { ok: false as const, error: avail.reason };

  const ref = newRef();
  const booking = await tx(async (t) => {
    // Re-vérification dans la transaction pour éviter une double réservation.
    const clash = await t.execute({
      sql: `SELECT COUNT(*) AS n FROM bookings
            WHERE (status IN ('confirmed','picked_up') OR (status = 'pending' AND hold_expires_at > ?))
              AND start_at < ? AND end_at > ?`,
      args: [
        now,
        new Date(avail.end.toMillis() + s.bufferHours * 3600_000).toISOString(),
        new Date(avail.start.toMillis() - s.bufferHours * 3600_000).toISOString(),
      ],
    });
    if (Number(clash.rows[0].n) >= Math.max(1, s.units)) throw new Error("SLOT_TAKEN");

    const existing = await t.execute({ sql: "SELECT id FROM customers WHERE email = ?", args: [email] });
    let customerId: number;
    if (existing.rows.length) {
      customerId = Number(existing.rows[0].id);
      await t.execute({
        sql: `UPDATE customers SET first_name = ?, last_name = ?, phone = ?, address = ?, birth_date = ? WHERE id = ?`,
        args: [input.firstName, input.lastName, input.phone, input.address, input.birthDate, customerId],
      });
    } else {
      const r = await t.execute({
        sql: `INSERT INTO customers (email, first_name, last_name, phone, address, birth_date, created_at)
              VALUES (?, ?, ?, ?, ?, ?, ?)`,
        args: [email, input.firstName, input.lastName, input.phone, input.address, input.birthDate, now],
      });
      customerId = Number(r.lastInsertRowid);
    }

    const r = await t.execute({
      sql: `INSERT INTO bookings (ref, customer_id, pickup_point_id, pickup_point_label, start_at, end_at, days, price_cents,
              status, hold_expires_at, email, first_name, last_name, phone, address, birth_date,
              is_minor, guardian_name, guardian_phone, guardian_email, deposit_cents, demo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      args: [
        ref,
        customerId,
        point.id,
        `${point.name}, ${point.address}`,
        avail.start.toUTC().toISO()!,
        avail.end.toUTC().toISO()!,
        input.days,
        avail.priceCents,
        new Date(Date.now() + HOLD_MINUTES * 60_000).toISOString(),
        email,
        input.firstName,
        input.lastName,
        input.phone,
        input.address,
        input.birthDate,
        input.isMinor ? 1 : 0,
        input.guardianName ?? null,
        input.guardianPhone ?? null,
        input.guardianEmail ?? null,
        s.depositCents,
        isDemo() ? 1 : 0,
        now,
      ],
    });
    const bookingId = Number(r.lastInsertRowid);
    await t.execute({
      sql: "INSERT INTO id_documents (booking_id, mime, filename, data, uploaded_at) VALUES (?, ?, ?, ?, ?)",
      args: [bookingId, input.idDoc.mime, input.idDoc.filename, input.idDoc.data, now],
    });
    return { id: bookingId, customerId };
  }).catch((e) => {
    if (e instanceof Error && e.message === "SLOT_TAKEN") return null;
    throw e;
  });

  if (!booking) return { ok: false as const, error: "Ce créneau vient d'être réservé. Choisis-en un autre." };
  await logEvent(booking.id, "created", "Réservation créée, en attente de paiement.");
  const b = (await getBooking(booking.id))!;

  if (isDemo()) {
    return { ok: true as const, ref, redirect: `/paiement-demo/${ref}` };
  }

  // ─── Paiement Stripe Checkout ───
  const stripe = getStripe();
  const cust = await one<{ stripe_customer_id: string | null }>("SELECT stripe_customer_id FROM customers WHERE id = ?", [
    booking.customerId,
  ]);
  let stripeCustomerId = cust?.stripe_customer_id ?? null;
  if (!stripeCustomerId) {
    const c = await stripe.customers.create({
      email,
      name: `${input.firstName} ${input.lastName}`,
      phone: input.phone,
      metadata: { customer_id: String(booking.customerId) },
    });
    stripeCustomerId = c.id;
    await run("UPDATE customers SET stripe_customer_id = ? WHERE id = ?", [c.id, booking.customerId]);
  }

  const { longDateTime } = await import("./format");
  const session = await stripe.checkout.sessions.create({
    mode: "payment",
    customer: stripeCustomerId,
    locale: "fr",
    line_items: [
      {
        quantity: 1,
        price_data: {
          currency: "eur",
          unit_amount: b.price_cents,
          product_data: {
            name: `Location PS5, ${b.days} × 24 h`,
            description: `Retrait le ${longDateTime(b.start_at)}, retour le ${longDateTime(b.end_at)}. Réf. ${ref}`,
          },
        },
      },
    ],
    payment_intent_data: {
      // carte enregistrée pour pouvoir poser l'empreinte de caution avant le retrait
      setup_future_usage: "off_session",
      description: `Location PS5 ${ref}`,
      metadata: { booking_id: String(b.id), ref, kind: "rental" },
    },
    metadata: { booking_id: String(b.id), ref, kind: "rental" },
    custom_text: {
      submit: {
        message: `En payant, tu acceptes les CGL et autorises ${s.businessName} à bloquer une caution de ${(s.depositCents / 100).toFixed(0)} € sur cette carte avant le retrait (empreinte, non débitée sauf dommage, perte ou retard).`,
      },
    },
    expires_at: Math.floor(Date.now() / 1000) + 31 * 60,
    success_url: `${siteUrl()}/reservation/confirmation?ref=${ref}&session_id={CHECKOUT_SESSION_ID}`,
    cancel_url: `${siteUrl()}/api/reservations/abandon?ref=${ref}`,
  });
  await run("UPDATE bookings SET checkout_session_id = ?, stripe_customer_id = ? WHERE id = ?", [
    session.id,
    stripeCustomerId,
    b.id,
  ]);
  return { ok: true as const, ref, redirect: session.url! };
}

/** Passe la réservation en « confirmée » après paiement. Idempotent (webhook + page de retour). */
export async function confirmBooking(
  bookingId: number,
  pay: { paymentIntentId?: string | null; paymentMethodId?: string | null; stripeCustomerId?: string | null },
) {
  const b = await getBooking(bookingId);
  if (!b) return null;
  if (b.status !== "pending" && b.status !== "expired") return b; // déjà traité

  const s = await getSettings();
  // Si le délai de paiement a expiré et que quelqu'un a pris le créneau entre-temps : remboursement automatique.
  if (b.status === "expired" || (b.hold_expires_at && b.hold_expires_at < nowIso())) {
    const still = await checkAvailabilityIgnoringNotice(b, s);
    if (!still) {
      await run("UPDATE bookings SET status = 'conflict', payment_intent_id = ?, paid_at = ? WHERE id = ?", [
        pay.paymentIntentId ?? null,
        nowIso(),
        b.id,
      ]);
      if (pay.paymentIntentId && !isDemo()) {
        await getStripe().refunds.create({ payment_intent: pay.paymentIntentId });
      }
      await run("UPDATE bookings SET refunded_cents = price_cents WHERE id = ?", [b.id]);
      await logEvent(b.id, "conflict", "Paiement reçu après expiration, créneau déjà pris : remboursé intégralement.");
      const nb = (await getBooking(b.id))!;
      await notify.conflict(nb, s);
      return nb;
    }
  }

  const year = new Date().getFullYear();
  const n = await nextCounter(`invoice-${year}`);
  const invoiceNumber = `F-${year}-${String(n).padStart(4, "0")}`;
  const res = await run(
    `UPDATE bookings SET status = 'confirmed', paid_at = ?, hold_expires_at = NULL, invoice_number = ?,
       payment_intent_id = ?, payment_method_id = ?, stripe_customer_id = COALESCE(?, stripe_customer_id)
     WHERE id = ? AND status IN ('pending','expired')`,
    [nowIso(), invoiceNumber, pay.paymentIntentId ?? null, pay.paymentMethodId ?? null, pay.stripeCustomerId ?? null, b.id],
  );
  if (res.rowsAffected === 0) return getBooking(b.id); // traité en parallèle
  await logEvent(b.id, "paid", `Paiement reçu (${(b.price_cents / 100).toFixed(2)} €). Facture ${invoiceNumber}.`);

  let nb = (await getBooking(b.id))!;
  // Empreinte de caution posée tout de suite si le retrait est proche (une empreinte ne dure que ~7 jours).
  if (Date.parse(nb.start_at) - Date.now() < s.depositAutoHoldDays * 86400_000) {
    await placeDepositHold(nb.id, { silent: true });
    nb = (await getBooking(b.id))!;
  }
  await notify.bookingConfirmed(nb, s);
  return nb;
}

async function checkAvailabilityIgnoringNotice(b: Booking, s: Settings) {
  const { busyIntervals, isFree } = await import("./rental");
  const busy = await busyIntervals(
    new Date(Date.parse(b.start_at) - 2 * 86400_000).toISOString(),
    new Date(Date.parse(b.end_at) + 2 * 86400_000).toISOString(),
    b.id,
  );
  return isFree(Date.parse(b.start_at), Date.parse(b.end_at), busy, s);
}

// ─── Caution (empreinte bancaire) ─────────────────────────

export async function placeDepositHold(bookingId: number, opts: { silent?: boolean } = {}) {
  const b = await getBooking(bookingId);
  if (!b) return { ok: false, error: "Réservation introuvable." };
  if (b.deposit_status === "held") return { ok: true };
  if (!["confirmed", "picked_up"].includes(b.status)) return { ok: false, error: "La réservation n'est pas active." };
  const s = await getSettings();

  if (b.demo || isDemo()) {
    await run("UPDATE bookings SET deposit_status = 'held', deposit_held_at = ?, deposit_pi_id = 'demo' WHERE id = ?", [
      nowIso(),
      b.id,
    ]);
    await logEvent(b.id, "deposit_held", "Empreinte de caution posée (mode démo).");
    return { ok: true };
  }

  const stripe = getStripe();
  try {
    if (!b.payment_method_id || !b.stripe_customer_id) throw new Error("Aucune carte enregistrée.");
    const pi = await stripe.paymentIntents.create({
      amount: b.deposit_cents,
      currency: "eur",
      customer: b.stripe_customer_id,
      payment_method: b.payment_method_id,
      capture_method: "manual",
      off_session: true,
      confirm: true,
      description: `Caution (empreinte) location PS5 ${b.ref}`,
      metadata: { booking_id: String(b.id), ref: b.ref, kind: "deposit" },
    });
    if (pi.status === "requires_capture") {
      await run("UPDATE bookings SET deposit_status = 'held', deposit_held_at = ?, deposit_pi_id = ? WHERE id = ?", [
        nowIso(),
        pi.id,
        b.id,
      ]);
      await logEvent(b.id, "deposit_held", "Empreinte de caution posée sur la carte du client.");
      return { ok: true };
    }
    throw new Error(`Statut inattendu : ${pi.status}`);
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    // La banque demande une validation (3D Secure) ou refuse : on envoie un lien au client.
    const token = b.deposit_token ?? randomToken();
    await run("UPDATE bookings SET deposit_status = 'action_required', deposit_token = ? WHERE id = ?", [token, b.id]);
    await logEvent(b.id, "deposit_action_required", `Empreinte automatique impossible : ${msg}. Lien envoyé au client.`);
    const nb = (await getBooking(b.id))!;
    await notify.depositActionRequired(nb, s, `${siteUrl()}/caution/${token}`);
    if (!opts.silent) return { ok: false, error: `Empreinte impossible (${msg}). Un lien a été envoyé au client.` };
    return { ok: false, error: msg };
  }
}

/**
 * Renouvelle l'empreinte de caution d'une location longue : une empreinte bancaire expire au bout
 * d'environ 7 jours. On en pose une nouvelle sur la même carte, puis on libère l'ancienne.
 */
export async function renewDepositHold(bookingId: number) {
  const b = await getBooking(bookingId);
  if (!b || b.deposit_status !== "held") return { ok: false, error: "Pas d'empreinte active." };
  if (!["confirmed", "picked_up"].includes(b.status)) return { ok: false, error: "La location n'est plus en cours." };

  if (b.demo || isDemo()) {
    await run("UPDATE bookings SET deposit_held_at = ? WHERE id = ?", [nowIso(), b.id]);
    await logEvent(b.id, "deposit_renewed", "Empreinte de caution renouvelée (mode démo).");
    return { ok: true };
  }

  const stripe = getStripe();
  try {
    if (!b.payment_method_id || !b.stripe_customer_id) throw new Error("Aucune carte enregistrée.");
    const pi = await stripe.paymentIntents.create({
      amount: b.deposit_cents,
      currency: "eur",
      customer: b.stripe_customer_id,
      payment_method: b.payment_method_id,
      capture_method: "manual",
      off_session: true,
      confirm: true,
      description: `Caution (empreinte renouvelée) location PS5 ${b.ref}`,
      metadata: { booking_id: String(b.id), ref: b.ref, kind: "deposit" },
    });
    if (pi.status !== "requires_capture") throw new Error(`Statut inattendu : ${pi.status}`);
    const old = b.deposit_pi_id;
    await run("UPDATE bookings SET deposit_held_at = ?, deposit_pi_id = ? WHERE id = ?", [nowIso(), pi.id, b.id]);
    if (old && old !== "demo" && old !== pi.id) {
      try {
        await stripe.paymentIntents.cancel(old);
      } catch {
        /* l'ancienne empreinte a peut-être déjà expiré */
      }
    }
    await logEvent(b.id, "deposit_renewed", "Empreinte de caution renouvelée automatiquement (location longue).");
    return { ok: true };
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    await logEvent(b.id, "deposit_renew_failed", `Renouvellement de l'empreinte impossible : ${msg}`);
    return { ok: false, error: msg };
  }
}

export async function markDepositHeldFromCheckout(bookingId: number, paymentIntentId: string) {
  await run(
    "UPDATE bookings SET deposit_status = 'held', deposit_held_at = ?, deposit_pi_id = ? WHERE id = ? AND deposit_status != 'held'",
    [nowIso(), paymentIntentId, bookingId],
  );
  await logEvent(bookingId, "deposit_held", "Empreinte de caution validée par le client (lien).");
  const b = await getBooking(bookingId);
  if (b) await notify.adminInfo(b, await getSettings(), "Caution validée par le client", "Le client a validé l'empreinte de caution.");
}

export async function releaseDeposit(bookingId: number) {
  const b = await getBooking(bookingId);
  if (!b || b.deposit_status !== "held") return { ok: false, error: "Aucune empreinte active." };
  if (!b.demo && b.deposit_pi_id && b.deposit_pi_id !== "demo") {
    await getStripe().paymentIntents.cancel(b.deposit_pi_id);
  }
  await run("UPDATE bookings SET deposit_status = 'released' WHERE id = ?", [b.id]);
  await logEvent(b.id, "deposit_released", "Caution libérée.");
  await notify.depositReleased((await getBooking(b.id))!, await getSettings());
  return { ok: true };
}

export async function captureDeposit(bookingId: number, cents: number, reason: string) {
  const b = await getBooking(bookingId);
  if (!b || b.deposit_status !== "held") return { ok: false, error: "Aucune empreinte active." };
  if (!(cents > 0 && cents <= b.deposit_cents)) return { ok: false, error: "Montant invalide." };
  if (!b.demo && b.deposit_pi_id && b.deposit_pi_id !== "demo") {
    await getStripe().paymentIntents.capture(b.deposit_pi_id, { amount_to_capture: cents });
  }
  await run("UPDATE bookings SET deposit_status = 'captured', deposit_captured_cents = ? WHERE id = ?", [cents, b.id]);
  await logEvent(b.id, "deposit_captured", `Caution retenue : ${(cents / 100).toFixed(2)} €. Motif : ${reason}`);
  await notify.depositCaptured((await getBooking(b.id))!, await getSettings(), reason);
  return { ok: true };
}

// ─── Statuts ──────────────────────────────────────────────

export async function markPickedUp(bookingId: number) {
  await run("UPDATE bookings SET status = 'picked_up', picked_up_at = ? WHERE id = ? AND status = 'confirmed'", [
    nowIso(),
    bookingId,
  ]);
  await logEvent(bookingId, "picked_up", "Console remise au client.");
}

export async function markReturned(bookingId: number) {
  await run(
    "UPDATE bookings SET status = 'returned', returned_at = ? WHERE id = ? AND status IN ('confirmed','picked_up')",
    [nowIso(), bookingId],
  );
  await logEvent(bookingId, "returned", "Console rendue.");
}

/** Annulation (client ou admin). `refundCents` = montant remboursé. */
export async function cancelBooking(bookingId: number, opts: { by: "client" | "admin"; refundCents?: number; reason?: string }) {
  const b = await getBooking(bookingId);
  if (!b) return { ok: false, error: "Réservation introuvable." };
  if (!["confirmed", "pending"].includes(b.status)) return { ok: false, error: "Cette réservation ne peut plus être annulée." };
  const s = await getSettings();

  if (b.status === "pending") {
    await run("UPDATE bookings SET status = 'cancelled', cancelled_at = ? WHERE id = ?", [nowIso(), b.id]);
    return { ok: true, refundCents: 0 };
  }

  const policy = refundPolicy(b.start_at, b.price_cents, s);
  const refund = Math.max(0, Math.min(b.price_cents, opts.by === "admin" && opts.refundCents !== undefined ? opts.refundCents : policy.cents));

  if (refund > 0 && !b.demo && b.payment_intent_id) {
    await getStripe().refunds.create({ payment_intent: b.payment_intent_id, amount: refund });
  }
  if (b.deposit_status === "held" && !b.demo && b.deposit_pi_id && b.deposit_pi_id !== "demo") {
    await getStripe().paymentIntents.cancel(b.deposit_pi_id).catch(() => {});
  }
  let creditNumber: string | null = null;
  if (refund > 0) {
    const year = new Date().getFullYear();
    creditNumber = `A-${year}-${String(await nextCounter(`credit-${year}`)).padStart(4, "0")}`;
  }
  await run(
    `UPDATE bookings SET status = 'cancelled', cancelled_at = ?, cancel_reason = ?, refunded_cents = ?, credit_note_number = ?,
       deposit_status = CASE WHEN deposit_status = 'held' THEN 'released' ELSE deposit_status END
     WHERE id = ?`,
    [nowIso(), opts.reason ?? (opts.by === "client" ? "Annulée par le client" : "Annulée par Nosleepinboy"), refund, creditNumber, b.id],
  );
  await logEvent(
    b.id,
    "cancelled",
    `Annulée par ${opts.by === "client" ? "le client" : "l'admin"}. Remboursement : ${(refund / 100).toFixed(2)} €.`,
  );
  await notify.bookingCancelled((await getBooking(b.id))!, s, opts.by);
  return { ok: true, refundCents: refund };
}

// ─── Tâches automatiques (cron quotidien) ─────────────────

export async function runScheduledTasks() {
  const s = await getSettings();
  const now = Date.now();
  const report: string[] = [];

  // 1. Réservations non payées expirées
  const exp = await run("UPDATE bookings SET status = 'expired' WHERE status = 'pending' AND hold_expires_at < ?", [nowIso()]);
  if (exp.rowsAffected) report.push(`${exp.rowsAffected} réservation(s) non payée(s) expirée(s)`);

  // 2. Empreintes de caution pour les retraits des 48 prochaines heures
  const toHold = await all<Booking>(
    `SELECT * FROM bookings WHERE status = 'confirmed' AND deposit_status = 'none' AND start_at < ?`,
    [new Date(now + 48 * 3600_000).toISOString()],
  );
  for (const b of toHold) {
    const r = await placeDepositHold(b.id, { silent: true });
    report.push(`Caution ${b.ref} : ${r.ok ? "bloquée" : "action client requise"}`);
  }

  // 3. Rappels la veille (retraits d'aujourd'hui et de demain)
  const { DateTime } = await import("luxon");
  const endOfTomorrow = DateTime.now().setZone("Europe/Paris").plus({ days: 1 }).endOf("day").toUTC().toISO()!;
  const toRemind = await all<Booking>(
    `SELECT * FROM bookings WHERE status = 'confirmed' AND reminder_sent_at IS NULL AND start_at > ? AND start_at <= ? AND paid_at < ?`,
    [nowIso(), endOfTomorrow, new Date(now - 6 * 3600_000).toISOString()],
  );
  for (const b of toRemind) {
    await notify.reminder(b, s);
    await run("UPDATE bookings SET reminder_sent_at = ? WHERE id = ?", [nowIso(), b.id]);
    report.push(`Rappel envoyé : ${b.ref}`);
  }

  // 4. Empreintes qui vont expirer (limite bancaire ~7 jours)
  const oldHolds = await all<Booking>(
    `SELECT * FROM bookings WHERE deposit_status = 'held' AND deposit_held_at < ? AND status != 'cancelled'`,
    [new Date(now - 5 * 86400_000).toISOString()],
  );
  for (const b of oldHolds) {
    // Location encore en cours (location longue) : on renouvelle l'empreinte automatiquement.
    if (["confirmed", "picked_up"].includes(b.status)) {
      const r = await renewDepositHold(b.id);
      if (r.ok) {
        report.push(`Caution renouvelée : ${b.ref}`);
        continue;
      }
      await notify.adminInfo(
        b,
        s,
        `Caution ${b.ref} : renouvellement impossible`,
        `L'empreinte de caution va expirer (limite bancaire ~7 jours) et la nouvelle empreinte a été refusée (${r.error}). Contacte le client ou encaisse le montant nécessaire depuis l'admin.`,
      );
      report.push(`Échec renouvellement caution : ${b.ref}`);
      continue;
    }
    await notify.adminInfo(
      b,
      s,
      `Caution ${b.ref} bientôt expirée`,
      "L'empreinte de caution a plus de 5 jours et va expirer (limite bancaire ~7 jours). Libère-la ou encaisse le montant nécessaire depuis l'admin.",
    );
    report.push(`Alerte expiration caution : ${b.ref}`);
  }

  // 5. Suppression des pièces d'identité (RGPD) après la fin de la location
  const purgeBefore = new Date(now - s.idRetentionDays * 86400_000).toISOString();
  const purged = await run(
    `UPDATE id_documents SET data = NULL, purged_at = ?
     WHERE purged_at IS NULL AND booking_id IN (
       SELECT id FROM bookings WHERE (status IN ('returned','cancelled','expired','conflict') AND COALESCE(returned_at, cancelled_at, end_at) < ?)
          OR (status = 'expired' AND created_at < ?)
          OR (status = 'pending' AND created_at < ?)
     )`,
    [nowIso(), purgeBefore, new Date(now - 86400_000).toISOString(), new Date(now - 86400_000).toISOString()],
  );
  if (purged.rowsAffected) report.push(`${purged.rowsAffected} pièce(s) d'identité supprimée(s)`);

  // 6. Club : abonnements simulés du mode démo
  report.push(...(await runClubTasks()));

  return report;
}
