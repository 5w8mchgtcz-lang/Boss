import type { Metadata } from "next";
import { all } from "@/lib/db";
import { ago } from "@/lib/format";
import { CLAIM_LABELS, POINT_RULES, activeRewards, pointsOf, requireViewer, type Claim } from "@/lib/club";
import { Flash, LevelBar } from "@/components/Club";
import { ConfirmButton } from "@/components/ConfirmButton";
import { claimReward } from "../../actions";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Récompenses" };

export default async function Recompenses({ searchParams }: { searchParams: Promise<{ ok?: string; erreur?: string }> }) {
  const [sp, viewer] = await Promise.all([searchParams, requireViewer()]);
  const id = viewer.id;
  const [rewards, pts, claims] = await Promise.all([
    activeRewards(),
    id ? pointsOf(id) : Promise.resolve({ balance: 0, xp: 0 }),
    id ? all<Claim>("SELECT * FROM reward_claims WHERE customer_id = ? ORDER BY created_at DESC", [id]) : Promise.resolve([] as Claim[]),
  ]);

  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur} />
      <div>
        <h1 className="font-display text-[2.2rem]">Les <em>récompenses</em></h1>
        <p className="text-soft">Échange tes points contre des cadeaux. Je te recontacte pour te les remettre.</p>
      </div>

      {id && (
        <div className="card grid gap-6 rounded-[1.6rem] p-6 sm:grid-cols-[auto_1fr] sm:items-center">
          <div>
            <p className="text-sm text-muted">Points disponibles</p>
            <p className="font-display text-[3rem] leading-none">{pts.balance}</p>
          </div>
          <LevelBar xp={pts.xp} />
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        {rewards.map((r) => {
          const enough = pts.balance >= r.cost_points;
          const out = r.stock !== null && r.stock <= 0;
          return (
            <div key={r.id} className={`card flex flex-col rounded-[1.6rem] p-6 ${enough && !out ? "border-lime-line" : ""}`}>
              <p className="font-grotesk text-lg font-bold text-pink">{r.cost_points} pts</p>
              <h2 className="font-display mt-1 text-[1.3rem] leading-tight">{r.title}</h2>
              {r.description && <p className="mt-2 flex-1 text-sm leading-relaxed text-soft">{r.description}</p>}
              {r.stock !== null && <p className="mt-2 text-xs text-muted">{out ? "Épuisé" : `Encore ${r.stock} disponible${r.stock > 1 ? "s" : ""}`}</p>}
              {viewer.kind === "member" && (
                enough && !out ? (
                  <form action={claimReward} className="mt-4">
                    <input type="hidden" name="id" value={r.id} />
                    <ConfirmButton message={`Échanger ${r.cost_points} points contre « ${r.title} » ?`} className="btn-lime w-full rounded-full py-3 text-sm font-bold">
                      Échanger mes points
                    </ConfirmButton>
                  </form>
                ) : (
                  <div className="mt-4">
                    <div className="h-2 overflow-hidden rounded-full bg-white/10">
                      <div className="h-full rounded-full bg-pink" style={{ width: `${Math.min(100, (pts.balance / r.cost_points) * 100)}%` }} />
                    </div>
                    <p className="mt-2 text-xs text-muted">{out ? "Plus disponible pour l'instant" : `Encore ${r.cost_points - pts.balance} pts`}</p>
                  </div>
                )
              )}
            </div>
          );
        })}
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="card rounded-[1.6rem] p-6">
          <h2 className="font-display text-[1.3rem]">Gagner des points</h2>
          <ul className="mt-3 divide-y divide-line text-sm">
            {POINT_RULES.map(([label, p]) => (
              <li key={label} className="flex justify-between py-2"><span className="text-soft">{label}</span><span className="font-grotesk font-bold text-lime">+{p}</span></li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-muted">Posts et commentaires récompensés dans une limite quotidienne, pour éviter le spam.</p>
        </div>
        {id && (
          <div className="card rounded-[1.6rem] p-6">
            <h2 className="font-display text-[1.3rem]">Mes demandes</h2>
            {claims.length === 0 && <p className="mt-3 text-sm text-soft">Aucune demande pour l'instant.</p>}
            <ul className="mt-3 divide-y divide-line text-sm">
              {claims.map((c) => (
                <li key={c.id} className="py-2.5">
                  <div className="flex justify-between gap-3"><span className="font-semibold">{c.reward_title}</span><span className="text-muted">{ago(c.created_at)}</span></div>
                  <p className={c.status === "done" ? "text-lime" : c.status === "refused" ? "text-danger" : "text-sun"}>{CLAIM_LABELS[c.status] ?? c.status}{c.note && ` · ${c.note}`}</p>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
      <p className="text-xs text-muted">Les points n'ont pas de valeur en argent et ne peuvent être ni échangés contre de l'argent ni transférés.</p>
    </div>
  );
}
