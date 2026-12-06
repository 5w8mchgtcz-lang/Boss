import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";
import { Logo } from "@/components/Logo";

export const dynamic = "force-dynamic";

const DAY_NAMES = ["", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];
const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);

/** Une « page » du document : même gabarit que le PDF PROTOCOLE (colonne, pied de page numéroté). */
function DocPage({ id, n, children }: { id?: string; n: number; children: React.ReactNode }) {
  return (
    <section id={id} className="scroll-mt-16 border-t border-line/60">
      <div className="mx-auto max-w-[650px] px-6 pb-10 pt-16 md:px-0 md:pt-20">
        {children}
        <div className="doc-foot mt-16 flex justify-between">
          <span>Location · nosleepinboy</span>
          <span>{n}</span>
        </div>
      </div>
    </section>
  );
}

function StepHead({ n, title }: { n: number; title: React.ReactNode }) {
  return (
    <div className="flex items-center gap-5">
      <span className="step-num h-[5.2rem] w-[5.2rem] shrink-0 text-[2.33rem] leading-none">{n}</span>
      <div>
        <p className="eyebrow">[ Étape {n} ]</p>
        <h2 className="font-display mt-1 text-[2.6rem] md:text-[2.85rem]">{title}</h2>
      </div>
    </div>
  );
}

function Action({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="action-box mt-8 rounded-[14px] px-6 py-5">
      <p className="font-grotesk text-[0.78rem] font-semibold uppercase tracking-[0.2em]">{label}</p>
      <div className="mt-2 text-[1.08rem] leading-relaxed">{children}</div>
    </div>
  );
}

function Warn({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="warn-box mt-6 rounded-[14px] px-6 py-5">
      <p className="eyebrow !text-danger">{label}</p>
      <p className="mt-3 text-[0.95rem] leading-relaxed text-muted">{children}</p>
    </div>
  );
}

export default async function Home() {
  const s = await getSettings();
  const minPrice = Math.min(s.weekdayPriceCents, s.weekendPriceCents);
  const weekendLabel = cap(s.weekendDays.map((d) => DAY_NAMES[d]).join(" et "));
  const weekLabel = cap([1, 2, 3, 4, 5, 6, 7].filter((d) => !s.weekendDays.includes(d)).map((d) => DAY_NAMES[d]).join(", "));
  const close = s.closeHour === 24 ? "minuit" : `${s.closeHour} h`;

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
      {/* ─── COUVERTURE (page 1 du PROTOCOLE) ─── */}
      <section className="halo">
        <div className="mx-auto flex min-h-[calc(100dvh-4rem)] max-w-[650px] flex-col px-6 pb-14 pt-12 md:px-0 md:pt-16">
          <div className="frame pb-14">
            <span className="frame-b" aria-hidden />
            <Logo size="lg" />
            <h1 className="font-block mt-24 text-[3.4rem] leading-[0.95] text-lime sm:text-[4.67rem]">Location PS5</h1>
            <p className="font-display mt-8 text-[2.7rem] leading-[1.05] sm:text-[3.67rem]">
              Joue <em>toute la nuit</em>.
            </p>
            <p className="mt-6 max-w-[33rem] text-[1.08rem] leading-[1.55] text-soft sm:text-[1.3rem]">
              {s.packItems.join(", ")} et {s.games.length} jeux installés : la PS5 chez toi pour 24 h, réservée et payée en ligne, à partir de {euros(minPrice)}.
            </p>
          </div>

          <div className="mt-auto pt-16">
            <div className="flex flex-wrap gap-2.5">
              {["Choisir", "Payer", "Récupérer", "Jouer", "Rendre"].map((t) => (
                <span key={t} className="pill px-5 py-2.5 text-[0.85rem]">{t}</span>
              ))}
            </div>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:items-center">
              <Link href="/reserver" className="btn-lime rounded-full px-8 py-4 text-center text-[1.05rem]">
                Réserver ma PS5
              </Link>
              <p className="doc-foot sm:ml-4">La location · 24 h · Dès {euros(minPrice)}</p>
            </div>
          </div>
        </div>
      </section>

      {/* ─── AVANT DE COMMENCER (page 2) ─── */}
      <DocPage n={2}>
        <p className="eyebrow">[ Avant de commencer ]</p>
        <h2 className="font-display mt-3 text-[2.6rem] md:text-[2.85rem]">Le principe en une phrase.</h2>
        <p className="mt-5 text-[1.1rem] leading-[1.6]">
          Tu choisis ton créneau, tu paies en ligne, tu récupères <b>le pack complet</b> au point de retrait et tu le rends <b>24 h plus tard</b>, au même endroit.
        </p>

        <div className="card mt-8 rounded-[14px] px-6 py-6">
          <p className="eyebrow">Ce qui est inclus</p>
          <ul className="mt-5 space-y-4 text-[1.08rem]">
            {[
              ...s.packItems.map((p) => `${p}.`),
              `${s.games.length} jeux déjà installés : ${s.games.join(", ")}.`,
              "Un compte client créé automatiquement : facture, suivi et annulation en ligne.",
            ].map((t) => (
              <li key={t} className="dot flex items-start">{t}</li>
            ))}
          </ul>
        </div>

        <p className="subhead mt-10">La location en 4 étapes</p>
        <ol className="mt-4 grid gap-x-10 gap-y-3 text-[1.08rem] sm:grid-cols-2">
          {["Choisir le créneau", "Payer en ligne", "Récupérer le pack", "Jouer 24 h, puis rendre"].map((t, i) => (
            <li key={t}><b>{i + 1}.</b> {t}</li>
          ))}
        </ol>

        <Warn label="À savoir, honnêtement">
          Une caution de {euros(s.depositCents)} est bloquée par empreinte bancaire avant le retrait : elle n'est pas débitée, sauf casse, perte ou gros retard.
          Une pièce d'identité est demandée à la réservation et supprimée {s.idRetentionDays} jours après la location.
        </Warn>
      </DocPage>

      {/* ─── ÉTAPE 1 : CRÉNEAU ─── */}
      <DocPage id="comment" n={3}>
        <StepHead n={1} title="Choisir ton créneau." />
        <p className="mt-6 text-[1.1rem] leading-[1.6]">
          La console se récupère <b>tous les jours de {s.openHour} h à {close}</b>, et se rend au même endroit <b>24 h plus tard</b>, à la même heure.
        </p>
        <p className="subhead mt-8">En 4 gestes</p>
        <ul className="mt-4 space-y-3.5 text-[1.08rem]">
          {[
            "Choisis la durée : 24 h, ou plusieurs jours d'affilée.",
            "Choisis le jour dans le calendrier : les dates libres sont affichées en temps réel.",
            "Choisis l'heure de retrait.",
            "Choisis ton point de retrait.",
          ].map((t) => (
            <li key={t} className="check flex items-start">{t}</li>
          ))}
        </ul>
        <div className="card mt-8 rounded-[14px] px-6 py-6">
          <p className="eyebrow">Bon à savoir</p>
          <p className="mt-3 text-[1.08rem] leading-[1.6]">
            Il y a une seule console : un créneau réservé disparaît du calendrier pour tout le monde. Les week-ends partent <b>vite</b>.
          </p>
        </div>
      </DocPage>

      {/* ─── ÉTAPE 2 : LE PACK ─── */}
      <DocPage id="pack" n={4}>
        <StepHead n={2} title="Ce que tu reçois." />
        <p className="mt-6 text-[1.1rem] leading-[1.6]">Tu branches, tu joues. Les jeux sont <b>déjà installés</b>.</p>
        <div className="mt-8 overflow-hidden rounded-[2px]">
          <table className="table-lime">
            <thead>
              <tr><th className="w-16">#</th><th>Dans le sac</th></tr>
            </thead>
            <tbody>
              {[...s.packItems, ...s.games.map((g) => `Jeu : ${g}`)].map((item, i) => (
                <tr key={item}>
                  <td>{i + 1}</td>
                  <td className="!font-normal">{item}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </DocPage>

      {/* ─── ÉTAPE 3 : TARIFS ─── */}
      <DocPage id="tarifs" n={5}>
        <StepHead n={3} title="Payer en ligne." />
        <p className="mt-6 text-[1.1rem] leading-[1.6]">
          Le prix se compte <b>par tranche de 24 h</b>, selon le jour du retrait. Tout se paie à la réservation.
        </p>
        <div className="mt-8 overflow-hidden rounded-[2px]">
          <table className="table-lime">
            <thead>
              <tr><th>Ligne</th><th>Retrait le</th><th className="!text-right">Prix</th></tr>
            </thead>
            <tbody>
              <tr><td>Semaine, 24 h</td><td className="!font-normal">{weekLabel}</td><td className="text-right">{euros(s.weekdayPriceCents)}</td></tr>
              <tr><td>Week-end, 24 h</td><td className="!font-normal">{weekendLabel}</td><td className="text-right">{euros(s.weekendPriceCents)}</td></tr>
              <tr><td>Caution (empreinte)</td><td className="!font-normal">Bloquée, non débitée</td><td className="text-right">{euros(s.depositCents)}</td></tr>
              <tr className="bg-[#1b2413]"><td>= À payer pour 24 h</td><td /><td className="text-right">dès {euros(minPrice)}</td></tr>
            </tbody>
          </table>
        </div>
        <div className="card mt-8 rounded-[14px] px-6 py-6">
          <p className="eyebrow">Ce que ça veut dire</p>
          <p className="mt-3 text-[1.08rem] leading-[1.6]">
            Tu paies la location, <b>et rien d'autre</b> si la console revient en bon état. Tu peux louer jusqu'à {s.maxDays} × 24 h d'affilée.
          </p>
        </div>
        <p className="subhead mt-10">Annulation</p>
        <ul className="mt-4 space-y-3.5 text-[1.08rem]">
          <li className="dot flex items-start">100 % remboursé jusqu'à {s.fullRefundHours} h avant le retrait.</li>
          <li className="dot flex items-start">{s.partialRefundPercent} % remboursé moins de {s.fullRefundHours} h avant.</li>
          <li className="dot flex items-start">Plus de remboursement après l'heure de retrait.</li>
        </ul>
      </DocPage>

      {/* ─── ÉTAPE 4 : RETRAIT ─── */}
      <DocPage n={6}>
        <StepHead n={4} title="Récupérer, jouer, rendre." />
        <p className="mt-6 text-[1.1rem] leading-[1.6]">Le jour J, tout se passe au <b>point de retrait</b> choisi.</p>
        <p className="subhead mt-8">Checklist du jour J</p>
        <ul className="mt-4 space-y-3.5 text-[1.08rem]">
          {[
            "Ta pièce d'identité (celle envoyée à la réservation).",
            "Un parent ou responsable légal si tu as moins de 18 ans.",
            "On vérifie ensemble le contenu du pack.",
            "Tu rends tout au même endroit, 24 h plus tard.",
          ].map((t) => (
            <li key={t} className="check flex items-start">{t}</li>
          ))}
        </ul>
        <Warn label="Reste dans les règles">
          La console ne se prête pas et ne se sous-loue pas. Ne l'ouvre pas, ne modifie pas son système et déconnecte tes comptes avant de la rendre.
          Casse, perte ou retard peuvent être prélevés sur la caution.
        </Warn>
        <Action label="Action · 2 min">
          Choisis ton créneau, ajoute ta pièce d'identité et paie : la PS5 est à toi pour 24 h.
          <div className="mt-4">
            <Link href="/reserver" className="inline-block rounded-full bg-on-lime px-6 py-3 font-semibold text-white hover:bg-black">Réserver maintenant →</Link>
          </div>
        </Action>
      </DocPage>

      {/* ─── FAQ ─── */}
      <DocPage id="faq" n={7}>
        <p className="eyebrow">[ Questions ]</p>
        <h2 className="font-display mt-3 text-[2.6rem] md:text-[2.85rem]">Ce qu'on me demande.</h2>
        <div className="mt-8 space-y-3">
          {faq.map(([q, a]) => (
            <details key={q} className="card group rounded-[14px] px-6 py-4">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-[1.1rem] font-semibold text-white">
                {q}
                <span className="font-grotesk text-xl text-lime transition-transform group-open:rotate-45">+</span>
              </summary>
              <p className="mt-3 leading-relaxed text-soft">{a}</p>
            </details>
          ))}
        </div>
      </DocPage>

      {/* ─── FIN (dernière page du PROTOCOLE) ─── */}
      <section className="halo">
        <div className="mx-auto flex min-h-[80dvh] max-w-[650px] flex-col px-6 pb-14 pt-24 md:px-0">
          <Logo size="lg" />
          <h2 className="font-display mt-14 text-[3.2rem] leading-[1.02] sm:text-[4.5rem]">
            Prêt ? <em>Ce soir</em>
            <br />
            tu joues.
          </h2>
          <p className="mt-6 max-w-[33rem] text-[1.08rem] leading-[1.55] text-soft sm:text-[1.3rem]">
            Le plus dur, c'est de choisir le créneau. Le reste prend deux minutes.
          </p>
          <div className="mt-8">
            <Link href="/reserver" className="btn-lime inline-block rounded-full px-8 py-4 text-[1.05rem]">Réserver ma PS5</Link>
          </div>
          {s.instagram && (
            <div className="card mt-auto rounded-[14px] px-6 py-6">
              <p className="eyebrow">[ Reste dans la boucle ]</p>
              <p className="mt-2 text-[1.1rem]">
                Suis <a href={s.instagram} target="_blank" rel="noreferrer" className="font-semibold text-white hover:text-lime">@nosleepinboy</a> sur Instagram : dispos, nouveautés, jeux ajoutés.
              </p>
            </div>
          )}
        </div>
      </section>
    </>
  );
}
