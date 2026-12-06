import { all } from "@/lib/db";
import type { Reward } from "@/lib/club";
import { Card, Flash } from "@/components/admin";
import { ConfirmButton } from "@/components/ConfirmButton";
import { deleteReward, saveReward } from "../actions";

export const dynamic = "force-dynamic";

function RewardForm({ r }: { r?: Reward }) {
  return (
    <form action={saveReward} className="grid gap-3">
      {r && <input type="hidden" name="id" value={r.id} />}
      <div className="grid gap-3 sm:grid-cols-[1fr_120px_120px_90px]">
        <div><label className="label">Récompense</label><input name="title" required defaultValue={r?.title} className="field" /></div>
        <div><label className="label">Coût (points)</label><input name="cost_points" type="number" min={1} required defaultValue={r?.cost_points} className="field" /></div>
        <div><label className="label">Stock (vide = illimité)</label><input name="stock" type="number" min={0} defaultValue={r?.stock ?? ""} className="field" /></div>
        <div><label className="label">Ordre</label><input name="sort" type="number" defaultValue={r?.sort ?? 0} className="field" /></div>
      </div>
      <div><label className="label">Description</label><input name="description" defaultValue={r?.description} className="field" /></div>
      <div className="flex items-center gap-5">
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="active" defaultChecked={r ? !!r.active : true} className="accent-lime" /> Visible dans le catalogue</label>
        <button className="btn-lime rounded-full px-5 py-2 text-sm font-bold">{r ? "Enregistrer" : "Ajouter"}</button>
      </div>
    </form>
  );
}

export default async function AdminRewards({ searchParams }: { searchParams: Promise<{ ok?: string; erreur?: string }> }) {
  const sp = await searchParams;
  const rewards = await all<Reward>("SELECT * FROM rewards ORDER BY active DESC, cost_points, sort");
  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur} />
      <h1 className="font-display text-5xl">Récompenses</h1>
      <p className="text-sm text-soft">
        Repère : un membre actif gagne environ 150 à 300 points par mois (abonnement, leçons, posts, commentaires). Les récompenses de départ sont des exemples : adapte-les.
      </p>
      {rewards.map((r) => (
        <Card key={r.id} className={r.active ? "" : "opacity-60"}>
          <RewardForm r={r} />
          {r.active ? (
            <form action={deleteReward} className="mt-3">
              <input type="hidden" name="id" value={r.id} />
              <ConfirmButton message={`Retirer « ${r.title} » du catalogue ?`} className="text-sm text-muted hover:text-danger">Retirer du catalogue</ConfirmButton>
            </form>
          ) : null}
        </Card>
      ))}
      <Card title="➕ Nouvelle récompense"><RewardForm /></Card>
    </div>
  );
}
