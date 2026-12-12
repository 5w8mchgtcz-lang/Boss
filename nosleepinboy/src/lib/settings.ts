import "server-only";
import { all, run } from "./db";

export type Settings = {
  businessName: string;
  tagline: string;
  // Infos légales (factures, mentions légales)
  legalName: string;
  legalStatus: string;
  siret: string;
  legalAddress: string;
  contactEmail: string;
  contactPhone: string;
  vatMention: string;
  hostName: string;
  adminNotifyEmail: string;
  instagram: string;
  tiktok: string;
  // Tarifs
  weekdayPriceCents: number;
  weekendPriceCents: number;
  /** Jours "week-end" (1 = lundi … 7 = dimanche), selon le jour de retrait */
  weekendDays: number[];
  // Créneaux
  openHour: number;
  closeHour: number;
  slotMinutes: number;
  bufferHours: number;
  minNoticeHours: number;
  maxAdvanceDays: number;
  /** Durée max en tranches de 24 h ; 0 = sans limite */
  maxDays: number;
  units: number;
  // Caution
  depositCents: number;
  depositAutoHoldDays: number;
  // Annulation
  fullRefundHours: number;
  partialRefundPercent: number;
  // Contenu
  packItems: string[];
  games: string[];
  idRetentionDays: number;
  // Club
  /** Prix mensuel de l'abonnement au club, en centimes */
  clubPriceCents: number;
};

export const DEFAULT_SETTINGS: Settings = {
  businessName: "Nosleepinboy",
  tagline: "La PS5 chez toi pour 24 h. Branche, joue, rends.",
  legalName: "",
  legalStatus: "Entrepreneur individuel (micro-entreprise)",
  siret: "",
  legalAddress: "",
  contactEmail: "",
  contactPhone: "",
  vatMention: "TVA non applicable, art. 293 B du CGI",
  hostName: "Vercel Inc., 440 N Barranca Ave #4133, Covina, CA 91723, États-Unis",
  adminNotifyEmail: "",
  instagram: "https://www.instagram.com/nosleepinboy/",
  tiktok: "",
  weekdayPriceCents: 3000,
  weekendPriceCents: 5000,
  weekendDays: [5, 6, 7],
  openHour: 12,
  closeHour: 24,
  slotMinutes: 30,
  bufferHours: 2,
  minNoticeHours: 1,
  maxAdvanceDays: 60,
  maxDays: 0, // 0 = pas de durée maximale
  units: 1,
  depositCents: 20000,
  depositAutoHoldDays: 5,
  fullRefundHours: 3,
  partialRefundPercent: 50,
  packItems: ["Console PS5", "2 manettes", "Câble HDMI"],
  games: ["GTA", "FIFA 26", "NBA 2K26", "UFC", "Fortnite"],
  idRetentionDays: 30,
  clubPriceCents: 5000,
};

export async function getSettings(): Promise<Settings> {
  const rows = await all<{ key: string; value: string }>("SELECT key, value FROM settings");
  const s: Settings = structuredClone(DEFAULT_SETTINGS);
  for (const r of rows) {
    if (r.key in s) {
      try {
        (s as Record<string, unknown>)[r.key] = JSON.parse(r.value);
      } catch {
        /* valeur corrompue : on garde la valeur par défaut */
      }
    }
  }
  return s;
}

export async function saveSettings(patch: Partial<Settings>) {
  for (const [k, v] of Object.entries(patch)) {
    if (!(k in DEFAULT_SETTINGS) || v === undefined) continue;
    await run(
      "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
      [k, JSON.stringify(v)],
    );
  }
}

export type PickupPoint = {
  id: number;
  name: string;
  address: string;
  details: string;
  active: number;
  sort: number;
};

export async function getPickupPoints(activeOnly = true): Promise<PickupPoint[]> {
  return all<PickupPoint>(
    `SELECT id, name, address, details, active, sort FROM pickup_points
     ${activeOnly ? "WHERE active = 1" : ""} ORDER BY sort, id`,
  );
}

/** Plafond technique quand il n'y a « pas de limite » (≈ 3 mois). */
export const NO_LIMIT_DAYS = 90;

/** Durée maximale réellement acceptée, en tranches de 24 h. */
export const maxDuration = (s: Settings) => (s.maxDays > 0 ? s.maxDays : NO_LIMIT_DAYS);

/** Le nom de domaine du site. */
export const DOMAIN = "nosleepinboy.com";

export const siteUrl = () =>
  (process.env.SITE_URL || (process.env.NODE_ENV === "production" ? `https://${DOMAIN}` : "http://localhost:3000")).replace(/\/$/, "");
