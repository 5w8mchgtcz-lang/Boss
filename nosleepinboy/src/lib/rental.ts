import "server-only";
import { DateTime } from "luxon";
import { all } from "./db";
import { ZONE } from "./format";
import { maxDuration, type Settings } from "./settings";

export type Interval = { start: number; end: number; kind: "booking" | "block"; id: number };

/** Prix d'une location : chaque tranche de 24 h est facturée selon le jour où elle commence. */
export function priceFor(startLocal: DateTime, days: number, s: Settings): number {
  let total = 0;
  for (let i = 0; i < days; i++) {
    // -1 min : un retrait à minuit compte pour le jour qui se termine (vendredi minuit = vendredi soir)
    const day = startLocal.plus({ days: i }).minus({ minutes: 1 });
    total += s.weekendDays.includes(day.weekday) ? s.weekendPriceCents : s.weekdayPriceCents;
  }
  return total;
}

/** Créneaux de retrait proposés pour une date (AAAA-MM-JJ), de openHour à closeHour inclus. */
export function slotsForDate(date: string, s: Settings): DateTime[] {
  const base = DateTime.fromISO(date, { zone: ZONE }).startOf("day");
  const out: DateTime[] = [];
  for (let m = s.openHour * 60; m <= s.closeHour * 60; m += s.slotMinutes) {
    out.push(base.plus({ minutes: m }));
  }
  return out;
}

/** Une heure de retrait demandée fait-elle partie des créneaux ? */
export function isValidSlot(startLocal: DateTime, s: Settings): boolean {
  // un retrait à minuit appartient au jour précédent
  const serviceDay = startLocal.minus({ minutes: 1 }).toISODate()!;
  return slotsForDate(serviceDay, s).some((d) => d.toMillis() === startLocal.toMillis());
}

export async function busyIntervals(fromIso: string, toIso: string, excludeBookingId?: number): Promise<Interval[]> {
  const now = new Date().toISOString();
  const bookings = await all<{ id: number; start_at: string; end_at: string }>(
    `SELECT id, start_at, end_at FROM bookings
     WHERE end_at > ? AND start_at < ?
       AND (status IN ('confirmed', 'picked_up') OR (status = 'pending' AND hold_expires_at > ?))
       AND id != ?`,
    [fromIso, toIso, now, excludeBookingId ?? -1],
  );
  const blocks = await all<{ id: number; start_at: string; end_at: string }>(
    `SELECT id, start_at, end_at FROM blocks WHERE end_at > ? AND start_at < ?`,
    [fromIso, toIso],
  );
  return [
    ...bookings.map((b) => ({ id: b.id, kind: "booking" as const, start: Date.parse(b.start_at), end: Date.parse(b.end_at) })),
    ...blocks.map((b) => ({ id: b.id, kind: "block" as const, start: Date.parse(b.start_at), end: Date.parse(b.end_at) })),
  ];
}

/** Vérifie qu'une console est libre sur [start, end) en tenant compte du battement entre deux locations. */
export function isFree(start: number, end: number, busy: Interval[], s: Settings): boolean {
  const buffer = s.bufferHours * 3600_000;
  let overlappingBookings = 0;
  for (const b of busy) {
    if (b.kind === "block") {
      if (b.start < end && start < b.end) return false;
    } else if (b.start - buffer < end && start < b.end + buffer) {
      overlappingBookings++;
    }
  }
  return overlappingBookings < Math.max(1, s.units);
}

export type SlotInfo = { time: string; iso: string; ok: boolean };
export type DayInfo = { date: string; priceCents: number; slots: SlotInfo[]; free: number };

export async function monthAvailability(month: string, days: number, s: Settings): Promise<DayInfo[]> {
  const first = DateTime.fromISO(`${month}-01`, { zone: ZONE }).startOf("month");
  const last = first.endOf("month");
  const now = DateTime.now();
  const earliest = now.plus({ hours: s.minNoticeHours }).toMillis();
  const latest = now.plus({ days: s.maxAdvanceDays }).toMillis();

  const busy = await busyIntervals(
    first.minus({ days: 2 }).toUTC().toISO()!,
    last.plus({ days: days + 2 }).toUTC().toISO()!,
  );

  const out: DayInfo[] = [];
  for (let d = first; d <= last; d = d.plus({ days: 1 })) {
    const date = d.toISODate()!;
    const slots = slotsForDate(date, s).map((st) => {
      const start = st.toMillis();
      const end = st.plus({ days }).toMillis();
      const ok = start >= earliest && start <= latest && isFree(start, end, busy, s);
      return { time: st.hour === 0 && st.minute === 0 ? "00:00" : st.toFormat("HH:mm"), iso: st.toUTC().toISO()!, ok };
    });
    out.push({
      date,
      priceCents: priceFor(slotsForDate(date, s)[0], days, s),
      slots,
      free: slots.filter((x) => x.ok).length,
    });
  }
  return out;
}

export async function checkAvailability(startIso: string, days: number, s: Settings, excludeBookingId?: number) {
  const start = DateTime.fromISO(startIso, { zone: "utc" }).setZone(ZONE);
  if (!start.isValid) return { ok: false as const, reason: "Date invalide." };
  if (!Number.isInteger(days) || days < 1 || days > maxDuration(s)) {
    return { ok: false as const, reason: `Durée invalide (1 à ${maxDuration(s)} jours).` };
  }
  if (!isValidSlot(start, s)) return { ok: false as const, reason: "Ce créneau n'existe pas." };
  const now = DateTime.now();
  if (start < now.plus({ hours: s.minNoticeHours })) return { ok: false as const, reason: "Ce créneau est trop proche." };
  if (start > now.plus({ days: s.maxAdvanceDays })) return { ok: false as const, reason: "Ce créneau est trop loin." };
  const end = start.plus({ days });
  const busy = await busyIntervals(
    start.minus({ days: 1 }).toUTC().toISO()!,
    end.plus({ days: 1 }).toUTC().toISO()!,
    excludeBookingId,
  );
  if (!isFree(start.toMillis(), end.toMillis(), busy, s)) {
    return { ok: false as const, reason: "Ce créneau vient d'être réservé. Choisis-en un autre." };
  }
  return {
    ok: true as const,
    start,
    end,
    priceCents: priceFor(start, days, s),
  };
}

/** Remboursement prévu en cas d'annulation par le client, selon les conditions. */
export function refundPolicy(startIso: string, paidCents: number, s: Settings, at = new Date()) {
  const hoursBefore = (Date.parse(startIso) - at.getTime()) / 3600_000;
  let percent: number;
  if (hoursBefore >= s.fullRefundHours) percent = 100;
  else if (hoursBefore > 0) percent = s.partialRefundPercent;
  else percent = 0;
  return { percent, cents: Math.round((paidCents * percent) / 100), hoursBefore };
}
