import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { currentCustomer } from "@/lib/auth";
import { getSettings } from "@/lib/settings";
import { euros } from "@/lib/format";
import { getMember, getViewer } from "@/lib/club";
import { JoinForm } from "@/components/ClubClient";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Rejoindre le club" };

export default async function Rejoindre({ searchParams }: { searchParams: Promise<{ annule?: string }> }) {
  const sp = await searchParams;
  const v = await getViewer();
  if (v?.kind === "member") redirect("/club");
  const [s, me] = await Promise.all([getSettings(), currentCustomer()]);
  const m = me ? await getMember(me.id) : null;
  const price = euros(s.clubPriceCents);

  return (
    <div className="halo">
      <div className="mx-auto max-w-lg px-5 py-14">
        <div className="card rounded-[2rem] p-7 sm:p-8">
          <p className="font-grotesk text-[0.95rem] font-semibold text-lime">Le club Nosleepinboy</p>
          <h1 className="font-display mt-2 text-[2rem] leading-tight">Rejoins <em>le club.</em></h1>
          <ul className="mt-4 space-y-1.5 text-[0.97rem] text-soft">
            <li>✓ Toutes les formations, et celles qui arrivent</li>
            <li>✓ Le fil de discussion et l'espace Résultats</li>
            <li>✓ Des points à échanger contre des récompenses</li>
            <li>✓ {price} par mois, sans engagement</li>
          </ul>
          {sp.annule && (
            <p className="mt-5 rounded-xl border border-sun/40 bg-sun/10 px-4 py-2.5 text-sm text-sun">Paiement annulé : rien n'a été prélevé. Tu peux réessayer quand tu veux.</p>
          )}
          <div className="mt-6">
            <JoinForm email={me?.email} firstName={me?.first_name ?? undefined} pseudo={m?.display_name} price={price} />
          </div>
        </div>
        <p className="mt-6 text-center text-sm text-muted">
          Déjà membre ? <Link href="/compte" className="font-semibold text-white underline">Connecte-toi</Link>
        </p>
      </div>
    </div>
  );
}
