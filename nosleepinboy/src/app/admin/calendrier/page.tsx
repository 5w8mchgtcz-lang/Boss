import Link from "next/link";
import { DateTime } from "luxon";
import { requireAdmin } from "@/lib/auth";
import { all } from "@/lib/db";
import { ZONE, paris, shortDateTime } from "@/lib/format";
import type { Booking } from "@/lib/bookings";
import { Card, Flash } from "@/components/admin";
import { ConfirmButton } from "@/components/ConfirmButton";
import { addBlock, deleteBlock } from "../actions";

export const dynamic = "force-dynamic";

type Block = { id: number; start_at: string; end_at: string; reason: string };

const COLORS: Record<string, string> = {
  confirmed: "bg-cyan/25 text-cyan",
  picked_up: "bg-orange/25 text-orange",
  returned: "bg-[#18c964]/20 text-[#18c964]",
  pending: "bg-white/10 text-soft",
};

export default async function Calendrier({ searchParams }: { searchParams: Promise<{ m?: string; ok?: string; erreur?: string }> }) {
  await requireAdmin();
  const sp = await searchParams;
  const month = (sp.m ? DateTime.fromISO(`${sp.m}-01`, { zone: ZONE }) : DateTime.now().setZone(ZONE)).startOf("month");
  const from = month.startOf("week");
  const to = month.endOf("month").endOf("week");
  const [bookings, blocks] = await Promise.all([
    all<Booking>(
      `SELECT * FROM bookings WHERE status IN ('confirmed','picked_up','returned') AND end_at > ? AND start_at < ? ORDER BY start_at`,
      [from.toUTC().toISO()!, to.toUTC().toISO()!],
    ),
    all<Block>("SELECT * FROM blocks WHERE end_at > ? ORDER BY start_at", [new Date(Date.now() - 30 * 86400_000).toISOString()]),
  ]);

  const days: DateTime[] = [];
  for (let d = from; d <= to; d = d.plus({ days: 1 })) days.push(d);
  const overlaps = (d: DateTime, s: string, e: string) =>
    Date.parse(s) < d.endOf("day").toMillis() && Date.parse(e) > d.startOf("day").toMillis();

  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur ? "Dates invalides." : undefined} />
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="font-display text-5xl capitalize">{month.setLocale("fr").toFormat("LLLL yyyy")}</h1>
        <div className="flex gap-2">
          <Link href={`/admin/calendrier?m=${month.minus({ months: 1 }).toFormat("yyyy-MM")}`} className="glass rounded-full px-4 py-2">←</Link>
          <Link href="/admin/calendrier" className="glass rounded-full px-4 py-2 text-sm">Aujourd'hui</Link>
          <Link href={`/admin/calendrier?m=${month.plus({ months: 1 }).toFormat("yyyy-MM")}`} className="glass rounded-full px-4 py-2">→</Link>
        </div>
      </div>

      <div className="glass overflow-x-auto rounded-3xl p-3">
        <div className="grid min-w-[760px] grid-cols-7 gap-1.5">
          {["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"].map((d) => (
            <div key={d} className="px-2 pb-1 text-xs font-semibold uppercase text-muted">{d}</div>
          ))}
          {days.map((d) => {
            const dayBookings = bookings.filter((b) => overlaps(d, b.start_at, b.end_at));
            const dayBlocks = blocks.filter((b) => overlaps(d, b.start_at, b.end_at));
            const isToday = d.hasSame(DateTime.now().setZone(ZONE), "day");
            return (
              <div key={d.toISODate()} className={`min-h-28 rounded-xl p-2 ${d.month === month.month ? "bg-white/[.04]" : "opacity-40"} ${isToday ? "ring-1 ring-pink" : ""}`}>
                <p className="text-xs font-bold">{d.day}</p>
                <div className="mt-1 space-y-1">
                  {dayBlocks.map((b) => (
                    <div key={`k${b.id}`} className="truncate rounded-md bg-pink/20 px-1.5 py-0.5 text-[11px] text-pink">⛔ {b.reason || "Bloqué"}</div>
                  ))}
                  {dayBookings.map((b) => {
                    const startsToday = paris(b.start_at).hasSame(d, "day");
                    const endsToday = paris(b.end_at).hasSame(d, "day");
                    return (
                      <Link key={b.id} href={`/admin/reservations/${b.id}`} className={`block truncate rounded-md px-1.5 py-0.5 text-[11px] font-semibold ${COLORS[b.status] ?? "bg-white/10"}`}>
                        {startsToday ? `▶ ${paris(b.start_at).toFormat("HH:mm")} ` : endsToday ? `◀ ${paris(b.end_at).toFormat("HH:mm")} ` : "· "}
                        {b.first_name} {b.last_name.slice(0, 1)}.
                      </Link>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
        <p className="mt-3 px-2 text-xs text-muted">▶ retrait · ◀ retour · <span className="text-cyan">confirmée</span> · <span className="text-orange">console dehors</span> · <span className="text-[#18c964]">terminée</span> · <span className="text-pink">bloqué</span></p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="⛔ Bloquer une période (indispo, réparation, vacances…)">
          <form action={addBlock} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div><label className="label">Du</label><input type="datetime-local" name="from" required className="field [color-scheme:dark]" /></div>
              <div><label className="label">Au</label><input type="datetime-local" name="to" required className="field [color-scheme:dark]" /></div>
            </div>
            <input name="reason" placeholder="Motif (visible par toi seul)" className="field" />
            <button className="btn-sunset rounded-full px-5 py-2.5 text-sm font-bold">Bloquer</button>
          </form>
        </Card>
        <Card title="Périodes bloquées">
          {blocks.length === 0 ? (
            <p className="text-sm text-muted">Aucune.</p>
          ) : (
            <ul className="divide-y divide-white/5 text-sm">
              {blocks.map((b) => (
                <li key={b.id} className="flex items-center justify-between gap-3 py-2">
                  <span>{shortDateTime(b.start_at)} → {shortDateTime(b.end_at)}{b.reason && <span className="text-muted"> · {b.reason}</span>}</span>
                  <form action={deleteBlock}>
                    <input type="hidden" name="id" value={b.id} />
                    <ConfirmButton message="Supprimer ce blocage ?" className="text-xs text-pink underline">Supprimer</ConfirmButton>
                  </form>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
