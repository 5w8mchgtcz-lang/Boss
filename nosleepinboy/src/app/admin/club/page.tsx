import Link from "next/link";
import { all, one } from "@/lib/db";
import { getSettings } from "@/lib/settings";
import { euros, ago, longDate } from "@/lib/format";
import { MEMBER_STATUS_LABELS, type Claim } from "@/lib/club";
import { Card, Flash } from "@/components/admin";
import { ConfirmButton } from "@/components/ConfirmButton";
import { givePoints, handleClaim, setBanned } from "./actions";

export const dynamic = "force-dynamic";

type Row = {
  customer_id: number;
  display_name: string;
  email: string;
  status: string;
  banned: number;
  demo: number;
  current_period_end: string | null;
  cancel_at_period_end: number;
  joined_at: string | null;
  created_at: string;
  balance: number;
  posts: number;
};

export default async function AdminClub({ searchParams }: { searchParams: Promise<{ ok?: string; erreur?: string; tous?: string }> }) {
  const sp = await searchParams;
  const [s, claims, members, counts] = await Promise.all([
    getSettings(),
    all<Claim & { display_name: string; email: string }>(
      `SELECT r.*, m.display_name, c.email FROM reward_claims r JOIN members m ON m.customer_id = r.customer_id JOIN customers c ON c.id = r.customer_id
       WHERE r.status = 'pending' ORDER BY r.created_at`,
    ),
    all<Row>(
      `SELECT m.*, c.email,
        (SELECT COALESCE(SUM(delta), 0) FROM point_events e WHERE e.customer_id = m.customer_id) AS balance,
        (SELECT COUNT(*) FROM posts p WHERE p.customer_id = m.customer_id AND p.deleted_at IS NULL) AS posts
       FROM members m JOIN customers c ON c.id = m.customer_id
       ${sp.tous ? "" : "WHERE m.status <> 'pending'"}
       ORDER BY (m.status IN ('active','trialing','past_due')) DESC, m.joined_at DESC, m.created_at DESC`,
    ),
    one<{ active: number; cancelling: number; posts: number }>(
      `SELECT
        (SELECT COUNT(*) FROM members WHERE status IN ('active','trialing','past_due') AND banned = 0) AS active,
        (SELECT COUNT(*) FROM members WHERE status IN ('active','trialing','past_due') AND cancel_at_period_end = 1) AS cancelling,
        (SELECT COUNT(*) FROM posts WHERE deleted_at IS NULL AND created_at >= ?) AS posts`,
      [new Date(Date.now() - 7 * 86400_000).toISOString()],
    ),
  ]);
  const active = Number(counts?.active ?? 0);

  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur} />
      <h1 className="font-display text-5xl">Club</h1>

      <div className="grid gap-4 sm:grid-cols-4">
        <Card><p className="text-sm text-muted">Membres actifs</p><p className="font-display text-4xl">{active}</p></Card>
        <Card><p className="text-sm text-muted">Revenu mensuel estimé</p><p className="font-display text-4xl">{euros(active * s.clubPriceCents)}</p></Card>
        <Card><p className="text-sm text-muted">Résiliations en cours</p><p className="font-display text-4xl">{counts?.cancelling ?? 0}</p></Card>
        <Card><p className="text-sm text-muted">Posts (7 jours)</p><p className="font-display text-4xl">{counts?.posts ?? 0}</p></Card>
      </div>

      <Card title={`🎁 Récompenses à envoyer (${claims.length})`}>
        {claims.length === 0 && <p className="text-sm text-muted">Aucune demande en attente.</p>}
        <ul className="divide-y divide-white/5">
          {claims.map((c) => (
            <li key={c.id} className="flex flex-wrap items-center gap-3 py-3 text-sm">
              <div className="min-w-[220px] flex-1">
                <p className="font-semibold">{c.reward_title} <span className="text-muted">· {c.cost_points} pts</span></p>
                <p className="text-muted">{c.display_name} · <a href={`mailto:${c.email}`} className="hover:text-white">{c.email}</a> · {ago(c.created_at)}</p>
              </div>
              <form action={handleClaim} className="flex flex-wrap items-center gap-2">
                <input type="hidden" name="id" value={c.id} />
                <input name="note" placeholder="Message au membre (facultatif)" className="field !w-56 !py-2 text-sm" />
                <button name="status" value="done" className="btn-lime rounded-full px-4 py-2 font-bold">Fait</button>
                <button name="status" value="refused" className="rounded-full border border-danger/50 px-4 py-2 text-danger">Refuser</button>
              </form>
            </li>
          ))}
        </ul>
      </Card>

      <Card title="👥 Membres">
        <div className="mb-3 text-sm">
          <Link href={sp.tous ? "/admin/club" : "/admin/club?tous=1"} className="text-muted underline hover:text-white">
            {sp.tous ? "Masquer les inscriptions non payées" : "Afficher aussi les inscriptions non payées"}
          </Link>
        </div>
        {members.length === 0 && <p className="text-sm text-muted">Pas encore de membre.</p>}
        <div className="overflow-x-auto">
          <table className="w-full min-w-[860px] text-left text-sm">
            <thead className="text-xs uppercase tracking-wider text-muted">
              <tr>
                <th className="py-2 pr-3">Membre</th>
                <th className="py-2 pr-3">Statut</th>
                <th className="py-2 pr-3">Depuis</th>
                <th className="py-2 pr-3">Points</th>
                <th className="py-2 pr-3">Posts</th>
                <th className="py-2 pr-3">Bonus</th>
                <th className="py-2"></th>
              </tr>
            </thead>
            <tbody>
              {members.map((m) => (
                <tr key={m.customer_id} className="border-t border-white/5 align-top">
                  <td className="py-3 pr-3">
                    <p className="font-semibold">{m.display_name}{m.demo ? <span className="ml-1 text-[10px] text-muted">démo</span> : null}</p>
                    <p className="text-xs text-muted">{m.email}</p>
                  </td>
                  <td className="py-3 pr-3">
                    <p className={m.banned ? "text-danger" : ["active", "trialing"].includes(m.status) ? "text-lime" : "text-soft"}>
                      {m.banned ? "Suspendu" : MEMBER_STATUS_LABELS[m.status] ?? m.status}
                    </p>
                    {m.current_period_end && (
                      <p className="text-xs text-muted">{m.cancel_at_period_end ? "fin le " : "renouv. "}{longDate(m.current_period_end)}</p>
                    )}
                  </td>
                  <td className="py-3 pr-3 text-soft">{m.joined_at ? longDate(m.joined_at) : "—"}</td>
                  <td className="py-3 pr-3 font-semibold">{m.balance}</td>
                  <td className="py-3 pr-3">{m.posts}</td>
                  <td className="py-3 pr-3">
                    <form action={givePoints} className="flex gap-1.5">
                      <input type="hidden" name="id" value={m.customer_id} />
                      <input name="points" type="number" placeholder="+50" className="field !w-20 !px-2 !py-1.5 text-sm" />
                      <button className="rounded-full bg-white/10 px-3 text-xs font-semibold hover:bg-white/15">OK</button>
                    </form>
                  </td>
                  <td className="py-3">
                    <form action={setBanned}>
                      <input type="hidden" name="id" value={m.customer_id} />
                      <input type="hidden" name="ban" value={m.banned ? "0" : "1"} />
                      {m.banned ? (
                        <button className="text-xs text-lime hover:underline">Réactiver</button>
                      ) : (
                        <ConfirmButton message={`Suspendre l'accès de ${m.display_name} au club ?`} className="text-xs text-muted hover:text-danger">Suspendre</ConfirmButton>
                      )}
                    </form>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-4 text-xs text-muted">
          Suspendre bloque l'accès au club mais n'arrête pas le prélèvement : pour ça, résilie l'abonnement dans ton tableau de bord Stripe.
        </p>
      </Card>
    </div>
  );
}
