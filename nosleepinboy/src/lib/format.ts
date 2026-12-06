import { DateTime } from "luxon";

export const ZONE = "Europe/Paris";

export function euros(cents: number): string {
  const v = cents / 100;
  return (
    v.toLocaleString("fr-FR", {
      minimumFractionDigits: Number.isInteger(v) ? 0 : 2,
      maximumFractionDigits: 2,
    }) + " €"
  );
}

export function paris(iso: string): DateTime {
  return DateTime.fromISO(iso, { zone: "utc" }).setZone(ZONE).setLocale("fr");
}

/** « samedi 12 décembre à 18h00 » */
export function longDateTime(iso: string): string {
  const d = paris(iso);
  return `${d.toFormat("cccc d LLLL")} à ${hourLabel(d)}`;
}

export function shortDateTime(iso: string): string {
  const d = paris(iso);
  return `${d.toFormat("ccc d LLL")} ${hourLabel(d)}`;
}

export function hourLabel(d: DateTime): string {
  if (d.hour === 0 && d.minute === 0) return "minuit";
  return d.toFormat("HH'h'mm");
}

export const STATUS_LABELS: Record<string, string> = {
  pending: "En attente de paiement",
  confirmed: "Confirmée",
  picked_up: "Console remise",
  returned: "Terminée",
  cancelled: "Annulée",
  expired: "Expirée",
  conflict: "Conflit (remboursée)",
};

export const DEPOSIT_LABELS: Record<string, string> = {
  none: "Pas encore bloquée",
  held: "Empreinte bloquée",
  action_required: "Action client requise",
  released: "Libérée",
  captured: "Encaissée",
  expired: "Expirée",
  failed: "Échec",
};

const DAY_NAMES = ["", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];

/** [1,2,3,4] → « du lundi au jeudi » ; [5,6,7] → « du vendredi au dimanche » ; [6] → « le samedi ». */
export function dayRange(days: number[]): string {
  const d = [...days].sort((a, b) => a - b);
  if (d.length === 0) return "";
  if (d.length === 1) return `le ${DAY_NAMES[d[0]]}`;
  const contiguous = d.every((v, i) => i === 0 || v === d[i - 1] + 1);
  if (contiguous) return `du ${DAY_NAMES[d[0]]} au ${DAY_NAMES[d[d.length - 1]]}`;
  return `le ${d.slice(0, -1).map((x) => DAY_NAMES[x]).join(", ")} et le ${DAY_NAMES[d[d.length - 1]]}`;
}

export const weekdayList = (weekendDays: number[]) => [1, 2, 3, 4, 5, 6, 7].filter((d) => !weekendDays.includes(d));

/** « à l'instant », « il y a 5 min », « il y a 3 h », « hier », « 3 déc. » */
export function ago(iso: string): string {
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return "à l'instant";
  if (diff < 3600) return `il y a ${Math.floor(diff / 60)} min`;
  if (diff < 86400) return `il y a ${Math.floor(diff / 3600)} h`;
  if (diff < 172800) return "hier";
  const d = paris(iso);
  return d.year === DateTime.now().setZone(ZONE).year ? d.toFormat("d LLL") : d.toFormat("d LLL yyyy");
}

/** « 6 janvier 2027 » */
export const longDate = (iso: string) => paris(iso).toFormat("d LLLL yyyy");
