import type { Metadata } from "next";
import { getSettings } from "@/lib/settings";
import { euros, dayRange, weekdayList } from "@/lib/format";
import { LegalPage, V } from "@/components/Legal";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Conditions générales de location" };

export default async function CGL() {
  const s = await getSettings();
  return (
    <LegalPage title="Conditions générales de location" updated="5 décembre 2026">
      <p>
        Les présentes conditions régissent la location de consoles de jeux proposée par <b>{s.businessName}</b> (
        <V v={s.legalName} todo="nom et prénom de l'entrepreneur" />, {s.legalStatus}, SIRET <V v={s.siret} todo="SIRET" />),
        ci-après « le Loueur », à toute personne effectuant une réservation sur ce site, ci-après « le Locataire ».
        Toute réservation implique l'acceptation sans réserve des présentes conditions.
      </p>

      <h2>1. Matériel loué</h2>
      <p>Le pack comprend : {s.packItems.join(", ")}, ainsi que les jeux suivants installés : {s.games.join(", ")}.
        Le matériel est remis propre, testé et en état de fonctionnement. Le Locataire peut vérifier le contenu du pack au moment du retrait.</p>

      <h2>2. Réservation et prix</h2>
      <ul>
        <li>La location est facturée par tranche de 24 heures : {euros(s.weekdayPriceCents)} {dayRange(weekdayList(s.weekendDays))} et {euros(s.weekendPriceCents)} {dayRange(s.weekendDays)}, selon le jour où commence chaque tranche de 24 heures. Il n'y a pas de durée maximale de location. Les prix sont indiqués TTC ({s.vatMention}).</li>
        <li>La réservation n'est ferme qu'après paiement intégral en ligne par carte bancaire. Une facture est envoyée par email.</li>
        <li>Le créneau est bloqué 30 minutes pendant le paiement ; au-delà, il est remis en vente.</li>
      </ul>

      <h2>3. Conditions pour louer</h2>
      <ul>
        <li>Le Locataire doit être majeur. Un mineur peut louer uniquement avec l'accord et la présence d'un parent ou responsable légal, qui fournit sa propre pièce d'identité, paie avec sa carte et se porte garant du matériel et de la caution.</li>
        <li>Une pièce d'identité valide (carte d'identité, passeport ou permis de conduire) est demandée lors de la réservation et doit être présentée au retrait. Le Loueur peut refuser la remise du matériel si l'identité ne correspond pas.</li>
      </ul>

      <h2>4. Retrait et retour</h2>
      <ul>
        <li>Le retrait se fait au point de retrait choisi, à l'heure réservée (entre {s.openHour} h et minuit). Le retour se fait au même endroit, à l'heure prévue.</li>
        <li>En cas de retard de retour supérieur à 1 heure non signalé, chaque tranche de 24 heures entamée est facturée au tarif en vigueur et peut être prélevée sur la caution. <span className="todo">[règle de retard à valider]</span></li>
        <li>Le matériel doit être rendu complet, propre et dans l'état où il a été remis.</li>
      </ul>

      <h2>5. Caution (empreinte bancaire)</h2>
      <ul>
        <li>Une caution de <b>{euros(s.depositCents)}</b> est demandée sous forme d'<b>empreinte bancaire</b> : le montant est bloqué sur la carte du Locataire mais <b>n'est pas débité</b>.</li>
        <li>L'empreinte est posée dans les {s.depositAutoHoldDays} jours précédant le retrait (sa durée de validité bancaire étant limitée à environ 7 jours). Si la banque demande une validation, le Locataire reçoit un lien. Sans caution valide, le matériel n'est pas remis et la location est considérée comme annulée par le Locataire.</li>
        <li>L'empreinte est libérée après le retour du matériel complet et en bon état. Selon les banques, sa disparition du relevé peut prendre quelques jours.</li>
        <li>Tout ou partie de la caution peut être encaissé en cas de casse, dysfonctionnement causé par le Locataire, perte, vol, élément manquant ou retard, sur justificatif (photos, devis ou facture de réparation, prix de remplacement). Le montant retenu est notifié par email avec son motif. Si le préjudice dépasse le montant de la caution, le Loueur peut réclamer la différence.</li>
      </ul>

      <h2>6. Utilisation du matériel</h2>
      <ul>
        <li>Le matériel est réservé à un usage privé et non commercial. La sous-location et le prêt à un tiers hors du foyer sont interdits.</li>
        <li>Il est interdit d'ouvrir la console, de modifier son système, ou d'effectuer des achats avec un moyen de paiement enregistré sur la console. Le Locataire qui se connecte avec ses propres comptes de jeu s'engage à s'en déconnecter avant le retour ; les données laissées sur la console sont effacées.</li>
        <li>Le Locataire est responsable du matériel du retrait jusqu'au retour, y compris en cas de vol.</li>
      </ul>

      <h2>7. Annulation</h2>
      <ul>
        <li>Par le Locataire, depuis son espace client : remboursement à 100 % jusqu'à {s.fullRefundHours} heures avant l'heure de retrait, à {s.partialRefundPercent} % moins de {s.fullRefundHours} heures avant, et aucun remboursement après l'heure de retrait ou en cas d'absence au retrait.</li>
        <li>Par le Loueur (panne, indisponibilité) : remboursement intégral.</li>
        <li>Les remboursements sont effectués sur la carte utilisée, sous 5 à 10 jours ouvrés.</li>
        <li>Droit de rétractation : conformément à l'article L221-28 12° du Code de la consommation, le droit de rétractation ne s'applique pas aux prestations de loisirs fournies à une date déterminée. Les conditions d'annulation ci-dessus s'appliquent à la place. <span className="todo">[à faire valider]</span></li>
      </ul>

      <h2>8. Responsabilité</h2>
      <p>Le Loueur ne saurait être tenu responsable d'une impossibilité d'utilisation liée à l'équipement du Locataire (télévision, connexion internet), ni des contenus en ligne. En cas de panne non imputable au Locataire, le Loueur rembourse la location au prorata ou propose un échange.</p>

      <h2>9. Données personnelles</h2>
      <p>Voir la page <a href="/confidentialite" className="underline">Confidentialité &amp; données</a>.</p>

      <h2>10. Réclamations et médiation</h2>
      <p>Toute réclamation peut être adressée à <V v={s.contactEmail} todo="email de contact" />. En cas de litige non résolu, le Locataire peut recourir gratuitement au médiateur de la consommation : <span className="todo">[nom et site du médiateur, obligatoire]</span>. Plateforme européenne de règlement des litiges : ec.europa.eu/consumers/odr.</p>

      <h2>11. Droit applicable</h2>
      <p>Les présentes conditions sont soumises au droit français.</p>
    </LegalPage>
  );
}
