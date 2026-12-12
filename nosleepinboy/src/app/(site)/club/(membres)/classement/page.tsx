import type { Metadata } from "next";
import Link from "next/link";
import { leaderboard, requireViewer } from "@/lib/club";
import { LevelTag, MemberAvatar } from "@/components/Club";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Classement" };

export default async function Classement({ searchParams }: { searchParams: Promise<{ periode?: string }> }) {
  const [sp, viewer] = await Promise.all([searchParams, requireViewer()]);
  const period = sp.periode === "total" ? "total" : "mois";
  const rows = await leaderboard(period);
  const month = new Date().toLocaleDateString("fr-FR", { month: "long", timeZone: "Europe/Paris" });
  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-[2.2rem]">Le <em>classement</em></h1>
        <p className="text-soft">Les membres les plus actifs. Le compteur du mois repart à zéro le 1er.</p>
      </div>
      <div className="flex gap-2">
        {[
          ["mois", `Ce mois-ci (${month})`],
          ["total", "Depuis le début"],
        ].map(([k, label]) => (
          <Link key={k} href={`/club/classement?periode=${k}`} className={`rounded-full px-4 py-1.5 text-sm font-semibold ${period === k ? "bg-white text-night" : "bg-white/5 text-soft hover:bg-white/10"}`}>
            {label}
          </Link>
        ))}
      </div>
      <ol className="card divide-y divide-line rounded-[1.6rem]">
        {rows.map((r, i) => (
          <li key={r.customer_id} className={`flex items-center gap-4 px-5 py-3.5 ${r.customer_id === viewer.id ? "bg-lime/[.07]" : ""}`}>
            <span className="w-8 text-center font-grotesk text-lg font-bold text-muted">{["🥇", "🥈", "🥉"][i] ?? i + 1}</span>
            <MemberAvatar name={r.display_name} />
            <div className="min-w-0 flex-1">
              <p className="truncate font-semibold">{r.display_name}{r.customer_id === viewer.id && <span className="text-muted"> (toi)</span>}</p>
              <LevelTag xp={r.xp} />
            </div>
            <span className="font-grotesk text-lg font-bold text-lime">{r.points}</span>
          </li>
        ))}
        {rows.length === 0 && <li className="px-5 py-6 text-center text-soft">Personne n'a encore de points {period === "mois" ? "ce mois-ci" : ""}. La place de n°1 est libre.</li>}
      </ol>
    </div>
  );
}
