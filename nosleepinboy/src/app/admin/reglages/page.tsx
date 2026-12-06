import { requireAdmin } from "@/lib/auth";
import { getSettings, getPickupPoints } from "@/lib/settings";
import { Card, Flash } from "@/components/admin";
import { saveSettingsAction, savePickupPoint } from "../actions";

export const dynamic = "force-dynamic";

const DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"];

function F({ label, name, value, hint, type = "text", step, wide }: {
  label: string; name: string; value: string | number; hint?: string; type?: string; step?: string; wide?: boolean;
}) {
  return (
    <div className={wide ? "sm:col-span-2" : ""}>
      <label className="label" htmlFor={name}>{label}</label>
      <input id={name} name={name} type={type} step={step} defaultValue={value} className="field" />
      {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
    </div>
  );
}

export default async function Reglages({ searchParams }: { searchParams: Promise<{ ok?: string; erreur?: string }> }) {
  await requireAdmin();
  const [sp, s, points] = await Promise.all([searchParams, getSettings(), getPickupPoints(false)]);
  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur} />
      <h1 className="font-display text-5xl">Réglages</h1>

      <form action={saveSettingsAction} className="space-y-6">
        <Card title="💶 Tarifs & caution">
          <div className="grid gap-4 sm:grid-cols-3">
            <F label="Prix semaine (€ / 24 h)" name="weekdayPrice" type="number" step="0.01" value={s.weekdayPriceCents / 100} />
            <F label="Prix week-end (€ / 24 h)" name="weekendPrice" type="number" step="0.01" value={s.weekendPriceCents / 100} />
            <F label="Caution (€)" name="deposit" type="number" step="1" value={s.depositCents / 100} />
            <F label="Abonnement du club (€ / mois)" name="clubPrice" type="number" step="0.01" value={s.clubPriceCents / 100} />
          </div>
          <p className="label mt-5">Jours au tarif week-end (jour du retrait)</p>
          <div className="flex flex-wrap gap-2">
            {DAYS.map((d, i) => (
              <label key={d} className="flex cursor-pointer items-center gap-2 rounded-full bg-white/5 px-4 py-2 text-sm has-[:checked]:bg-lime/20 has-[:checked]:text-white">
                <input type="checkbox" name="weekendDays" value={i + 1} defaultChecked={s.weekendDays.includes(i + 1)} className="accent-lime" />
                {d}
              </label>
            ))}
          </div>
          <p className="mt-2 text-xs text-muted">Un retrait à minuit compte pour la veille (vendredi minuit = vendredi).</p>
        </Card>

        <Card title="🕐 Créneaux & disponibilités">
          <div className="grid gap-4 sm:grid-cols-4">
            <F label="Premier retrait (h)" name="openHour" type="number" value={s.openHour} />
            <F label="Dernier retrait (h)" name="closeHour" type="number" value={s.closeHour} hint="24 = minuit" />
            <F label="Pas des créneaux (min)" name="slotMinutes" type="number" value={s.slotMinutes} hint="15, 30 ou 60" />
            <F label="Battement entre 2 locations (h)" name="bufferHours" type="number" step="0.5" value={s.bufferHours} />
            <F label="Délai mini avant retrait (h)" name="minNoticeHours" type="number" step="0.5" value={s.minNoticeHours} />
            <F label="Réservable jusqu'à (jours)" name="maxAdvanceDays" type="number" value={s.maxAdvanceDays} />
            <F label="Durée max (× 24 h)" name="maxDays" type="number" value={s.maxDays} hint="0 = sans limite (plafond 90 j). La caution est renouvelée automatiquement tous les 5 jours." />
            <F label="Nombre de consoles" name="units" type="number" value={s.units} />
          </div>
        </Card>

        <Card title="↩️ Annulation">
          <div className="grid gap-4 sm:grid-cols-3">
            <F label="Remboursement 100 % jusqu'à (h avant)" name="fullRefundHours" type="number" step="0.5" value={s.fullRefundHours} />
            <F label="Ensuite, remboursement de (%)" name="partialRefundPercent" type="number" value={s.partialRefundPercent} hint="Après l'heure de retrait : 0 %" />
            <F label="Suppression pièce d'identité (jours après la fin)" name="idRetentionDays" type="number" value={s.idRetentionDays} />
          </div>
        </Card>

        <Card title="🎮 Contenu du pack">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Éléments du pack (1 par ligne)</label>
              <textarea name="packItems" rows={4} defaultValue={s.packItems.join("\n")} className="field" />
            </div>
            <div>
              <label className="label">Jeux installés (1 par ligne)</label>
              <textarea name="games" rows={5} defaultValue={s.games.join("\n")} className="field" />
            </div>
          </div>
        </Card>

        <Card title="🏷️ Infos entreprise (factures & mentions légales)">
          <div className="grid gap-4 sm:grid-cols-2">
            <F label="Nom commercial" name="businessName" value={s.businessName} />
            <F label="Slogan" name="tagline" value={s.tagline} />
            <F label="Nom et prénom (entrepreneur)" name="legalName" value={s.legalName} />
            <F label="Statut" name="legalStatus" value={s.legalStatus} />
            <F label="SIRET" name="siret" value={s.siret} />
            <F label="Mention TVA" name="vatMention" value={s.vatMention} />
            <div className="sm:col-span-2">
              <label className="label">Adresse (siège / domiciliation)</label>
              <textarea name="legalAddress" rows={2} defaultValue={s.legalAddress} className="field" />
            </div>
            <F label="Email de contact (public)" name="contactEmail" type="email" value={s.contactEmail} />
            <F label="Téléphone (public)" name="contactPhone" value={s.contactPhone} />
            <F label="Email qui reçoit les notifications admin" name="adminNotifyEmail" type="email" value={s.adminNotifyEmail} />
            <F label="Lien Instagram" name="instagram" value={s.instagram} />
            <F label="Lien TikTok" name="tiktok" value={s.tiktok} />
          </div>
        </Card>

        <div className="sticky bottom-4 z-10 flex justify-end">
          <button className="btn-lime rounded-full px-8 py-3.5 font-bold">Enregistrer les réglages</button>
        </div>
      </form>

      <Card title="📍 Points de retrait" className="scroll-mt-24">
        <div id="points" className="space-y-4">
          {points.map((p) => (
            <form key={p.id} action={savePickupPoint} className="grid items-end gap-3 rounded-2xl border border-white/10 p-4 md:grid-cols-[1fr_1.5fr_1.2fr_auto_auto]">
              <input type="hidden" name="id" value={p.id} />
              <div><label className="label">Nom</label><input name="name" defaultValue={p.name} className="field" /></div>
              <div><label className="label">Adresse</label><input name="address" defaultValue={p.address} className="field" /></div>
              <div><label className="label">Précisions</label><input name="details" defaultValue={p.details} className="field" placeholder="Ex : devant l'entrée" /></div>
              <label className="flex items-center gap-2 pb-3 text-sm"><input type="checkbox" name="active" defaultChecked={!!p.active} className="accent-lime" /> Actif</label>
              <button className="rounded-full border border-white/15 px-4 py-2.5 text-sm hover:bg-white/10">Enregistrer</button>
            </form>
          ))}
          <form action={savePickupPoint} className="grid items-end gap-3 rounded-2xl border border-dashed border-white/15 p-4 md:grid-cols-[1fr_1.5fr_1.2fr_auto]">
            <div><label className="label">Nouveau point</label><input name="name" className="field" placeholder="Ex : Gare de Juvisy" /></div>
            <div><label className="label">Adresse</label><input name="address" className="field" /></div>
            <div><label className="label">Précisions</label><input name="details" className="field" /></div>
            <button className="btn-lime rounded-full px-5 py-2.5 text-sm font-bold">Ajouter</button>
          </form>
        </div>
      </Card>
    </div>
  );
}
