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
