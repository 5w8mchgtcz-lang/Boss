import Link from "next/link";
import { DateTime } from "luxon";
import { requireAdmin } from "@/lib/auth";
import { all, one } from "@/lib/db";
import { getSettings } from "@/lib/settings";
import { euros, ZONE } from "@/lib/format";
import type { Booking } from "@/lib/bookings";
import { BookingTable, Card, Flash } from "@/components/admin";
import { runCronNow } from "./actions";

export const dynamic = "force-dynamic";

export default async function AdminHome({ searchParams }: { searchParams: Promise<{ ok?: string }> }) {
  await requireAdmin();
  const sp = await searchParams;
  const s = await getSettings();
  const now = DateTime.now().setZone(ZONE);
  const nowIso = new Date().toISOString();
  const monthStart = now.startOf("month").toUTC().toISO()!;

  const [upcoming, ongoing, attention, stats, setupMissing] = await Promise.all([
    all<Booking>("SELECT * FROM bookings WHERE status = 'confirmed' ORDER BY start_at LIMIT 20"),
    all<Booking>("SELECT * FROM bookings WHERE status = 'picked_up' ORDER BY end_at"),
    all<Booking>(
      `SELECT * FROM bookings WHERE
         (status IN ('confirmed','picked_up') AND deposit_status IN ('action_required','expired','failed'))
         OR (status = 'picked_up' AND end_at < ?)
         OR (status = 'returned' AND deposit_status = 'held')
         OR (status = 'confirmed' AND start_at < ?)
       ORDER BY start_at`,
      [new Date(Date.now() - 3600_000).toISOString(), new Date(Date.now() - 3 * 3600_000).toISOString()],
    ),
    one<{ revenue: number; count: number; refunds: number }>(
      `SELECT COALESCE(SUM(price_cents),0) AS revenue, COUNT(*) AS count, COALESCE(SUM(refunded_cents),0) AS refunds
       FROM bookings WHERE paid_at >= ? AND status NOT IN ('pending','expired')`,
      [monthStart],
    ),
    Promise.resolve(
      [
        !process.env.STRIPE_SECRET_KEY && "Clés Stripe non configurées : paiements simulés (mode démo).",
        !process.env.RESEND_API_KEY && "Resend non configuré : les emails ne partent pas (visibles dans l'onglet Emails).",
        !s.adminNotifyEmail && "Aucun email de notification admin (Réglages).",
        !s.siret && "SIRET manquant : obligatoire sur les factures (Réglages).",
        !s.contactEmail && "Email de contact manquant (Réglages).",
      ].filter(Boolean) as string[],
    ),
  ]);

  const why = (b: Booking) => {
    if (b.status === "picked_up" && b.end_at < nowIso) return "Retour en retard";
    if (b.status === "returned" && b.deposit_status === "held") return "Caution à libérer";
    if (b.status === "confirmed" && b.start_at < nowIso) return "Retrait passé : console remise ?";
    return "Problème de caution";
  };

  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} />
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-5xl">Tableau de bord</h1>
          <p className="text-soft first-letter:uppercase">{now.setLocale("fr").toFormat("cccc d LLLL, HH'h'mm")}</p>
        </div>
        <form action={runCronNow}>
          <button className="card rounded-full px-4 py-2 text-sm hover:bg-white/10">⟳ Lancer les tâches auto (rappels, cautions)</button>
        </form>
      </div>

      {setupMissing.length > 0 && (
        <Card title="⚙️ À configurer">
          <ul className="list-disc space-y-1 pl-5 text-sm text-danger">
            {setupMissing.map((m) => <li key={m}>{m}</li>)}
          </ul>
        </Card>
      )}

      <div className="grid gap-4 sm:grid-cols-3">
        <Card><p className="text-sm text-muted">CA du mois (encaissé)</p><p className="font-display text-4xl">{euros((stats?.revenue ?? 0) - (stats?.refunds ?? 0))}</p></Card>
        <Card><p className="text-sm text-muted">Réservations ce mois</p><p className="font-display text-4xl">{stats?.count ?? 0}</p></Card>
        <Card><p className="text-sm text-muted">À venir</p><p className="font-display text-4xl">{upcoming.length}</p></Card>
      </div>

      {attention.length > 0 && (
        <Card title={<span className="text-danger">⚠️ À traiter ({attention.length})</span>}>
          <ul className="divide-y divide-white/5 text-sm">
            {attention.map((b) => (
              <li key={b.id} className="flex items-center justify-between gap-3 py-2.5">
                <Link href={`/admin/reservations/${b.id}`} className="font-semibold hover:text-lime">{b.ref} · {b.first_name} {b.last_name}</Link>
                <span className="text-danger">{why(b)}</span>
              </li>
            ))}
          </ul>
        </Card>
      )}

      <Card title="🎮 En cours (console chez le client)"><BookingTable bookings={ongoing} empty="Aucune console dehors." /></Card>
      <Card title="📅 Prochains retraits"><BookingTable bookings={upcoming} empty="Aucune réservation à venir." /></Card>
    </div>
  );
}
