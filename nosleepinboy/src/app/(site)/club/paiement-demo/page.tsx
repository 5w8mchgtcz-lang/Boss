import { notFound } from "next/navigation";
import { one } from "@/lib/db";
import { isDemo } from "@/lib/stripe";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";
import { simulateClubPayment } from "../actions";

export const dynamic = "force-dynamic";

export default async function ClubDemoPayment({ searchParams }: { searchParams: Promise<{ t?: string }> }) {
  if (!isDemo()) notFound();
  const { t } = await searchParams;
  const m = t ? await one<{ display_name: string }>("SELECT display_name FROM members WHERE join_token = ?", [t]) : null;
  if (!m) notFound();
  const s = await getSettings();
  return (
    <div className="mx-auto max-w-md px-5 py-16">
      <div className="card rounded-[2rem] p-8">
        <p className="inline-block rounded-full bg-lime px-3 py-1 text-xs font-bold text-night">MODE DÉMO</p>
        <h1 className="font-display mt-4 text-4xl">Abonnement simulé</h1>
        <p className="mt-2 text-sm text-soft">
          Ici s'affichera la page de paiement Stripe une fois tes clés configurées. Aucune carte n'est débitée en démo.
        </p>
        <dl className="mt-6 space-y-2 text-sm">
          <div className="flex justify-between"><dt className="text-muted">Membre</dt><dd className="font-semibold">{m.display_name}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Montant</dt><dd className="font-display text-3xl text-lime">{euros(s.clubPriceCents)} / mois</dd></div>
        </dl>
        <form action={simulateClubPayment} className="mt-8">
          <input type="hidden" name="t" value={t} />
          <button className="btn-lime w-full rounded-full py-4 text-lg font-extrabold">Simuler le paiement</button>
        </form>
      </div>
    </div>
  );
}
