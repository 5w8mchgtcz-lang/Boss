import type { Metadata } from "next";
import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { isDemo } from "@/lib/stripe";
import { longDate } from "@/lib/format";
import { BADGES, MEMBER_STATUS_LABELS, pointsOf, requireViewer, statsOf } from "@/lib/club";
import { renewalSentence } from "@/lib/club-billing";
import { Flash, LevelBar, MemberAvatar } from "@/components/Club";
import { ProfileForm } from "@/components/ClubClient";
import { ConfirmButton } from "@/components/ConfirmButton";
import { clubLogout, manageSubscription } from "../../actions";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mon profil" };

export default async function Profil({ searchParams }: { searchParams: Promise<{ ok?: string }> }) {
  const [sp, viewer] = await Promise.all([searchParams, requireViewer()]);
  if (viewer.kind !== "member") {
    return (
      <div className="card rounded-[1.6rem] p-6">
        <h1 className="font-display text-[1.8rem]">Profil admin</h1>
        <p className="mt-2 text-soft">Dans le club, tu apparais comme « nosleepinboy », avec ta photo et le badge Fondateur.</p>
        <Link href="/admin/club" className="btn-lime mt-5 inline-block rounded-full px-5 py-2.5 text-sm font-bold">Gérer le club</Link>
      </div>
    );
  }
  const m = viewer.member;
  const [s, pts, stats] = await Promise.all([getSettings(), pointsOf(viewer.id), statsOf(viewer.id)]);
  const stripeManaged = !isDemo() && !m.demo;

  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} />
      <div className="flex items-center gap-4">
        <MemberAvatar name={m.display_name} className="h-16 w-16 text-2xl" />
        <div>
          <h1 className="font-display text-[2rem] leading-tight">{m.display_name}</h1>
          <p className="text-sm text-muted">Membre depuis le {longDate(m.joined_at ?? m.created_at)}</p>
        </div>
      </div>

      <div className="card rounded-[1.6rem] p-6">
        <LevelBar xp={pts.xp} />
        <dl className="mt-6 grid grid-cols-3 gap-4 text-center sm:grid-cols-6">
          {[
            ["Points", pts.balance],
            ["Leçons", stats.lessonsDone],
            ["Formations", stats.coursesDone],
            ["Posts", stats.posts],
            ["Résultats", stats.results],
            ["Likes reçus", stats.likesReceived],
          ].map(([k, v]) => (
            <div key={k}>
              <dd className="font-display text-[1.6rem]">{v}</dd>
              <dt className="text-xs text-muted">{k}</dt>
            </div>
          ))}
        </dl>
      </div>

      <div className="card rounded-[1.6rem] p-6">
        <h2 className="font-display text-[1.3rem]">Badges</h2>
        <ul className="mt-4 grid gap-3 sm:grid-cols-2">
          {BADGES.map((b) => {
            const on = b.test(stats);
            return (
              <li key={b.id} className={`flex items-center gap-3 rounded-2xl border px-4 py-3 ${on ? "border-sun/40 bg-sun/10" : "border-line opacity-55"}`}>
                <span className="text-2xl">{on ? "🏅" : "🔒"}</span>
                <div>
                  <p className={`font-semibold ${on ? "text-sun" : ""}`}>{b.label}</p>
                  <p className="text-xs text-muted">{b.hint}</p>
                </div>
              </li>
            );
          })}
        </ul>
      </div>

      <div className="card rounded-[1.6rem] p-6">
        <h2 className="mb-4 font-display text-[1.3rem]">Mon profil</h2>
        <ProfileForm pseudo={m.display_name} bio={m.bio} />
      </div>

      <div className="card rounded-[1.6rem] p-6">
        <h2 className="font-display text-[1.3rem]">Mon abonnement</h2>
        <p className="mt-2 text-sm">
          Statut : <b className="text-white">{MEMBER_STATUS_LABELS[m.status] ?? m.status}</b>
          {m.demo ? <span className="text-muted"> (démo)</span> : null}
        </p>
        <p className="mt-1 text-sm text-soft">{renewalSentence(m, s.clubPriceCents)}</p>
        {m.status === "past_due" && (
          <p className="mt-3 rounded-xl border border-danger/50 bg-danger/10 px-4 py-2 text-sm text-danger">Le dernier paiement a échoué. Mets ta carte à jour pour garder l'accès.</p>
        )}
        <div className="mt-5 flex flex-wrap gap-3 text-sm">
          {stripeManaged && (
            <form action={manageSubscription}>
              <input type="hidden" name="action" value="portal" />
              <button className="btn-lime rounded-full px-5 py-2.5 font-bold">Carte, factures, résiliation</button>
            </form>
          )}
          {m.cancel_at_period_end ? (
            <form action={manageSubscription}>
              <input type="hidden" name="action" value="resume" />
              <button className="rounded-full bg-white/10 px-5 py-2.5 font-semibold hover:bg-white/15">Reprendre mon abonnement</button>
            </form>
          ) : (
            <form action={manageSubscription}>
              <input type="hidden" name="action" value="cancel" />
              <ConfirmButton
                message="Résilier ton abonnement ? Tu gardes l'accès jusqu'à la fin du mois déjà payé, puis plus rien n'est prélevé."
                className="rounded-full border border-danger/50 px-5 py-2.5 text-danger hover:bg-danger/10"
              >
                Résilier
              </ConfirmButton>
            </form>
          )}
          <form action={clubLogout}>
            <button className="rounded-full px-5 py-2.5 text-muted hover:text-white">Déconnexion</button>
          </form>
        </div>
      </div>
    </div>
  );
}
