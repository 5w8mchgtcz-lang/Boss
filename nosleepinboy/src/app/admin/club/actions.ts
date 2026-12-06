"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { isAdmin } from "@/lib/auth";
import { one, run, nowIso, logEvent } from "@/lib/db";
import { sendEmail, layout, esc } from "@/lib/email";
import { siteUrl } from "@/lib/settings";
import { award, type Claim } from "@/lib/club";

async function guard() {
  if (!(await isAdmin())) redirect("/admin/connexion");
}

const str = (fd: FormData, k: string, max = 5000) => String(fd.get(k) ?? "").replace(/\r\n/g, "\n").trim().slice(0, max);
const int = (fd: FormData, k: string) => Math.trunc(Number(fd.get(k)) || 0);
const done = (path: string, msg = "Enregistré.") => {
  revalidatePath("/club", "layout");
  revalidatePath("/admin/club", "layout");
  redirect(`${path}?ok=${encodeURIComponent(msg)}`);
};

// ─── Demandes de récompense ──────────────────────────────

export async function handleClaim(fd: FormData) {
  await guard();
  const c = await one<Claim & { email: string }>(
    "SELECT r.*, cu.email FROM reward_claims r JOIN customers cu ON cu.id = r.customer_id WHERE r.id = ? AND r.status = 'pending'",
    [int(fd, "id")],
  );
  if (!c) done("/admin/club", "Demande déjà traitée.");
  const status = str(fd, "status") === "refused" ? "refused" : "done";
  const note = str(fd, "note", 300);
  await run("UPDATE reward_claims SET status = ?, note = ?, handled_at = ? WHERE id = ?", [status, note, nowIso(), c!.id]);
  if (status === "refused") {
    await award(c!.customer_id, c!.cost_points, "claim_refund", `claim-refund:${c!.id}`);
    await run("UPDATE rewards SET stock = stock + 1 WHERE id = ? AND stock IS NOT NULL", [c!.reward_id]);
  }
  await sendEmail({
    to: c!.email,
    subject: status === "done" ? `Ta récompense : ${c!.reward_title}` : `Ta demande de récompense`,
    html: layout({
      title: status === "done" ? "Récompense validée 🎁" : "Demande non validée",
      body:
        status === "done"
          ? `<p>Ta récompense <b>${esc(c!.reward_title)}</b> est validée.</p>${note ? `<p>${esc(note)}</p>` : ""}`
          : `<p>Ta demande <b>${esc(c!.reward_title)}</b> n'a pas pu être validée. Tes ${c!.cost_points} points t'ont été rendus.</p>${note ? `<p>${esc(note)}</p>` : ""}`,
      cta: { label: "Ouvrir le club", url: `${siteUrl()}/club/recompenses` },
    }),
  });
  done("/admin/club", status === "done" ? "Demande marquée comme faite." : "Demande refusée, points rendus.");
}

// ─── Membres ──────────────────────────────────────────────

export async function setBanned(fd: FormData) {
  await guard();
  const id = int(fd, "id");
  const ban = fd.get("ban") === "1";
  await run("UPDATE members SET banned = ? WHERE customer_id = ?", [ban ? 1 : 0, id]);
  await logEvent(null, "club_ban", `Membre ${id} ${ban ? "suspendu" : "réactivé"}`);
  done("/admin/club", ban ? "Accès suspendu (pense à résilier son abonnement dans Stripe si besoin)." : "Accès réactivé.");
}

export async function givePoints(fd: FormData) {
  await guard();
  const id = int(fd, "id");
  const pts = int(fd, "points");
  const reason = str(fd, "reason", 80) || "bonus";
  if (!id || !pts || Math.abs(pts) > 100000) done("/admin/club", "Nombre de points invalide.");
  await award(id, pts, "bonus", `bonus:${id}:${Date.now()}`);
  await logEvent(null, "club_bonus", `${pts > 0 ? "+" : ""}${pts} pts au membre ${id} (${reason})`);
  done("/admin/club", `${pts > 0 ? "+" : ""}${pts} points donnés.`);
}

// ─── Formations ───────────────────────────────────────────

export async function saveCourse(fd: FormData) {
  await guard();
  const id = int(fd, "id");
  const title = str(fd, "title", 140);
  if (!title) redirect("/admin/club/formations?erreur=Titre%20obligatoire");
  const args = [title, str(fd, "summary", 600), int(fd, "sort"), fd.get("published") ? 1 : 0];
  if (id) {
    await run("UPDATE courses SET title = ?, summary = ?, sort = ?, published = ? WHERE id = ?", [...args, id]);
    done(`/admin/club/formations/${id}`);
  }
  const r = await one<{ id: number }>("INSERT INTO courses (title, summary, sort, published, created_at) VALUES (?, ?, ?, ?, ?) RETURNING id", [...args, nowIso()]);
  done(`/admin/club/formations/${r!.id}`, "Formation créée. Ajoute ses leçons.");
}

export async function deleteCourse(fd: FormData) {
  await guard();
  const id = int(fd, "id");
  await run("DELETE FROM lesson_progress WHERE lesson_id IN (SELECT id FROM lessons WHERE course_id = ?)", [id]);
  await run("DELETE FROM lessons WHERE course_id = ?", [id]);
  await run("DELETE FROM courses WHERE id = ?", [id]);
  done("/admin/club/formations", "Formation supprimée.");
}

export async function saveLesson(fd: FormData) {
  await guard();
  const id = int(fd, "id");
  const courseId = int(fd, "course_id");
  const title = str(fd, "title", 140);
  const video = str(fd, "video_url", 500);
  if (!title) redirect(`/admin/club/formations/${courseId}?erreur=Titre%20de%20le%C3%A7on%20obligatoire`);
  if (video && !/^https:\/\//i.test(video)) redirect(`/admin/club/formations/${courseId}?erreur=Le%20lien%20vid%C3%A9o%20doit%20commencer%20par%20https%3A%2F%2F`);
  const args = [title, video, str(fd, "body", 20000), int(fd, "sort")];
  if (id) await run("UPDATE lessons SET title = ?, video_url = ?, body = ?, sort = ? WHERE id = ? AND course_id = ?", [...args, id, courseId]);
  else await run("INSERT INTO lessons (title, video_url, body, sort, course_id, created_at) VALUES (?, ?, ?, ?, ?, ?)", [...args, courseId, nowIso()]);
  done(`/admin/club/formations/${courseId}`, id ? "Leçon enregistrée." : "Leçon ajoutée.");
}

export async function deleteLesson(fd: FormData) {
  await guard();
  const id = int(fd, "id");
  const courseId = int(fd, "course_id");
  await run("DELETE FROM lesson_progress WHERE lesson_id = ?", [id]);
  await run("DELETE FROM lessons WHERE id = ?", [id]);
  done(`/admin/club/formations/${courseId}`, "Leçon supprimée.");
}

// ─── Récompenses ──────────────────────────────────────────

export async function saveReward(fd: FormData) {
  await guard();
  const id = int(fd, "id");
  const title = str(fd, "title", 140);
  const cost = int(fd, "cost_points");
  const stockRaw = str(fd, "stock", 10);
  const stock = stockRaw === "" ? null : Math.max(0, Math.trunc(Number(stockRaw)) || 0);
  if (!title || cost < 1) redirect("/admin/club/recompenses?erreur=Titre%20et%20co%C3%BBt%20(1%20pt%20minimum)%20obligatoires");
  const args = [title, str(fd, "description", 500), cost, stock, fd.get("active") ? 1 : 0, int(fd, "sort")];
  if (id) await run("UPDATE rewards SET title = ?, description = ?, cost_points = ?, stock = ?, active = ?, sort = ? WHERE id = ?", [...args, id]);
  else await run("INSERT INTO rewards (title, description, cost_points, stock, active, sort) VALUES (?, ?, ?, ?, ?, ?)", args);
  done("/admin/club/recompenses", id ? "Récompense enregistrée." : "Récompense ajoutée.");
}

export async function deleteReward(fd: FormData) {
  await guard();
  await run("UPDATE rewards SET active = 0 WHERE id = ?", [int(fd, "id")]);
  done("/admin/club/recompenses", "Récompense retirée du catalogue.");
}
