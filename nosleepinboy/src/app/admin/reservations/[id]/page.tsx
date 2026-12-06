import Link from "next/link";
import { notFound } from "next/navigation";
import { requireAdmin } from "@/lib/auth";
import { all, one } from "@/lib/db";
import { getBooking } from "@/lib/bookings";
import { getSettings } from "@/lib/settings";
import { refundPolicy } from "@/lib/rental";
import { euros, longDateTime, paris } from "@/lib/format";
import { Card, DepositBadge, Flash, StatusBadge } from "@/components/admin";
import { ConfirmButton } from "@/components/ConfirmButton";
import { bookingAction } from "../../actions";

export const dynamic = "force-dynamic";

function Action({ id, action, label, className, confirm, children }: {
  id: number; action: string; label: string; className?: string; confirm?: string; children?: React.ReactNode;
}) {
  return (
    <form action={bookingAction} className="contents">
      <input type="hidden" name="id" value={id} />
      <input type="hidden" name="action" value={action} />
      {children}
      {confirm ? (
        <ConfirmButton message={confirm} className={className ?? "btn-lime rounded-full px-5 py-2.5 text-sm font-bold"}>{label}</ConfirmButton>
      ) : (
        <button className={className ?? "btn-lime rounded-full px-5 py-2.5 text-sm font-bold"}>{label}</button>
      )}
    </form>
  );
}

const ghost = "rounded-full border border-white/15 px-5 py-2.5 text-sm font-semibold hover:bg-white/10";
const danger = "rounded-full border border-danger/50 px-5 py-2.5 text-sm font-semibold text-danger hover:bg-danger/10";

export default async function BookingDetail({ params, searchParams }: {
  params: Promise<{ id: string }>; searchParams: Promise<{ ok?: string; erreur?: string }>;
}) {
  await requireAdmin();
  const [{ id }, sp] = await Promise.all([params, searchParams]);
  const b = await getBooking(Number(id));
  if (!b) notFound();
  const s = await getSettings();
  const [doc, events, history] = await Promise.all([
    one<{ mime: string; filename: string; purged_at: string | null; has: number }>(
      "SELECT mime, filename, purged_at, data IS NOT NULL AS has FROM id_documents WHERE booking_id = ?", [b.id]),
    all<{ type: string; message: string; created_at: string }>("SELECT type, message, created_at FROM events WHERE booking_id = ? ORDER BY id DESC", [b.id]),
    one<{ n: number }>("SELECT COUNT(*) AS n FROM bookings WHERE customer_id = ? AND status IN ('returned','picked_up','confirmed')", [b.customer_id]),
  ]);
  const policy = refundPolicy(b.start_at, b.price_cents, s);
  const active = ["confirmed", "picked_up"].includes(b.status);
  const holdAgeDays = b.deposit_held_at ? (Date.now() - Date.parse(b.deposit_held_at)) / 86400_000 : 0;

  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur} />
      <div className="flex flex-wrap items-center gap-3">
        <Link href="/admin/reservations" className="text-sm text-muted hover:text-white">← Réservations</Link>
      </div>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-5xl">{b.ref}</h1>
          <p className="text-soft">{b.first_name} {b.last_name} · créée le {paris(b.created_at).toFormat("dd/MM/yyyy HH:mm")}{b.demo ? " · démo" : ""}</p>
        </div>
        <div className="flex items-center gap-3"><StatusBadge status={b.status} /><DepositBadge status={b.deposit_status} /></div>
      </div>

      {/* Actions principales selon l'étape */}
      {active && (
        <Card title="Actions">
          <div className="flex flex-wrap gap-3">
            {b.status === "confirmed" && (
              <>
                <Action id={b.id} action="picked_up" label="✅ Console remise au client" />
                {b.deposit_status !== "held" && (
                  <Action id={b.id} action="picked_up" label="Remettre quand même (sans caution)" className={ghost}
                    confirm="Remettre la console SANS caution bloquée ? Tu n'auras aucune garantie en cas de casse.">
                    <input type="hidden" name="force" value="1" />
                  </Action>
                )}
              </>
            )}
            {b.status === "picked_up" && <Action id={b.id} action="returned" label="📦 Console rendue" />}
            {b.deposit_status !== "held" && <Action id={b.id} action="hold" label="🔒 Bloquer la caution maintenant" className={ghost} />}
            {b.deposit_status !== "held" && <Action id={b.id} action="resend_deposit_link" label="✉️ Envoyer un lien de caution au client" className={ghost} />}
          </div>
          {b.status === "confirmed" && b.deposit_status !== "held" && (
            <p className="mt-3 text-sm text-danger">⚠️ La caution n'est pas encore bloquée. Elle l'est automatiquement {s.depositAutoHoldDays} jours avant le retrait ; tu peux aussi la bloquer à la main.</p>
          )}
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Location">
          <dl className="space-y-2 text-sm">
            <Row k="Retrait" v={longDateTime(b.start_at)} />
            <Row k="Retour" v={longDateTime(b.end_at)} />
            <Row k="Durée" v={`${b.days} × 24 h`} />
            <Row k="Point de retrait" v={b.pickup_point_label ?? "-"} />
            <Row k="Payé" v={b.paid_at ? `${euros(b.price_cents)} le ${paris(b.paid_at).toFormat("dd/MM HH:mm")}` : "Non payé"} />
            {b.refunded_cents > 0 && <Row k="Remboursé" v={euros(b.refunded_cents)} />}
            {b.picked_up_at && <Row k="Remise" v={paris(b.picked_up_at).toFormat("dd/MM HH:mm")} />}
            {b.returned_at && <Row k="Rendue" v={paris(b.returned_at).toFormat("dd/MM HH:mm")} />}
            {b.cancel_reason && <Row k="Annulation" v={b.cancel_reason} />}
          </dl>
          <div className="mt-4 flex flex-wrap gap-2 text-sm">
            {b.invoice_number && <a href={`/facture/${b.ref}`} target="_blank" className={ghost}>📄 Facture {b.invoice_number}</a>}
            {b.credit_note_number && <a href={`/facture/${b.ref}?type=avoir`} target="_blank" className={ghost}>📄 Avoir {b.credit_note_number}</a>}
            {b.payment_intent_id && <a href={`https://dashboard.stripe.com/payments/${b.payment_intent_id}`} target="_blank" className={ghost}>Stripe ↗</a>}
          </div>
        </Card>

        <Card title="Client">
          <dl className="space-y-2 text-sm">
            <Row k="Nom" v={`${b.first_name} ${b.last_name}`} />
            <Row k="Email" v={<a className="underline" href={`mailto:${b.email}`}>{b.email}</a>} />
            <Row k="Téléphone" v={<a className="underline" href={`tel:${b.phone.replace(/\s/g, "")}`}>{b.phone}</a>} />
            <Row k="Adresse" v={b.address} />
            <Row k="Naissance" v={`${paris(b.birth_date + "T12:00:00Z").toFormat("dd/MM/yyyy")}${b.is_minor ? " (MINEUR)" : ""}`} />
            {b.is_minor ? (
              <Row k="Responsable légal" v={`${b.guardian_name} · ${b.guardian_phone} · ${b.guardian_email}`} />
            ) : null}
            <Row k="Locations" v={`${history?.n ?? 0} (dont celle-ci)`} />
          </dl>
          <div className="mt-4">
            <p className="mb-2 text-sm font-semibold">{b.is_minor ? "Pièce d'identité du responsable" : "Pièce d'identité"}</p>
            {doc?.has ? (
              <div className="space-y-2">
                {doc.mime.startsWith("image/") && doc.mime !== "image/heic" ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <a href={`/admin/piece/${b.id}`} target="_blank"><img src={`/admin/piece/${b.id}`} alt="Pièce d'identité" className="max-h-56 rounded-xl border border-white/10" /></a>
                ) : (
                  <a href={`/admin/piece/${b.id}`} target="_blank" className={ghost}>Ouvrir le fichier ({doc.filename})</a>
                )}
                <Action id={b.id} action="delete_id" label="Supprimer la pièce" className="text-xs text-muted underline"
                  confirm="Supprimer définitivement la pièce d'identité ?" />
              </div>
            ) : (
              <p className="text-sm text-muted">{doc?.purged_at ? `Supprimée le ${paris(doc.purged_at).toFormat("dd/MM/yyyy")} (RGPD).` : "Aucune."}</p>
            )}
          </div>
        </Card>

        <Card title={`Caution ${euros(b.deposit_cents)}`}>
          <dl className="space-y-2 text-sm">
            <Row k="Statut" v={<DepositBadge status={b.deposit_status} />} />
            {b.deposit_held_at && <Row k="Bloquée le" v={`${paris(b.deposit_held_at).toFormat("dd/MM HH:mm")}${b.deposit_status === "held" ? ` (expire ≈ ${paris(new Date(Date.parse(b.deposit_held_at) + 7 * 86400_000).toISOString()).toFormat("dd/MM")})` : ""}`} />}
            {b.deposit_captured_cents > 0 && <Row k="Retenu" v={euros(b.deposit_captured_cents)} />}
          </dl>
          {b.deposit_status === "held" && holdAgeDays > 5 && <p className="mt-3 text-sm text-danger">⚠️ L'empreinte expire bientôt (limite bancaire ≈ 7 jours).</p>}
          {b.deposit_status === "held" && (
            <div className="mt-5 space-y-4">
              <Action id={b.id} action="release" label="Tout est OK : libérer la caution" confirm="Libérer la caution ? Le client ne sera pas débité." />
              <form action={bookingAction} className="space-y-2 rounded-2xl border border-white/10 p-4">
                <input type="hidden" name="id" value={b.id} />
                <input type="hidden" name="action" value="capture" />
                <p className="text-sm font-semibold">Retenir une partie (casse, perte, retard)</p>
                <div className="flex gap-2">
                  <input name="amount" inputMode="decimal" placeholder="Montant €" className="field !w-32" required />
                  <input name="reason" placeholder="Motif (envoyé au client)" className="field" required />
                </div>
                <ConfirmButton message="Prélever ce montant sur la caution ? Le reste sera libéré. Action définitive." className={danger}>Prélever</ConfirmButton>
              </form>
            </div>
          )}
        </Card>

        <Card title="Notes internes">
          <form action={bookingAction} className="space-y-3">
            <input type="hidden" name="id" value={b.id} />
            <input type="hidden" name="action" value="notes" />
            <textarea name="notes" defaultValue={b.admin_notes} rows={4} className="field" placeholder="État de la console au retour, remarques…" />
            <button className={ghost}>Enregistrer</button>
          </form>
        </Card>
      </div>

      {b.status === "confirmed" && (
        <Card title="Annuler la réservation">
          <form action={bookingAction} className="flex flex-wrap items-end gap-3">
            <input type="hidden" name="id" value={b.id} />
            <input type="hidden" name="action" value="cancel" />
            <div>
              <label className="label">Remboursement (€)</label>
              <input name="refund" defaultValue={(b.price_cents / 100).toString()} inputMode="decimal" className="field !w-32" />
            </div>
            <div className="min-w-60 flex-1">
              <label className="label">Motif (envoyé au client)</label>
              <input name="reason" className="field" placeholder="Ex : console en panne" />
            </div>
            <ConfirmButton message="Annuler et rembourser ? Le client sera prévenu par email." className={danger}>Annuler &amp; rembourser</ConfirmButton>
          </form>
          <p className="mt-3 text-xs text-muted">Selon les conditions client, il aurait droit à {policy.percent} % ({euros(policy.cents)}). Si c'est toi qui annules, rembourse 100 %.</p>
        </Card>
      )}

      <Card title="Historique">
        <ul className="space-y-2 text-sm">
          {events.map((e, i) => (
            <li key={i} className="flex gap-4"><span className="w-28 shrink-0 text-muted">{paris(e.created_at).toFormat("dd/MM HH:mm")}</span><span className="text-soft">{e.message}</span></li>
          ))}
        </ul>
      </Card>
    </div>
  );
}

function Row({ k, v }: { k: string; v: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-6">
      <dt className="shrink-0 text-muted">{k}</dt>
      <dd className="text-right font-medium">{v}</dd>
    </div>
  );
}
