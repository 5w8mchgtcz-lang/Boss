import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";
import { Visual } from "@/components/Visual";

export const dynamic = "force-dynamic";

const DAY_NAMES = ["", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];

/** Couleurs des tuiles de jeux : chaque jeu a son néon. */
const TILE = [
  "from-[#ff3fb4] via-[#ff9e3d] to-[#ffd36b]",
  "from-[#8a5cff] to-[#ff3fb4]",
  "from-[#33f0ff] to-[#8a5cff]",
  "from-[#ff9e3d] to-[#ff3fb4]",
  "from-[#33f0ff] via-[#5effa8] to-[#ffd36b]",
  "from-[#ff3fb4] to-[#8a5cff]",
];

function SectionTitle({ kicker, children }: { kicker: string; children: React.ReactNode }) {
  return (
    <div>
      <p className="font-grotesk text-[0.95rem] font-semibold text-lime">{kicker}</p>
      <h2 className="font-display mt-3 text-[2rem] [text-wrap:balance] sm:text-[2.6rem]">{children}</h2>
    </div>
  );
}

export default async function Home() {
  const s = await getSettings();
  const minPrice = Math.min(s.weekdayPriceCents, s.weekendPriceCents);
  const weekendLabel = s.weekendDays.map((d) => DAY_NAMES[d]).join(" et ");
  const weekDays = [1, 2, 3, 4, 5, 6, 7].filter((d) => !s.weekendDays.includes(d));
  const weekLabel = weekDays.length === 5 && weekDays[0] === 1 ? "du lundi au vendredi" : `le ${weekDays.map((d) => DAY_NAMES[d]).join(", ")}`;
  const close = s.closeHour === 24 ? "minuit" : `${s.closeHour} h`;

  const steps = [
    ["Choisis", `Ton jour et ton heure de retrait, entre ${s.openHour} h et ${close}. Les créneaux libres s'affichent en direct.`],
    ["Paie", `En ligne, par carte. La caution de ${euros(s.depositCents)} est une empreinte : bloquée, pas débitée.`],
    ["Récupère", "Le pack complet au point de retrait, avec ta pièce d'identité."],
    ["Joue, rends", "24 h de jeu chez toi, puis tu rends tout au même endroit, à la même heure."],
  ];

  const faq: [string, string][] = [
    [
      "Comment fonctionne la caution ?",
      `C'est une empreinte bancaire de ${euros(s.depositCents)} : le montant est bloqué sur ta carte mais pas débité. Elle est posée quelques jours avant le retrait, puis libérée dès le retour de la console en bon état. Elle n'est prélevée, en tout ou partie, qu'en cas de casse, de perte, d'élément manquant ou de gros retard.`,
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
      "Les jeux sont déjà installés ?",
      `Oui : ${s.games.join(", ")}. Tu branches le câble HDMI sur ta télé et tu joues. Une connexion internet est utile pour le jeu en ligne.`,
    ],
    [
      "À quelle heure je peux récupérer la console ?",
      `Tous les jours, de ${s.openHour} h à ${close}, au point de retrait choisi. Tu la rends au même endroit, 24 h plus tard à la même heure.`,
    ],
  ];

  return (
    <>
      {/* ─── HÉROS ─── */}
      <Visual
        name="console"
        label="Une console de jeu dans un appartement, devant une ville néon au coucher du soleil"
        position="65% center"
        shade="linear-gradient(90deg, rgba(7,5,13,.92) 0%, rgba(7,5,13,.7) 38%, rgba(7,5,13,.1) 75%), linear-gradient(180deg, rgba(7,5,13,0) 60%, rgba(7,5,13,1) 100%)"
        className="relative overflow-hidden"
      >
        <div className="mx-auto flex min-h-[calc(100dvh-4rem)] max-w-6xl flex-col justify-end px-5 pb-14 pt-28 md:justify-center md:pb-24">
          <div className="max-w-[40rem]">
            <span className="pill inline-block px-4 py-1.5 text-[0.85rem]">Location PS5 · 24 h · dès {euros(minPrice)}</span>
            <h1 className="font-display mt-6 text-[2.6rem] leading-[1.02] [text-wrap:balance] sm:text-[4rem]">
              La PS5 chez toi. <em>Toute la nuit.</em>
            </h1>
            <p className="mt-6 max-w-[34rem] text-[1.08rem] leading-[1.6] text-soft sm:text-[1.2rem]">
              {s.packItems.join(", ")} et {s.games.length} jeux installés. Tu réserves, tu paies en ligne, tu récupères le pack et tu joues.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link href="/reserver" className="btn-lime rounded-full px-8 py-4 text-center text-[1.05rem]">
                Réserver ma PS5
              </Link>
              <Link href="#tarifs" className="rounded-full border border-white/20 bg-white/5 px-8 py-4 text-center text-[1.05rem] font-semibold text-white backdrop-blur hover:bg-white/10">
                Voir les prix
              </Link>
            </div>
            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 font-grotesk text-[0.95rem] text-soft">
              <span><b className="text-white">{euros(s.weekdayPriceCents)}</b> en semaine</span>
              <span><b className="text-white">{euros(s.weekendPriceCents)}</b> le week-end</span>
              <span>Retrait <b className="text-white">{s.openHour} h – {close}</b></span>
            </div>
          </div>
        </div>
      </Visual>

      {/* ─── DÉFILÉ DES JEUX ─── */}
      <div className="overflow-hidden border-y border-line bg-night-2 py-4" aria-label={`Jeux inclus : ${s.games.join(", ")}`}>
        <div className="marquee flex w-max gap-10 whitespace-nowrap" aria-hidden>
          {[...s.games, ...s.games, ...s.games, ...s.games].map((g, i) => (
            <span key={i} className="font-block flex items-center gap-10 text-[1.4rem] text-white/90">
              {g}
              <span className="h-2 w-2 rounded-full bg-pink" />
            </span>
          ))}
        </div>
      </div>

      {/* ─── LE PACK ─── */}
      <section id="pack" className="halo scroll-mt-16">
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-5 py-20 md:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] md:py-28">
          <Visual
            name="manette"
            label="Une manette blanche éclairée en néon"
            shade="linear-gradient(180deg, rgba(7,5,13,0) 60%, rgba(7,5,13,.6) 100%)"
            className="glow aspect-square w-full rounded-[28px]"
          />
          <div>
            <SectionTitle kicker="Le pack">Tout est dans le sac. <em>Tu branches, tu joues.</em></SectionTitle>
            <ul className="mt-8 grid gap-3 sm:grid-cols-3">
              {s.packItems.map((p) => (
                <li key={p} className="card rounded-2xl px-4 py-4 font-grotesk text-[1rem] font-semibold text-white">{p}</li>
              ))}
            </ul>
            <p className="mt-8 font-grotesk text-[0.95rem] font-semibold text-soft">{s.games.length} jeux déjà installés</p>
            <ul className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">
              {s.games.map((g, i) => (
                <li key={g} className={`relative flex aspect-[4/3] items-end overflow-hidden rounded-2xl bg-gradient-to-br p-3 ${TILE[i % TILE.length]}`}>
                  <span className="absolute inset-0 bg-[linear-gradient(180deg,rgba(7,5,13,0)_30%,rgba(7,5,13,.75)_100%)]" />
                  <span className="font-block relative text-[1.15rem] leading-none text-white">{g}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* ─── COMMENT ÇA MARCHE ─── */}
      <section id="comment" className="scroll-mt-16 border-t border-line">
        <div className="mx-auto max-w-6xl px-5 py-20 md:py-28">
          <div className="grid items-end gap-10 md:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
            <SectionTitle kicker="Comment ça marche">Réservé en deux minutes. <em>Récupéré le soir même.</em></SectionTitle>
            <p className="text-[1.05rem] leading-[1.6] text-soft">
              Une seule console : un créneau réservé disparaît du calendrier pour tout le monde. Les week-ends partent vite.
            </p>
          </div>
          <div className="mt-12 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <ol className="grid gap-3 sm:grid-cols-2">
              {steps.map(([t, d], i) => (
                <li key={t} className="card rounded-2xl p-5">
                  <span className="font-display text-[2.2rem] leading-none text-lime">{i + 1}</span>
                  <p className="mt-4 font-grotesk text-[1.15rem] font-bold text-white">{t}</p>
                  <p className="mt-2 text-[0.95rem] leading-relaxed text-soft">{d}</p>
                </li>
              ))}
            </ol>
            <Visual
              name="remise"
              label="La remise du sac contenant la console, la nuit sous les néons"
              shade="linear-gradient(180deg, rgba(7,5,13,0) 55%, rgba(7,5,13,.85) 100%)"
              className="relative min-h-[320px] overflow-hidden rounded-[28px]"
            >
              <p className="absolute bottom-5 left-5 right-5 font-grotesk text-[1rem] text-white">
                Retrait au point choisi, <b>tous les jours de {s.openHour} h à {close}</b>.
              </p>
            </Visual>
          </div>
        </div>
      </section>

      {/* ─── TARIFS ─── */}
      <section id="tarifs" className="halo scroll-mt-16 border-t border-line">
        <div className="mx-auto max-w-6xl px-5 py-20 md:py-28">
          <SectionTitle kicker="Les prix">Un prix par 24 h. <em>Rien de caché.</em></SectionTitle>
          <div className="mt-12 grid gap-4 md:grid-cols-3">
            <div className="card rounded-[24px] p-7">
              <p className="font-grotesk text-[1rem] font-semibold text-soft">En semaine</p>
              <p className="font-display mt-3 text-[3.2rem] leading-none">{euros(s.weekdayPriceCents)}</p>
              <p className="mt-3 text-[0.95rem] text-muted">les 24 h, retrait {weekLabel}</p>
            </div>
            <div className="glow rounded-[24px] bg-ink p-7">
              <p className="font-grotesk text-[1rem] font-semibold text-lime">Le week-end</p>
              <p className="font-display mt-3 text-[3.2rem] leading-none">{euros(s.weekendPriceCents)}</p>
              <p className="mt-3 text-[0.95rem] text-muted">les 24 h, retrait le {weekendLabel}</p>
            </div>
            <div className="card rounded-[24px] p-7">
              <p className="font-grotesk text-[1rem] font-semibold text-soft">Caution</p>
              <p className="font-display mt-3 text-[3.2rem] leading-none">{euros(s.depositCents)}</p>
              <p className="mt-3 text-[0.95rem] text-muted">empreinte bancaire, bloquée mais pas débitée</p>
            </div>
          </div>
          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <div className="card rounded-[24px] p-7">
              <p className="font-grotesk text-[1.05rem] font-bold text-white">Annulation</p>
              <ul className="mt-4 space-y-2.5 text-[1rem] text-soft">
                <li className="dot flex items-start">100 % remboursé jusqu'à {s.fullRefundHours} h avant le retrait.</li>
                <li className="dot flex items-start">{s.partialRefundPercent} % remboursé moins de {s.fullRefundHours} h avant.</li>
                <li className="dot flex items-start">Plus de remboursement après l'heure de retrait.</li>
              </ul>
            </div>
            <div className="warn-box rounded-[24px] p-7">
              <p className="font-grotesk text-[1.05rem] font-bold text-danger">À savoir</p>
              <p className="mt-4 text-[1rem] leading-relaxed text-soft">
                Une pièce d'identité est demandée à la réservation, puis supprimée {s.idRetentionDays} jours après la location.
                La console ne se prête pas et ne se sous-loue pas. Casse, perte ou gros retard peuvent être prélevés sur la caution.
              </p>
            </div>
          </div>
          <p className="mt-6 text-[0.95rem] text-muted">Tu peux louer jusqu'à {s.maxDays} × 24 h d'affilée.</p>
        </div>
      </section>

      {/* ─── LA NUIT ─── */}
      <Visual
        name="salon"
        label="Deux amis jouent sur un canapé, la télé éclaire la pièce"
        shade="linear-gradient(180deg, rgba(7,5,13,1) 0%, rgba(7,5,13,.25) 30%, rgba(7,5,13,.35) 65%, rgba(7,5,13,1) 100%)"
        className="relative"
      >
        <div className="mx-auto flex min-h-[78dvh] max-w-6xl flex-col items-center justify-center px-5 py-24 text-center">
          <h2 className="font-display text-[2.4rem] leading-[1.04] [text-wrap:balance] sm:text-[3.8rem]">
            Ce soir, <em>c'est toi</em> qui tiens la manette.
          </h2>
          <Link href="/reserver" className="btn-lime mt-10 rounded-full px-9 py-4 text-[1.05rem]">Réserver ma PS5</Link>
        </div>
      </Visual>

      {/* ─── FAQ ─── */}
      <section id="faq" className="scroll-mt-16">
        <div className="mx-auto max-w-3xl px-5 py-20 md:py-28">
          <SectionTitle kicker="Questions">Ce qu'on me demande.</SectionTitle>
          <div className="mt-10 space-y-3">
            {faq.map(([q, a]) => (
              <details key={q} className="card group rounded-2xl px-6 py-4">
                <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-4 text-[1.05rem] font-semibold text-white">
                  {q}
                  <span className="font-grotesk text-xl text-lime transition-transform group-open:rotate-45">+</span>
                </summary>
                <p className="mt-3 leading-relaxed text-soft">{a}</p>
              </details>
            ))}
          </div>
          {s.instagram && (
            <p className="mt-10 text-center text-[1.05rem] text-soft">
              Dispos, nouveautés, jeux ajoutés : suis{" "}
              <a href={s.instagram} target="_blank" rel="noreferrer" className="font-semibold text-white underline decoration-pink underline-offset-4 hover:text-lime">
                @nosleepinboy
              </a>{" "}
              sur Instagram.
            </p>
          )}
        </div>
      </section>
    </>
  );
}
