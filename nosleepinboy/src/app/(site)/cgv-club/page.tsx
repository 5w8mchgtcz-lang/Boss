import type { Metadata } from "next";
import Link from "next/link";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";
import { LegalPage, V } from "@/components/Legal";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Conditions de l'abonnement au club" };

export default async function CGVClub() {
  const s = await getSettings();
  const price = euros(s.clubPriceCents);
  return (
    <LegalPage title="Conditions de l'abonnement au club" updated="6 décembre 2026">
      <p>
        Les présentes conditions régissent l'abonnement au club « Lance ton business en 24 h » proposé par <b>{s.businessName}</b> (
        <V v={s.legalName} todo="nom et prénom de l'entrepreneur" />, {s.legalStatus}, SIRET <V v={s.siret} todo="SIRET" />, <V v={s.legalAddress} todo="adresse" />),
        ci-après « l'Éditeur », à toute personne qui s'y abonne, ci-après « le Membre ». S'abonner implique l'acceptation de ces conditions.
      </p>

      <h2>1. Ce que comprend l'abonnement</h2>
      <ul>
        <li>L'accès en ligne aux formations publiées dans l'espace membre, y compris celles ajoutées pendant l'abonnement.</li>
        <li>L'accès au fil de discussion, à l'espace Résultats, au classement et au catalogue de récompenses.</li>
        <li>L'Éditeur peut faire évoluer les contenus (ajouts, mises à jour, retraits ponctuels) sans que cela modifie le prix de l'abonnement en cours.</li>
      </ul>

      <h2>2. Prix et paiement</h2>
      <ul>
        <li>L'abonnement coûte {price} TTC par mois ({s.vatMention}). Il est payé par carte bancaire via Stripe, au moment de l'inscription puis chaque mois à la même date.</li>
        <li>Une facture est disponible à chaque paiement.</li>
        <li>En cas d'échec de paiement, de nouvelles tentatives sont faites pendant quelques jours. Sans régularisation, l'accès est suspendu.</li>
        <li>Un changement de prix ne s'applique pas aux abonnements en cours sans information préalable du Membre au moins 30 jours avant, qui peut alors résilier.</li>
      </ul>

      <h2>3. Durée et résiliation</h2>
      <ul>
        <li>L'abonnement est mensuel, sans engagement, et se renouvelle automatiquement chaque mois.</li>
        <li>Le Membre peut le résilier à tout moment depuis son profil (onglet Profil, « Résilier »). La résiliation prend effet à la fin du mois déjà payé ; l'accès reste ouvert jusque-là. Le mois entamé n'est pas remboursé.</li>
      </ul>

      <h2>4. Droit de rétractation</h2>
      <p>
        Le Membre dispose en principe d'un délai de 14 jours pour se rétracter. L'abonnement donnant un accès immédiat à des contenus numériques,
        le Membre qui demande cet accès immédiat donne son accord exprès pour que l'exécution commence avant la fin de ce délai et reconnaît perdre
        son droit de rétractation (article L221-28, 13° du Code de la consommation). Cet accord est recueilli par une case à cocher lors de l'inscription.
      </p>

      <h2>5. Aucun résultat garanti</h2>
      <p>
        Les formations transmettent une méthode et des conseils. Elles ne garantissent aucun revenu ni aucun résultat : ceux-ci dépendent du travail,
        du projet et de la situation de chacun. Les résultats partagés par des membres dans le club n'engagent qu'eux et ne constituent pas une promesse.
      </p>

      <h2>6. Règles de la communauté</h2>
      <ul>
        <li>Respect des autres membres : pas d'insultes, de harcèlement, de discriminations ni de contenus illégaux ou choquants.</li>
        <li>Pas de spam, de démarchage ni de promotion non sollicitée, pas de promesses de gains.</li>
        <li>Le Membre ne publie que des contenus dont il a les droits, et ne publie pas les données personnelles d'autres personnes.</li>
        <li>L'Éditeur peut supprimer tout contenu contraire à ces règles. En cas de manquement grave ou répété, il peut suspendre ou clôturer l'accès du Membre, sans remboursement du mois en cours.</li>
      </ul>

      <h2>7. Points et récompenses</h2>
      <ul>
        <li>Les points récompensent l'activité dans le club. Ils n'ont aucune valeur en argent, ne sont ni remboursables, ni échangeables contre de l'argent, ni transférables.</li>
        <li>Les récompenses sont proposées dans la limite des stocks. Le catalogue et le barème peuvent évoluer. Les points obtenus de manière abusive (spam, comptes multiples) peuvent être retirés.</li>
        <li>Les points restent attachés au compte du Membre, y compris après une résiliation, mais ne peuvent être utilisés que pendant un abonnement actif.</li>
      </ul>

      <h2>8. Propriété des contenus</h2>
      <p>
        Les formations et supports appartiennent à l'Éditeur. Ils sont réservés à l'usage personnel du Membre : il est interdit de les copier, revendre,
        partager ou diffuser, et de partager ses accès. Le Membre reste propriétaire de ce qu'il publie et autorise l'Éditeur à l'afficher dans le club.
      </p>

      <h2>9. Données personnelles</h2>
      <p>
        Les données du Membre (email, prénom, pseudo, activité dans le club) servent à gérer l'abonnement et la communauté. Le pseudo, le niveau et les
        publications sont visibles des autres membres. Voir la <Link href="/confidentialite">politique de confidentialité</Link>.
      </p>

      <h2>10. Contact et litiges</h2>
      <p>
        Pour toute question : <V v={s.contactEmail} todo="email de contact" />. En cas de litige, le Membre peut recourir gratuitement à un médiateur de la
        consommation <span className="todo">[nom et coordonnées du médiateur à compléter]</span>. Les présentes conditions sont soumises au droit français.
      </p>
    </LegalPage>
  );
}
