import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";
import { Logo } from "@/components/Logo";
import { PackIcon } from "@/components/Decor";

export const dynamic = "force-dynamic";

const DAY_NAMES = ["", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];

function Section({ id, eyebrow, title, intro, children }: {
  id?: string; eyebrow: string; title: React.ReactNode; intro?: React.ReactNode; children: React.ReactNode;
}) {
  return (
    <section id={id} className="mx-auto max-w-5xl scroll-mt-20 px-5 py-20 md:py-24">
      <p className="eyebrow">[ {eyebrow} ]</p>
      <h2 className="font-display mt-3 text-5xl md:text-6xl">{title}</h2>
      {intro && <p className="mt-4 max-w-2xl text-lg text-soft">{intro}</p>}
      <div className="mt-10">{children}</div>
    </section>
  );
}

export default async function Home() {
  const s = await getSettings();
  const minPrice = Math.min(s.weekdayPriceCents, s.weekendPriceCents);
  const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);
  const weekendLabel = cap(s.weekendDays.map((d) => DAY_NAMES[d]).join(" et "));
  const weekLabel = [1, 2, 3, 4, 5, 6, 7].filter((d) => !s.weekendDays.includes(d)).map((d) => DAY_NAMES[d]);
  const icons: ("console" | "pad" | "hdmi")[] = ["console", "pad", "hdmi"];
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
    ["Qu'est-ce que je dois apporter au retrait ?", "La pièce d'identité envoyée lors de la réservation. On vérifie ensemble le contenu du pack, et c'est parti pour 24 h."],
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
      {/* ─── COUVERTURE ─── */}
      <section className="halo relative overflow-hidden">
        <div className="mx-auto max-w-5xl px-5 pb-16 pt-10 md:pb-24 md:pt-16">
          <div className="frame px-6 pb-12 pt-10 md:px-10 md:pb-16 md:pt-14">
            <span className="frame-b" aria-hidden />
            <Logo size="lg" />
            <h1 className="font-block mt-14 text-[17vw] text-lime sm:text-8xl md:mt-20 md:text-[8.5rem]">Location PS5</h1>
            <p className="font-display mt-5 text-5xl md:text-7xl">
              Joue <em>toute la nuit</em>.
            </p>
            <p className="mt-6 max-w-xl text-lg text-soft">
              {s.packItems.join(", ")} et {s.games.length} jeux installés, chez toi pour 24 h, à partir de{" "}
              <b className="text-white">{euros(minPrice)}</b>. Réservation et paiement en ligne, retrait en point de retrait.
            </p>
            <div className="mt-9 flex flex-col gap-3 sm:flex-row">
              <Link href="/reserver" className="btn-lime rounded-full px-8 py-4 text-center text-lg">
                Réserver ma PS5
              </Link>
              <Link href="#pack" className="pill px-7 py-4 text-center font-semibold text-white hover:bg-lime/10">
                Voir le pack
              </Link>
            </div>
          </div>
          <div className="mt-8 flex flex-wrap gap-2.5">
            {["Choisir", "Payer", "Récupérer", "Jouer 24 h", "Rendre"].map((t) => (
              <span key={t} className="pill px-4 py-2 text-sm text-soft">{t}</span>
            ))}
          </div>
          <p className="eyebrow mt-6 !text-muted">Location · 24 h · Retrait {s.openHour} h–{close} · 7j/7</p>
        </div>
      </section>

      {/* ─── LE PRINCIPE ─── */}
      <Section eyebrow="Avant de commencer" title="Le principe en une phrase." intro={<>Tu choisis ton créneau, tu paies en ligne, tu récupères <b className="text-white">le pack complet</b> au point de retrait et tu le rends <b className="text-white">24 h plus tard</b>, au même endroit.</>}>
        <div className="card rounded-2xl p-6 md:p-8">
          <p className="eyebrow">Ce qui est inclus</p>
          <ul className="mt-5 space-y-4 text-lg">
            {[
              `${s.packItems.join(", ")}.`,
              `${s.games.length} jeux déjà installés : ${s.games.join(", ")}.`,
              "Paiement sécurisé par carte bancaire.",
              "Compte client créé automatiquement : facture, suivi et annulation en ligne.",
              "Un rappel la veille de ton retrait.",
            ].map((t) => (
              <li key={t} className="dot flex items-start">{t}</li>
            ))}
          </ul>
        </div>
        <div className="warn-box mt-6 rounded-2xl p-6">
          <p className="eyebrow !text-danger">À savoir, honnêtement</p>
          <p className="mt-3 text-sm leading-relaxed text-soft">
            Une caution de {euros(s.depositCents)} est bloquée par empreinte bancaire avant le retrait : elle <b className="text-white">n'est pas débitée</b>,
            sauf casse, perte ou gros retard. Une pièce d'identité est demandée à la réservation et supprimée après la location.
          </p>
        </div>
      </Section>

      {/* ─── LE PACK ─── */}
      <Section id="pack" eyebrow="Le pack" title={<>Tout est <em>dans le sac</em>.</>} intro="Tu branches, tu joues. Les jeux sont déjà installés.">
        <div className="grid gap-4 sm:grid-cols-3">
          {s.packItems.map((item, i) => (
            <div key={item} className="card flex items-center gap-4 rounded-2xl p-5">
              <span className="grid h-14 w-14 place-items-center rounded-xl bg-lime-deep text-lime">
                <PackIcon name={icons[i] ?? "console"} />
              </span>
              <span className="text-lg font-semibold">{item}</span>
            </div>
          ))}
        </div>
        <div className="mt-6 overflow-hidden rounded-2xl border border-line">
          <table className="table-lime">
            <thead>
              <tr><th className="w-12">#</th><th>Jeu installé</th></tr>
            </thead>
            <tbody>
              {s.games.map((g, i) => (
                <tr key={g}>
                  <td className="w-12">{i + 1}</td>
                  <td className="!font-semibold !text-white">{g}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      {/* ─── TARIFS ─── */}
      <Section id="tarifs" eyebrow="Tarifs" title="Simple. Par tranche de 24 h.">
        <div className="overflow-hidden rounded-2xl border border-line">
          <table className="table-lime">
            <thead>
              <tr><th>Formule</th><th>Retrait le</th><th className="text-right">Prix / 24 h</th></tr>
            </thead>
            <tbody>
              <tr>
                <td>Semaine</td>
                <td>{cap(weekLabel.join(", "))}</td>
                <td className="text-right font-grotesk text-2xl font-bold !text-white">{euros(s.weekdayPriceCents)}</td>
              </tr>
              <tr>
                <td>Week-end</td>
                <td>{weekendLabel}</td>
                <td className="text-right font-grotesk text-2xl font-bold !text-lime">{euros(s.weekendPriceCents)}</td>
              </tr>
              <tr>
                <td>Caution</td>
                <td>Empreinte bancaire, non débitée</td>
                <td className="text-right font-grotesk text-lg font-semibold">{euros(s.depositCents)}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p className="mt-4 text-sm text-soft">
          Paiement à la réservation. Location de plusieurs jours possible, jusqu'à {s.maxDays} × 24 h : chaque tranche est facturée selon son jour de départ.
        </p>
      </Section>

      {/* ─── COMMENT ÇA MARCHE ─── */}
      <Section id="comment" eyebrow="La méthode" title={<>4 étapes. <em>Zéro</em> prise de tête.</>}>
        <ol className="space-y-4">
          {[
            ["Choisis ton créneau", `Retrait tous les jours de ${s.openHour} h à ${close}, disponibilités en temps réel.`],
            ["Paie en ligne", "Paiement sécurisé. Tu ajoutes ta pièce d'identité une fois, au moment de réserver."],
            ["Récupère le pack", "Au point de retrait choisi, avec ta pièce d'identité. La caution n'est qu'une empreinte."],
            ["Joue 24 h, puis rends", "Même endroit, même heure. La caution est libérée."],
          ].map(([t, d], i) => (
            <li key={t} className="card flex items-center gap-5 rounded-2xl p-5 md:p-6">
              <span className="step-num h-14 w-14 shrink-0 text-2xl">{i + 1}</span>
              <div>
                <p className="eyebrow">[ Étape {i + 1} ]</p>
                <p className="font-display mt-1 text-3xl">{t}.</p>
                <p className="mt-1 text-soft">{d}</p>
              </div>
            </li>
          ))}
        </ol>
        <div className="action-box mt-6 rounded-2xl p-6">
          <p className="font-grotesk text-xs font-bold uppercase tracking-[0.2em]">Action · 2 min</p>
          <p className="mt-2 text-lg">Choisis ton créneau, ajoute ta pièce d'identité et paie. La PS5 est réservée.</p>
          <Link href="/reserver" className="mt-4 inline-block rounded-full bg-night px-6 py-3 font-semibold text-white hover:bg-ink">
            Réserver maintenant →
          </Link>
        </div>
      </Section>

      {/* ─── FAQ ─── */}
      <Section id="faq" eyebrow="Questions" title="Les questions qu'on me pose.">
        <div className="space-y-3">
          {faq.map(([q, a]) => (
            <details key={q} className="card group rounded-2xl px-6 py-4">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-lg font-semibold">
                {q}
                <span className="text-xl text-lime transition-transform group-open:rotate-45">+</span>
              </summary>
              <p className="mt-3 leading-relaxed text-soft">{a}</p>
            </details>
          ))}
        </div>
      </Section>

      {/* ─── FIN ─── */}
      <section className="halo border-t border-line">
        <div className="mx-auto max-w-5xl px-5 py-24">
          <Logo size="lg" />
          <h2 className="font-display mt-12 text-6xl md:text-8xl">
            Ce soir, <em>tu joues</em>.
          </h2>
          <p className="mt-5 max-w-xl text-lg text-soft">
            Le plus dur, c'est de choisir le créneau. Le reste prend deux minutes.
          </p>
          <Link href="/reserver" className="btn-lime mt-8 inline-block rounded-full px-9 py-4 text-lg">Réserver ma PS5</Link>
          {s.instagram && (
            <div className="card mt-14 max-w-xl rounded-2xl p-6">
              <p className="eyebrow">[ Reste dans la boucle ]</p>
              <p className="mt-2 text-soft">
                Suis <a href={s.instagram} target="_blank" rel="noreferrer" className="font-semibold text-white hover:text-lime">@nosleepinboy</a> sur Instagram pour les dispos et les nouveautés.
              </p>
            </div>
          )}
        </div>
      </section>
    </>
  );
}
