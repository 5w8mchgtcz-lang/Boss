import type { Metadata } from "next";
import { getSettings } from "@/lib/settings";
import { LegalPage, V } from "@/components/Legal";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Confidentialité & données" };

export default async function Confidentialite() {
  const s = await getSettings();
  return (
    <LegalPage title="Confidentialité & données" updated="5 décembre 2026">
      <p>Responsable du traitement : <V v={s.legalName} todo="nom et prénom" /> ({s.businessName}), joignable à <V v={s.contactEmail} todo="email" />.</p>

      <h2>Données collectées</h2>
      <ul>
        <li><b>Identité et contact</b> : nom, prénom, email, téléphone, adresse, date de naissance (et coordonnées du responsable légal pour un mineur).</li>
        <li><b>Pièce d'identité</b> : copie fournie lors de la réservation.</li>
        <li><b>Réservations et factures</b> : dates, montants, statut de la caution.</li>
        <li><b>Paiement</b> : traité directement par Stripe. Nous ne voyons ni ne stockons jamais le numéro de carte.</li>
        <li><b>Newsletter</b> : ton email, si tu le laisses dans le pop-up du site.</li>
      </ul>

      <h2>Pourquoi ?</h2>
      <ul>
        <li>Exécuter la location (réservation, retrait, caution, facturation) : exécution du contrat.</li>
        <li>Prévenir la fraude et le vol du matériel (vérification d'identité) : intérêt légitime.</li>
        <li>Conserver les factures : obligation légale.</li>
        <li>T'envoyer la newsletter (conseils, nouveautés du club, dispos de la PS5) : ton consentement, que tu peux retirer à tout moment via le lien de désinscription présent dans chaque email.</li>
      </ul>

      <h2>Combien de temps ?</h2>
      <ul>
        <li><b>Pièce d'identité : supprimée automatiquement {s.idRetentionDays} jours après la fin de la location</b> (sauf litige en cours).</li>
        <li>Données de réservation et compte client : 3 ans après la dernière location.</li>
        <li>Factures : 10 ans (obligation comptable).</li>
        <li>Email de la newsletter : jusqu'à ta désinscription, ou 3 ans sans aucune interaction.</li>
      </ul>

      <h2>Qui y a accès ?</h2>
      <p>Uniquement {s.businessName} et ses prestataires techniques, dans la limite de leur mission : Stripe (paiement), Vercel (hébergement), Turso (base de données), Resend (envoi d'emails). Certains sont situés hors de l'Union européenne et encadrés par des clauses contractuelles types. Aucune donnée n'est vendue.</p>

      <h2>Tes droits</h2>
      <p>Tu peux demander l'accès, la rectification, la suppression ou la limitation de tes données, ou t'opposer à leur traitement, en écrivant à <V v={s.contactEmail} todo="email" />. Tu peux aussi saisir la CNIL (cnil.fr).</p>

      <h2>Cookies</h2>
      <p>Le site n'utilise que des cookies strictement nécessaires (connexion à ton espace client). Aucun cookie publicitaire ni de mesure d'audience.</p>
    </LegalPage>
  );
}
