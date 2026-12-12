"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { DateTime } from "luxon";
import { checkAdminPassword, isAdmin, loginAdmin, logoutAdmin } from "@/lib/auth";
import { run, nowIso, logEvent } from "@/lib/db";
import { saveSettings, type Settings } from "@/lib/settings";
import {
  placeDepositHold,
  releaseDeposit,
  captureDeposit,
  markPickedUp,
  markReturned,
  cancelBooking,
  getBooking,
  runScheduledTasks,
} from "@/lib/bookings";
import { ZONE } from "@/lib/format";
import { depositActionRequired } from "@/lib/notifications";
import { getSettings, siteUrl } from "@/lib/settings";
import { randomToken } from "@/lib/auth";

async function guard() {
  if (!(await isAdmin())) redirect("/admin/connexion");
}

const back = (id: number, msg?: string, err = false) =>
  redirect(`/admin/reservations/${id}${msg ? `?${err ? "erreur" : "ok"}=${encodeURIComponent(msg)}` : ""}`);

export async function adminLogin(_prev: unknown, formData: FormData) {
  await new Promise((r) => setTimeout(r, 400)); // freine les essais en rafale
  if (!checkAdminPassword(String(formData.get("password") ?? ""))) return { error: "Mot de passe incorrect." };
  await loginAdmin();
  redirect("/admin");
}

export async function adminLogout() {
  await logoutAdmin();
  redirect("/admin/connexion");
}

export async function bookingAction(formData: FormData) {
  await guard();
  const id = Number(formData.get("id"));
  const action = String(formData.get("action"));
  const b = await getBooking(id);
  if (!b) redirect("/admin/reservations");

  switch (action) {
    case "picked_up":
      if (b.deposit_status !== "held" && formData.get("force") !== "1") {
        back(id, "La caution n'est pas bloquée. Bloque-la avant de remettre la console (ou coche « remettre quand même »).", true);
      }
      await markPickedUp(id);
      back(id, "Console marquée comme remise.");
    case "returned":
      await markReturned(id);
      back(id, "Console marquée comme rendue. Pense à libérer la caution.");
    case "hold": {
      const r = await placeDepositHold(id);
      back(id, r.ok ? "Empreinte de caution bloquée." : (r.error ?? "Échec"), !r.ok);
    }
    case "resend_deposit_link": {
      const token = b.deposit_token ?? randomToken();
      await run("UPDATE bookings SET deposit_token = ?, deposit_status = CASE WHEN deposit_status = 'held' THEN 'held' ELSE 'action_required' END WHERE id = ?", [token, id]);
      await depositActionRequired((await getBooking(id))!, await getSettings(), `${siteUrl()}/caution/${token}`);
      back(id, "Lien de caution envoyé au client.");
    }
    case "release": {
      const r = await releaseDeposit(id);
      back(id, r.ok ? "Caution libérée." : (r.error ?? "Échec"), !r.ok);
    }
    case "capture": {
      const cents = Math.round(Number(String(formData.get("amount")).replace(",", ".")) * 100);
      const reason = String(formData.get("reason") ?? "").trim();
      if (!reason) back(id, "Indique un motif.", true);
      const r = await captureDeposit(id, cents, reason);
      back(id, r.ok ? "Montant prélevé sur la caution." : (r.error ?? "Échec"), !r.ok);
    }
    case "cancel": {
      const euros = String(formData.get("refund") ?? "").replace(",", ".");
      const refundCents = Math.round(Number(euros) * 100);
      if (!Number.isFinite(refundCents) || refundCents < 0) back(id, "Montant de remboursement invalide.", true);
      const r = await cancelBooking(id, { by: "admin", refundCents, reason: String(formData.get("reason") ?? "") || undefined });
      back(id, r.ok ? "Réservation annulée." : (r.error ?? "Échec"), !r.ok);
    }
    case "notes":
      await run("UPDATE bookings SET admin_notes = ? WHERE id = ?", [String(formData.get("notes") ?? ""), id]);
      back(id, "Notes enregistrées.");
    case "delete_id":
      await run("UPDATE id_documents SET data = NULL, purged_at = ? WHERE booking_id = ?", [nowIso(), id]);
      await logEvent(id, "id_deleted", "Pièce d'identité supprimée manuellement.");
      back(id, "Pièce d'identité supprimée.");
  }
  back(id);
}

export async function addBlock(formData: FormData) {
  await guard();
  const from = DateTime.fromISO(String(formData.get("from")), { zone: ZONE });
  const to = DateTime.fromISO(String(formData.get("to")), { zone: ZONE });
  if (!from.isValid || !to.isValid || to <= from) redirect("/admin/calendrier?erreur=dates");
  await run("INSERT INTO blocks (start_at, end_at, reason, created_at) VALUES (?, ?, ?, ?)", [
    from.toUTC().toISO()!,
    to.toUTC().toISO()!,
    String(formData.get("reason") ?? ""),
    nowIso(),
  ]);
  revalidatePath("/admin/calendrier");
  redirect("/admin/calendrier?ok=1");
}

export async function deleteBlock(formData: FormData) {
  await guard();
  await run("DELETE FROM blocks WHERE id = ?", [Number(formData.get("id"))]);
  redirect("/admin/calendrier");
}

const num = (fd: FormData, k: string) => Number(String(fd.get(k) ?? "").replace(",", "."));
const cents = (fd: FormData, k: string) => Math.round(num(fd, k) * 100);
const lines = (fd: FormData, k: string) =>
  String(fd.get(k) ?? "")
    .split("\n")
    .map((x) => x.trim())
    .filter(Boolean);

export async function saveSettingsAction(formData: FormData) {
  await guard();
  const patch: Partial<Settings> = {
    businessName: String(formData.get("businessName") ?? "").trim() || "Nosleepinboy",
    tagline: String(formData.get("tagline") ?? "").trim(),
    legalName: String(formData.get("legalName") ?? "").trim(),
    legalStatus: String(formData.get("legalStatus") ?? "").trim(),
    siret: String(formData.get("siret") ?? "").trim(),
    legalAddress: String(formData.get("legalAddress") ?? "").trim(),
    contactEmail: String(formData.get("contactEmail") ?? "").trim(),
    contactPhone: String(formData.get("contactPhone") ?? "").trim(),
    vatMention: String(formData.get("vatMention") ?? "").trim(),
    adminNotifyEmail: String(formData.get("adminNotifyEmail") ?? "").trim(),
    instagram: String(formData.get("instagram") ?? "").trim(),
    tiktok: String(formData.get("tiktok") ?? "").trim(),
    weekdayPriceCents: cents(formData, "weekdayPrice"),
    weekendPriceCents: cents(formData, "weekendPrice"),
    weekendDays: formData.getAll("weekendDays").map(Number).filter((d) => d >= 1 && d <= 7),
    openHour: num(formData, "openHour"),
    closeHour: num(formData, "closeHour"),
    slotMinutes: num(formData, "slotMinutes"),
    bufferHours: num(formData, "bufferHours"),
    minNoticeHours: num(formData, "minNoticeHours"),
    maxAdvanceDays: num(formData, "maxAdvanceDays"),
    maxDays: num(formData, "maxDays"),
    units: num(formData, "units"),
    depositCents: cents(formData, "deposit"),
    clubPriceCents: cents(formData, "clubPrice"),
    fullRefundHours: num(formData, "fullRefundHours"),
    partialRefundPercent: num(formData, "partialRefundPercent"),
    packItems: lines(formData, "packItems"),
    games: lines(formData, "games"),
    idRetentionDays: num(formData, "idRetentionDays"),
  };
  const bad = Object.entries(patch).find(([, v]) => typeof v === "number" && (!Number.isFinite(v) || v < 0));
  if (bad) redirect(`/admin/reglages?erreur=${encodeURIComponent("Valeur invalide : " + bad[0])}`);
  if (patch.openHour! >= patch.closeHour! || patch.closeHour! > 24) redirect("/admin/reglages?erreur=Horaires%20invalides");
  if (![15, 30, 60].includes(patch.slotMinutes!)) redirect("/admin/reglages?erreur=Pas%20de%20cr%C3%A9neau%20%3A%2015%2C%2030%20ou%2060");
  if (!(patch.maxDays! >= 0)) patch.maxDays = 0;
  if (patch.clubPriceCents! < 100) redirect("/admin/reglages?erreur=Prix%20du%20club%20%3A%201%20%E2%82%AC%20minimum");
  await saveSettings(patch);
  revalidatePath("/", "layout");
  redirect("/admin/reglages?ok=1");
}

export async function savePickupPoint(formData: FormData) {
  await guard();
  const id = Number(formData.get("id") ?? 0);
  const name = String(formData.get("name") ?? "").trim();
  const address = String(formData.get("address") ?? "").trim();
  const details = String(formData.get("details") ?? "").trim();
  const active = formData.get("active") === "on" ? 1 : 0;
  if (!name || !address) redirect("/admin/reglages?erreur=Nom%20et%20adresse%20requis");
  if (id) {
    await run("UPDATE pickup_points SET name = ?, address = ?, details = ?, active = ? WHERE id = ?", [name, address, details, active, id]);
  } else {
    await run("INSERT INTO pickup_points (name, address, details, active, sort) VALUES (?, ?, ?, 1, 99)", [name, address, details]);
  }
  redirect("/admin/reglages?ok=1#points");
}

export async function runCronNow() {
  await guard();
  const report = await runScheduledTasks();
  redirect(`/admin?ok=${encodeURIComponent(report.length ? report.join(" · ") : "Rien à faire.")}`);
}
