import type { Metadata } from "next";
import { getSettings } from "@/lib/settings";
import { LegalPage, V } from "@/components/Legal";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mentions légales" };

export default async function MentionsLegales() {
  const s = await getSettings();
  return (
    <LegalPage title="Mentions légales" updated="5 décembre 2026">
      <h2>Éditeur du site</h2>
      <p>
        <b>{s.businessName}</b> : <V v={s.legalName} todo="nom et prénom" />, {s.legalStatus}<br />
        Adresse : <V v={s.legalAddress} todo="adresse (ou domiciliation)" /><br />
        SIRET : <V v={s.siret} todo="SIRET" /><br />
        Email : <V v={s.contactEmail} todo="email" /> · Téléphone : <V v={s.contactPhone} todo="téléphone" /><br />
        {s.vatMention}
      </p>
      <h2>Directeur de la publication</h2>
      <p><V v={s.legalName} todo="nom et prénom" /></p>
      <h2>Hébergement</h2>
      <p>{s.hostName}</p>
      <h2>Paiement</h2>
      <p>Les paiements sont traités par Stripe Payments Europe Ltd. Aucune donnée de carte bancaire n'est stockée par {s.businessName}.</p>
      <h2>Propriété intellectuelle</h2>
      <p>« PS5 » et « PlayStation » sont des marques de Sony Interactive Entertainment. Les noms de jeux cités appartiennent à leurs éditeurs respectifs. {s.businessName} est un service indépendant de location, non affilié à ces sociétés.</p>
    </LegalPage>
  );
}
