import Link from "next/link";
import { euros, shortDateTime, STATUS_LABELS, DEPOSIT_LABELS } from "@/lib/format";
import type { Booking } from "@/lib/bookings";

const STATUS_COLORS: Record<string, string> = {
  pending: "bg-white/10 text-soft",
  confirmed: "bg-cyan/15 text-cyan",
  picked_up: "bg-orange/20 text-orange",
  returned: "bg-[#18c964]/15 text-[#18c964]",
  cancelled: "bg-pink/15 text-pink",
  expired: "bg-white/5 text-muted",
  conflict: "bg-pink/15 text-pink",
};

const DEPOSIT_COLORS: Record<string, string> = {
  none: "text-muted",
  held: "text-[#18c964]",
  action_required: "text-sun",
  released: "text-muted",
  captured: "text-orange",
  expired: "text-pink",
  failed: "text-pink",
};

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-bold ${STATUS_COLORS[status] ?? "bg-white/10"}`}>
      {STATUS_LABELS[status] ?? status}
    </span>
  );
}

export function DepositBadge({ status }: { status: string }) {
  return <span className={`whitespace-nowrap text-xs font-semibold ${DEPOSIT_COLORS[status] ?? ""}`}>● {DEPOSIT_LABELS[status] ?? status}</span>;
}

export function Flash({ ok, erreur }: { ok?: string; erreur?: string }) {
  if (!ok && !erreur) return null;
  return (
    <p
      className={`mb-6 rounded-2xl border px-5 py-3 text-sm ${
        erreur ? "border-pink/40 bg-pink/10 text-pink" : "border-[#18c964]/40 bg-[#18c964]/10 text-[#18c964]"
      }`}
    >
      {erreur || (ok === "1" ? "Enregistré." : ok)}
    </p>
  );
}

export function BookingTable({ bookings, empty = "Aucune réservation." }: { bookings: Booking[]; empty?: string }) {
  if (!bookings.length) return <p className="py-6 text-sm text-muted">{empty}</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[720px] text-left text-sm">
        <thead className="text-xs uppercase tracking-wider text-muted">
          <tr>
            <th className="py-2 pr-3">Réf.</th>
            <th className="py-2 pr-3">Client</th>
            <th className="py-2 pr-3">Retrait</th>
            <th className="py-2 pr-3">Retour</th>
            <th className="py-2 pr-3">Montant</th>
            <th className="py-2 pr-3">Statut</th>
            <th className="py-2">Caution</th>
          </tr>
        </thead>
        <tbody>
          {bookings.map((b) => (
            <tr key={b.id} className="border-t border-white/5 hover:bg-white/[.03]">
              <td className="py-3 pr-3 font-semibold">
                <Link href={`/admin/reservations/${b.id}`} className="hover:text-pink">{b.ref}</Link>
                {b.demo ? <span className="ml-1 text-[10px] text-sun">démo</span> : null}
              </td>
              <td className="py-3 pr-3">
                <Link href={`/admin/reservations/${b.id}`}>{b.first_name} {b.last_name}</Link>
                {b.is_minor ? <span className="ml-1 text-[10px] font-bold text-sun">MINEUR</span> : null}
                <div className="text-xs text-muted">{b.phone}</div>
              </td>
              <td className="py-3 pr-3">{shortDateTime(b.start_at)}</td>
              <td className="py-3 pr-3">{shortDateTime(b.end_at)}</td>
              <td className="py-3 pr-3">{euros(b.price_cents)}</td>
              <td className="py-3 pr-3"><StatusBadge status={b.status} /></td>
              <td className="py-3"><DepositBadge status={b.deposit_status} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Card({ title, children, className = "" }: { title?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <section className={`glass rounded-3xl p-6 ${className}`}>
      {title && <h2 className="mb-4 text-lg font-bold">{title}</h2>}
      {children}
    </section>
  );
}
