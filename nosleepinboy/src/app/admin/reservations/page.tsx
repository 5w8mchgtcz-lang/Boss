import Link from "next/link";
import { requireAdmin } from "@/lib/auth";
import { all } from "@/lib/db";
import type { Booking } from "@/lib/bookings";
import { BookingTable, Card } from "@/components/admin";

export const dynamic = "force-dynamic";

const FILTERS: Record<string, [string, string]> = {
  avenir: ["À venir", "status = 'confirmed'"],
  encours: ["En cours", "status = 'picked_up'"],
  terminees: ["Terminées", "status = 'returned'"],
  annulees: ["Annulées", "status IN ('cancelled','conflict')"],
  toutes: ["Toutes", "status NOT IN ('pending','expired')"],
  abandonnees: ["Non payées", "status IN ('pending','expired')"],
};

export default async function Reservations({ searchParams }: { searchParams: Promise<{ f?: string; q?: string }> }) {
  await requireAdmin();
  const { f = "avenir", q = "" } = await searchParams;
  const [, where] = FILTERS[f] ?? FILTERS.avenir;
  const search = q.trim();
  const order = f === "avenir" || f === "encours" ? "start_at ASC" : "start_at DESC";
  const bookings = await all<Booking>(
    `SELECT * FROM bookings WHERE ${where}
     ${search ? "AND (ref LIKE ? OR email LIKE ? OR last_name LIKE ? OR first_name LIKE ? OR phone LIKE ?)" : ""}
     ORDER BY ${order} LIMIT 300`,
    search ? Array(5).fill(`%${search}%`) : [],
  );
  return (
    <div className="space-y-6">
      <h1 className="font-display text-5xl">Réservations</h1>
      <div className="flex flex-wrap items-center gap-2">
        {Object.entries(FILTERS).map(([k, [label]]) => (
          <Link
            key={k}
            href={`/admin/reservations?f=${k}`}
            className={`rounded-full px-4 py-2 text-sm font-semibold ${k === f ? "bg-white text-night" : "bg-white/5 text-soft hover:bg-white/10"}`}
          >
            {label}
          </Link>
        ))}
        <form className="ml-auto">
          <input type="hidden" name="f" value={f} />
          <input name="q" defaultValue={q} placeholder="Rechercher (nom, email, réf., tél.)" className="field !py-2 text-sm md:w-72" />
        </form>
      </div>
      <Card><BookingTable bookings={bookings} /></Card>
    </div>
  );
}
