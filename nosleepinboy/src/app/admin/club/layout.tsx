import Link from "next/link";
import { requireAdmin } from "@/lib/auth";

export default async function AdminClubLayout({ children }: { children: React.ReactNode }) {
  await requireAdmin();
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        {[
          ["/admin/club", "Membres & demandes"],
          ["/admin/club/formations", "Formations"],
          ["/admin/club/recompenses", "Récompenses"],
          ["/club", "Ouvrir le club ↗"],
        ].map(([href, label]) => (
          <Link key={href} href={href} className="rounded-full bg-white/5 px-4 py-2 font-semibold text-soft hover:bg-white/10 hover:text-white">
            {label}
          </Link>
        ))}
      </div>
      {children}
    </div>
  );
}
