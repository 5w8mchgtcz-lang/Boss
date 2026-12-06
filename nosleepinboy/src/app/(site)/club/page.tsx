import type { Metadata } from "next";
import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { currentCustomer } from "@/lib/auth";
import { euros } from "@/lib/format";
import { Visual } from "@/components/Visual";
import { ClubNav } from "@/components/ClubClient";
import { LevelBar, MemberAvatar, PostCard, ProgressBar } from "@/components/Club";
import {
  POINT_RULES,
  activeRewards,
  coursesFor,
  feed,
  getMember,
  getViewer,
  leaderboard,
  lessonsFor,
  pointsOf,
  type Viewer,
} from "@/lib/club";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Le club : lance ton business en 24 h",
  description: "Le club privé de Nosleepinboy : formations, entraide, résultats partagés et récompenses. 50 € par mois, sans engagement.",
};

export default async function ClubPage({ searchParams }: { searchParams: Promise<{ bienvenue?: string }> }) {
  const [sp, viewer] = await Promise.all([searchParams, getViewer()]);
  if (viewer) return <MemberHome viewer={viewer} welcome={!!sp.bienvenue} />;
  return <Landing />;
}

// ─── Page de vente ────────────────────────────────────────

async function Landing() {
  const [s, rewards, me] = await Promise.all([getSettings(), activeRewards(), currentCustomer()]);
  const lapsed = me ? await getMember(me.id) : null;
  const price = euros(s.clubPriceCents);

  const features: [string, string, string][] = [
    ["🎓", "Des formations pas à pas", "Des vidéos courtes et concrètes, dans l'ordre. Tu coches chaque leçon et tu vois ta progression."],
    ["💬", "Un fil pour échanger", "Tu poses tes questions, tu partages tes idées. Les membres et moi on répond."],
    ["🏆", "Un espace Résultats", "Tu postes tes avancées, tes chiffres, tes premières ventes. Ça motive tout le monde, toi le premier."],
    ["🎁", "Des récompenses", "Chaque action te rapporte des points. Tu montes de niveau et tu les échanges contre des vrais cadeaux."],
  ];

  const faq: [string, string][] = [
    ["Je peux arrêter quand je veux ?", "Oui. Tu résilies en deux clics depuis ton profil. Tu gardes l'accès jusqu'à la fin du mois déjà payé, et plus rien n'est prélevé."],
    ["J'ai accès à quoi, exactement ?", "À toutes les formations publiées (et à celles qui arrivent), au fil de discussion, à l'espace Résultats, au classement et au catalogue de récompenses."],
    ["Il faut déjà avoir un projet ?", "Non. Le club est fait pour démarrer : la première formation t'aide à choisir et lancer ton idée."],
    ["Je vais gagner de l'argent ?", "Personne ne peut te le promettre honnêtement. Le club te donne une méthode, des retours et de la motivation ; les résultats dépendent de ton travail et de ton projet. Ceux partagés par les membres n'engagent qu'eux."],
    ["Comment se passe le paiement ?", `Par carte, via Stripe. ${price} prélevés chaque mois à la date de ton inscription. Tu reçois une facture à chaque paiement.`],
  ];

  return (
    <div>
      <Visual
        name="business"
        label="Nosleepinboy, une liasse de billets dans une main et le téléphone dans l'autre"
        position="center 25%"
        shade="linear-gradient(180deg, rgba(7,5,13,.25) 0%, rgba(7,5,13,.55) 45%, rgba(7,5,13,.97) 88%, #07050d 100%)"
        className="relative"
      >
        <div className="mx-auto max-w-4xl px-5 pb-14 pt-[38vh] sm:pt-[30vh]">
          <p className="font-grotesk text-[0.95rem] font-semibold text-lime">Le club Nosleepinboy</p>
          <h1 className="font-display mt-3 text-[2.4rem] leading-[1.02] [text-wrap:balance] sm:text-[3.6rem]">
            Lance ton business <em>en 24&nbsp;h.</em>
          </h1>
          <p className="mt-4 max-w-xl text-[1.05rem] leading-relaxed text-soft">
            Le club privé pour passer à l'action : des formations, une communauté qui avance avec toi, tes résultats en public, et des récompenses à la clé.
          </p>
          {lapsed && lapsed.status !== "pending" && (
            <p className="mt-5 inline-block rounded-2xl border border-sun/40 bg-sun/10 px-4 py-2 text-sm text-sun">
              Ton abonnement est terminé. Reviens quand tu veux : ta progression et tes points t'attendent.
            </p>
          )}
          <div className="mt-7 flex flex-wrap items-center gap-4">
            <Link href="/club/rejoindre" className="btn-lime rounded-full px-7 py-4 text-lg font-extrabold">
              Rejoindre pour {price}/mois
            </Link>
            {!me && (
              <Link href="/compte" className="text-sm font-semibold text-soft underline decoration-pink underline-offset-4 hover:text-white">
                Déjà membre ? Me connecter
              </Link>
            )}
          </div>
          <p className="mt-3 text-sm text-muted">Sans engagement. Résiliable à tout moment.</p>
        </div>
      </Visual>

      <section className="mx-auto max-w-4xl px-5 py-14">
        <div className="grid gap-4 sm:grid-cols-2">
          {features.map(([icon, title, text]) => (
            <div key={title} className="card rounded-[1.6rem] p-6">
              <p className="text-3xl">{icon}</p>
              <h2 className="font-display mt-3 text-[1.35rem]">{title}</h2>
              <p className="mt-2 text-[0.97rem] leading-relaxed text-soft">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-4xl px-5 pb-14">
        <div className="grid gap-6 md:grid-cols-2">
          <div className="card rounded-[1.6rem] p-6">
            <h2 className="font-display text-[1.5rem]">Comment tu gagnes <em>des points</em></h2>
            <ul className="mt-4 divide-y divide-line text-[0.97rem]">
              {POINT_RULES.map(([label, pts]) => (
                <li key={label} className="flex justify-between py-2.5">
                  <span className="text-soft">{label}</span>
                  <span className="font-grotesk font-bold text-lime">+{pts}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="card rounded-[1.6rem] p-6">
            <h2 className="font-display text-[1.5rem]">Ce que tu peux <em>débloquer</em></h2>
            <ul className="mt-4 divide-y divide-line text-[0.97rem]">
              {rewards.map((r) => (
                <li key={r.id} className="flex justify-between gap-4 py-2.5">
                  <span className="text-white">{r.title}</span>
                  <span className="shrink-0 font-grotesk font-bold text-pink">{r.cost_points} pts</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-3xl px-5 pb-16">
        <h2 className="font-display text-[2rem]">Questions <em>fréquentes</em></h2>
        <div className="mt-6 space-y-3">
          {faq.map(([q, a]) => (
            <details key={q} className="card group rounded-2xl px-5 py-4">
              <summary className="cursor-pointer list-none font-semibold text-white marker:hidden">
                {q} <span className="float-right text-lime transition group-open:rotate-45">+</span>
              </summary>
              <p className="mt-3 text-[0.97rem] leading-relaxed text-soft">{a}</p>
            </details>
          ))}
        </div>
        <div className="mt-10 text-center">
          <Link href="/club/rejoindre" className="btn-lime inline-block rounded-full px-8 py-4 text-lg font-extrabold">
            Je rejoins le club
          </Link>
          <p className="mt-3 text-xs text-muted">
            {price} TTC par mois ({s.vatMention}). <Link href="/cgv-club" className="underline">Conditions de l'abonnement</Link>.
          </p>
        </div>
      </section>
    </div>
  );
}

// ─── Accueil membre ───────────────────────────────────────

async function MemberHome({ viewer, welcome }: { viewer: Viewer; welcome: boolean }) {
  const id = viewer.kind === "member" ? viewer.id : null;
  const [pts, courses, latest, top] = await Promise.all([
    id ? pointsOf(id) : Promise.resolve({ balance: 0, xp: 0 }),
    coursesFor(id),
    feed(id, null, 0),
    leaderboard("mois", 5),
  ]);
  const current = courses.find((c) => c.lessons > 0 && c.done < c.lessons) ?? null;
  const nextLesson = current ? (await lessonsFor(id, current.id)).find((l) => !l.done) : null;
  const name = viewer.kind === "member" ? viewer.member.display_name : "boss";

  return (
    <>
      <ClubNav />
      <div className="halo">
        <div className="mx-auto max-w-4xl space-y-6 px-4 py-8">
          {welcome && (
            <div className="rounded-[1.6rem] border border-lime/40 bg-lime/10 p-5">
              <p className="font-display text-[1.4rem]">Bienvenue dans le club 🎉</p>
              <p className="mt-1 text-sm text-soft">Ton abonnement est actif. Commence par « Démarrer ici », puis présente-toi dans le fil.</p>
            </div>
          )}

          <div className="flex items-center gap-4">
            <MemberAvatar name={viewer.kind === "member" ? name : null} className="h-14 w-14 text-xl" />
            <div>
              <p className="text-sm text-muted">Salut</p>
              <h1 className="font-display text-[1.9rem] leading-tight">{name}</h1>
            </div>
          </div>

          {viewer.kind === "admin" && (
            <p className="rounded-2xl border border-sun/40 bg-sun/10 px-5 py-3 text-sm text-sun">
              Tu es connecté en admin : tu postes et commentes en tant que nosleepinboy (fondateur), et tu peux épingler ou supprimer n'importe quel post.{" "}
              <Link href="/admin/club" className="font-semibold underline">Gérer le club</Link>
            </p>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            {viewer.kind === "member" && (
              <Link href="/club/recompenses" className="card block rounded-[1.6rem] p-6 hover:border-lime-line">
                <p className="text-sm text-muted">Tes points</p>
                <p className="font-display text-[2.6rem] leading-none text-white">{pts.balance}</p>
                <div className="mt-5">
                  <LevelBar xp={pts.xp} />
                </div>
              </Link>
            )}
            <div className="card rounded-[1.6rem] p-6">
              <p className="text-sm text-muted">{nextLesson ? "Continue ta formation" : "Formations"}</p>
              {current && nextLesson ? (
                <>
                  <p className="font-display mt-1 text-[1.3rem]">{nextLesson.title}</p>
                  <p className="text-sm text-soft">{current.title} · {current.done}/{current.lessons}</p>
                  <ProgressBar value={current.done / current.lessons} className="mt-3" />
                  <Link href={`/club/formations/${current.id}/${nextLesson.id}`} className="btn-lime mt-5 inline-block rounded-full px-5 py-2.5 text-sm font-bold">
                    Reprendre
                  </Link>
                </>
              ) : (
                <>
                  <p className="font-display mt-1 text-[1.3rem]">{courses.length ? "Tout est validé 💪" : "Bientôt disponibles"}</p>
                  <Link href="/club/formations" className="mt-4 inline-block text-sm font-semibold text-lime">Voir les formations →</Link>
                </>
              )}
            </div>
          </div>

          {top.length > 0 && (
            <div className="card rounded-[1.6rem] p-6">
              <div className="flex items-baseline justify-between">
                <h2 className="font-display text-[1.3rem]">Top du mois</h2>
                <Link href="/club/classement" className="text-sm font-semibold text-lime">Classement →</Link>
              </div>
              <ol className="mt-3 space-y-2">
                {top.map((r, i) => (
                  <li key={r.customer_id} className="flex items-center gap-3">
                    <span className="w-6 text-center font-grotesk font-bold text-muted">{["🥇", "🥈", "🥉"][i] ?? i + 1}</span>
                    <MemberAvatar name={r.display_name} className="h-8 w-8 text-sm" />
                    <span className="flex-1 truncate font-semibold">{r.display_name}</span>
                    <span className="font-grotesk font-bold text-lime">{r.points} pts</span>
                  </li>
                ))}
              </ol>
            </div>
          )}

          <div className="flex items-baseline justify-between pt-2">
            <h2 className="font-display text-[1.5rem]">Dernières nouvelles</h2>
            <Link href="/club/fil" className="text-sm font-semibold text-lime">Tout le fil →</Link>
          </div>
          {latest.posts.length === 0 && <p className="text-soft">Personne n'a encore posté. Lance-toi !</p>}
          <div className="space-y-4">
            {latest.posts.slice(0, 4).map((p) => (
              <PostCard key={p.id} p={p} viewer={viewer} />
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
