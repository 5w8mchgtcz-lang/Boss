import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";
import { Palm, LightWaves, Stars, PackIcon } from "@/components/Decor";

export const dynamic = "force-dynamic";

const GAME_STYLES = [
  "from-[#ff2e88] via-[#ff7a18] to-[#ffd23f]",
  "from-[#ff3b3b] via-[#b3123a] to-[#3a0b2e]",
  "from-[#3d7bff] via-[#5b2bff] to-[#1a0b3d]",
  "from-[#18c964] via-[#0f8a6a] to-[#0b2a3d]",
  "from-[#b721ff] via-[#21d4fd] to-[#3d7bff]",
];

const DAY_NAMES = ["", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];

export default async function Home() {
  const s = await getSettings();
  const minPrice = Math.min(s.weekdayPriceCents, s.weekendPriceCents);
  const weekendLabel = s.weekendDays.map((d) => DAY_NAMES[d]).join(", ");
  const weekLabel = [1, 2, 3, 4, 5, 6, 7].filter((d) => !s.weekendDays.includes(d)).map((d) => DAY_NAMES[d]);
  const icons: ("console" | "pad" | "hdmi")[] = ["console", "pad", "hdmi"];

  const faq: [string, string][] = [
    [
      "Comment fonctionne la caution ?",
      `C'est une empreinte bancaire de ${euros(s.depositCents)} : le montant est bloqué sur ta carte mais pas débité. Elle est posée quelques jours avant le retrait puis libérée dès le retour de la console en bon état. Elle n'est prélevée (en tout ou partie) qu'en cas de casse, de perte, d'élément manquant ou de gros retard.`,
    ],
    [
      "Je peux annuler ?",
      `Oui, depuis ton espace client. Remboursement intégral jusqu'à ${s.fullRefundHours} h avant l'heure de retrait, ${s.partialRefundPercent} % si tu annules moins de ${s.fullRefundHours} h avant, et plus de remboursement une fois l'heure de retrait passée.`,
    ],
    [
      "Je suis mineur, je peux louer ?",
      "Oui, avec un parent ou responsable légal. Il renseigne ses coordonnées et sa pièce d'identité lors de la réservation, paie avec sa carte et vient au retrait avec toi.",
    ],
    [
      "Qu'est-ce que je dois apporter au retrait ?",
      "La pièce d'identité envoyée lors de la réservation. On vérifie ensemble le contenu du pack, et c'est parti pour 24 h.",
    ],
    [
      "Les jeux sont déjà installés ?",
      `Oui : ${s.games.join(", ")}. Tu branches le câble HDMI sur ta télé et tu joues. Une connexion internet est utile pour le jeu en ligne.`,
    ],
    [
      "À quelle heure je peux récupérer la console ?",
      `Tous les jours, de ${s.openHour} h à ${s.closeHour === 24 ? "minuit" : `${s.closeHour} h`}, au point de retrait choisi. Tu la rends au même endroit, 24 h plus tard à la même heure.`,
    ],
  ];

  return (
    <>
      {/* ─── HERO ─── */}
      <section className="sky noise relative isolate overflow-hidden">
        <Stars />
        <div className="sun absolute left-1/2 top-[50%] -z-0 h-[300px] w-[300px] -translate-x-1/2 -translate-y-1/2 rounded-full md:h-[460px] md:w-[460px]" />
        <LightWaves className="absolute inset-x-0 top-[18%] h-[60%] w-full opacity-80" />
        <div className="absolute inset-x-[-20%] bottom-0 h-[34%]">
          <div className="grid-floor absolute inset-0" />
        </div>
        <Palm className="absolute -left-32 bottom-[6%] h-[48%] opacity-90 md:-left-10 md:h-[70%] lg:left-0" />
        <Palm className="absolute -right-32 bottom-[4%] h-[56%] opacity-90 md:-right-12 md:h-[82%] lg:right-2" flip />
        <Palm className="absolute bottom-[14%] left-[16%] hidden h-[42%] opacity-80 lg:block" flip />

        <div className="relative z-10 mx-auto flex min-h-[calc(100dvh-4rem)] max-w-6xl flex-col items-center justify-center px-5 pb-28 pt-16 text-center">
          <span className="glass mb-6 inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-semibold uppercase tracking-[0.2em] text-soft">
            <span className="h-2 w-2 animate-pulse rounded-full bg-[#18c964]" /> Location de PS5, 7j/7
          </span>
          <h1 className="font-display text-[17vw] leading-[0.86] drop-shadow-[0_6px_0_rgba(7,5,26,.6)] sm:text-[8.5rem] md:text-[10rem]">
            <span className="block text-white">No sleep</span>
            <span className="text-neon block drop-shadow-[0_0_30px_rgba(33,212,253,.35)]">in boy</span>
          </h1>
          <p className="mt-6 max-w-xl text-lg font-semibold text-white [text-shadow:0_2px_12px_rgba(7,5,26,.9)] md:text-xl">{s.tagline}</p>
          <p className="mt-2 text-sm text-white/85 [text-shadow:0_2px_10px_rgba(7,5,26,.9)]">
            PS5, 2 manettes, câble HDMI et {s.games.length} jeux installés, à partir de{" "}
            <b className="text-white">{euros(minPrice)} les 24 h</b>.
          </p>
          <div className="mt-9 flex flex-col items-center gap-3 sm:flex-row">
            <Link href="/reserver" className="btn-sunset rounded-full px-9 py-4 text-lg font-extrabold">
              Réserver ma PS5
            </Link>
            <Link href="#pack" className="glass rounded-full px-7 py-4 font-semibold text-white/90 hover:text-white">
              Voir le pack
            </Link>
          </div>
          <div className="mt-10 flex flex-wrap justify-center gap-x-6 gap-y-2 text-xs font-medium text-soft">
            <span>🔒 Paiement sécurisé</span>
            <span>📍 Retrait en point relais</span>
            <span>💳 Caution par empreinte, non débitée</span>
          </div>
        </div>
      </section>

      {/* ─── PACK ─── */}
      <section id="pack" className="relative mx-auto max-w-6xl scroll-mt-20 px-5 py-24">
        <p className="text-sm font-bold uppercase tracking-[0.25em] text-pink">Le pack</p>
        <h2 className="font-display mt-2 text-5xl md:text-6xl">Tout est dans le sac.</h2>
        <p className="mt-3 max-w-xl text-soft">Tu branches, tu joues. Les jeux sont déjà installés.</p>

        <div className="mt-10 grid gap-4 sm:grid-cols-3">
          {s.packItems.map((item, i) => (
            <div key={item} className="glass flex items-center gap-4 rounded-3xl p-6">
              <span className="grid h-14 w-14 place-items-center rounded-2xl bg-gradient-to-br from-ps/40 to-cyan/20 text-cyan">
                <PackIcon name={icons[i] ?? "console"} />
              </span>
              <span className="text-lg font-bold">{item}</span>
            </div>
          ))}
        </div>

        <h3 className="font-display mt-16 text-3xl">{s.games.length} jeux installés</h3>
        <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-5">
          {s.games.map((g, i) => (
            <div
              key={g}
              className={`group relative aspect-[3/4] overflow-hidden rounded-3xl bg-gradient-to-br ${GAME_STYLES[i % GAME_STYLES.length]} p-5 shadow-[0_20px_60px_-20px_rgba(0,0,0,.8)] transition-transform hover:-translate-y-1`}
            >
              <div className="absolute inset-0 bg-[radial-gradient(circle_at_30%_20%,rgba(255,255,255,.35),transparent_45%)]" />
              <div className="absolute -bottom-6 -right-4 font-display text-[7rem] leading-none text-white/10">{String(i + 1).padStart(2, "0")}</div>
              <div className="relative flex h-full flex-col justify-end">
                <span className="text-[11px] font-bold uppercase tracking-[0.2em] text-white/70">Inclus</span>
                <span className="font-display text-3xl leading-none text-white drop-shadow">{g}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ─── TARIFS ─── */}
      <section id="tarifs" className="relative scroll-mt-20 overflow-hidden border-y border-white/5 bg-night-2 py-24">
        <LightWaves className="pointer-events-none absolute inset-x-0 top-0 h-full w-full opacity-30" />
        <div className="relative mx-auto max-w-6xl px-5">
          <p className="text-sm font-bold uppercase tracking-[0.25em] text-cyan">Tarifs</p>
          <h2 className="font-display mt-2 text-5xl md:text-6xl">Simple. Par tranche de 24 h.</h2>
          <div className="mt-10 grid gap-5 md:grid-cols-2">
            <div className="glass rounded-[2rem] p-8">
              <p className="text-sm font-semibold uppercase tracking-widest text-soft">En semaine</p>
              <p className="font-display mt-3 text-7xl">{euros(s.weekdayPriceCents)}</p>
              <p className="mt-1 text-soft">les 24 h, retrait le {weekLabel.join(", ")}</p>
            </div>
            <div className="relative overflow-hidden rounded-[2rem] bg-gradient-to-br from-pink via-[#c2185b] to-orange p-8 shadow-[0_30px_80px_-30px_rgba(255,46,136,.8)]">
              <span className="absolute right-6 top-6 rounded-full bg-night/30 px-3 py-1 text-xs font-bold uppercase tracking-wider">Week-end</span>
              <p className="text-sm font-semibold uppercase tracking-widest text-white/80">Le week-end</p>
              <p className="font-display mt-3 text-7xl">{euros(s.weekendPriceCents)}</p>
              <p className="mt-1 text-white/85">les 24 h, retrait le {weekendLabel}</p>
            </div>
          </div>
          <p className="mt-6 text-sm text-soft">
            Paiement en ligne à la réservation. Caution de <b className="text-white">{euros(s.depositCents)}</b> par empreinte bancaire
            (non débitée). Location de plusieurs jours possible, jusqu'à {s.maxDays} × 24 h.
          </p>
        </div>
      </section>

      {/* ─── COMMENT ÇA MARCHE ─── */}
      <section id="comment" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-24">
        <p className="text-sm font-bold uppercase tracking-[0.25em] text-orange">Comment ça marche</p>
        <h2 className="font-display mt-2 text-5xl md:text-6xl">4 étapes. 0 prise de tête.</h2>
        <ol className="mt-10 grid gap-4 md:grid-cols-4">
          {[
            ["Choisis ton créneau", `Retrait tous les jours de ${s.openHour} h à minuit, dispo en temps réel.`],
            ["Paie en ligne", "Paiement sécurisé par carte. Ta pièce d'identité est demandée une seule fois, au moment de réserver."],
            ["Récupère le pack", "Au point de retrait choisi, avec ta pièce d'identité. La caution est une simple empreinte."],
            ["Joue 24 h", "Puis rends la console au même endroit. La caution est libérée."],
          ].map(([t, d], i) => (
            <li key={t} className="glass relative rounded-3xl p-6">
              <span className="font-display text-sunset text-6xl leading-none">{i + 1}</span>
              <p className="mt-4 text-lg font-bold">{t}</p>
              <p className="mt-1 text-sm text-soft">{d}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* ─── FAQ ─── */}
      <section id="faq" className="mx-auto max-w-3xl scroll-mt-20 px-5 pb-24">
        <h2 className="font-display text-5xl">FAQ</h2>
        <div className="mt-8 space-y-3">
          {faq.map(([q, a]) => (
            <details key={q} className="glass group rounded-2xl px-6 py-4 open:pb-5">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-semibold">
                {q}
                <span className="text-pink transition-transform group-open:rotate-45">＋</span>
              </summary>
              <p className="mt-3 text-sm leading-relaxed text-soft">{a}</p>
            </details>
          ))}
        </div>
      </section>

      {/* ─── CTA ─── */}
      <section className="sky relative overflow-hidden">
        <div className="sun absolute bottom-[-180px] left-1/2 h-[360px] w-[360px] -translate-x-1/2 rounded-full opacity-90" />
        <Palm className="absolute -left-6 bottom-0 h-[110%] opacity-90" />
        <Palm className="absolute -right-6 bottom-0 h-[120%] opacity-90" flip />
        <div className="relative mx-auto max-w-3xl px-5 py-28 text-center">
          <h2 className="font-display text-6xl md:text-7xl">Ce soir, personne ne dort.</h2>
          <Link href="/reserver" className="btn-sunset mt-8 inline-block rounded-full px-10 py-4 text-lg font-extrabold">
            Réserver maintenant
          </Link>
        </div>
      </section>
    </>
  );
}
