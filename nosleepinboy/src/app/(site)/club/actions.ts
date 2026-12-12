"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { z } from "zod";
import { one, run, nowIso, logEvent } from "@/lib/db";
import { createMagicLink, currentCustomer, loginCustomer, logoutCustomer, randomToken } from "@/lib/auth";
import { isDemo } from "@/lib/stripe";
import { getSettings, siteUrl } from "@/lib/settings";
import { sendEmail, layout, esc } from "@/lib/email";
import { magicLinkEmail } from "@/lib/notifications";
import {
  POINTS,
  PSEUDO_RE,
  award,
  getMember,
  getViewer,
  hasAccess,
  isChannel,
  pointsOf,
  type Reward,
} from "@/lib/club";
import { activateDemo, billingPortalUrl, setCancelAtPeriodEnd, startClubCheckout } from "@/lib/club-billing";

type FormState = { error?: string; ok?: string } | null;

const clean = (v: FormDataEntryValue | null, max: number) =>
  String(v ?? "")
    .replace(/\r\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim()
    .slice(0, max);

async function pseudoTaken(name: string, customerId: number) {
  return !!(await one("SELECT 1 FROM members WHERE display_name = ? COLLATE NOCASE AND customer_id <> ?", [name, customerId]));
}

// ─── Inscription ──────────────────────────────────────────

export async function joinClub(_prev: FormState, formData: FormData): Promise<FormState> {
  const me = await currentCustomer();
  const email = me?.email ?? z.string().trim().toLowerCase().email().safeParse(formData.get("email")).data;
  if (!email) return { error: "Email invalide." };
  const firstName = clean(formData.get("first_name"), 60);
  const pseudo = clean(formData.get("display_name"), 24).replace(/\s+/g, " ");
  if (!PSEUDO_RE.test(pseudo)) return { error: "Pseudo : 3 à 24 caractères, lettres, chiffres, espace, point, tiret ou _." };
  if (!formData.get("accept_terms")) return { error: "Accepte les conditions de l'abonnement pour continuer." };
  if (!formData.get("accept_waiver")) return { error: "Coche la case sur l'accès immédiat pour continuer." };

  const c = await one<{ id: number }>(
    `INSERT INTO customers (email, first_name, created_at) VALUES (?, ?, ?)
     ON CONFLICT(email) DO UPDATE SET first_name = COALESCE(customers.first_name, excluded.first_name)
     RETURNING id`,
    [email, firstName || null, nowIso()],
  );
  const customerId = c!.id;
  const existing = await getMember(customerId);
  if (hasAccess(existing)) {
    if (me) redirect("/club");
    await magicLinkEmail(email, await createMagicLink(email, 1));
    return { ok: "Tu es déjà membre : on vient de t'envoyer un lien de connexion par email." };
  }
  if (await pseudoTaken(pseudo, customerId)) return { error: "Ce pseudo est déjà pris, choisis-en un autre." };

  const token = randomToken();
  await run(
    `INSERT INTO members (customer_id, display_name, status, join_token, terms_accepted_at, created_at)
     VALUES (?, ?, 'pending', ?, ?, ?)
     ON CONFLICT(customer_id) DO UPDATE SET display_name = excluded.display_name, join_token = excluded.join_token,
       terms_accepted_at = excluded.terms_accepted_at,
       status = CASE WHEN members.status IN ('active','trialing','past_due') THEN members.status ELSE 'pending' END`,
    [customerId, pseudo, token, nowIso(), nowIso()],
  );
  await logEvent(null, "club_checkout", `${pseudo} démarre son inscription au club`);
  redirect(await startClubCheckout(customerId));
}

export async function simulateClubPayment(formData: FormData) {
  if (!isDemo()) redirect("/club");
  const token = String(formData.get("t") ?? "");
  const m = token ? await one<{ customer_id: number }>("SELECT customer_id FROM members WHERE join_token = ?", [token]) : null;
  if (!m) redirect("/club/rejoindre");
  await activateDemo(m.customer_id);
  await loginCustomer(m.customer_id);
  redirect("/club?bienvenue=1");
}

// ─── Garde ─────────────────────────────────────────────────

async function viewerOrBack() {
  const v = await getViewer();
  if (!v) redirect("/club");
  return v;
}

// ─── Fil ───────────────────────────────────────────────────

function sniffImage(b: Buffer): string | null {
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "image/jpeg";
  if (b.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) return "image/png";
  if (b.subarray(0, 4).toString("latin1") === "RIFF" && b.subarray(8, 12).toString("latin1") === "WEBP") return "image/webp";
  return null;
}

export async function createPost(_prev: FormState, formData: FormData): Promise<FormState> {
  const v = await viewerOrBack();
  const channel = String(formData.get("channel"));
  if (!isChannel(channel)) return { error: "Choisis une catégorie." };
  const body = clean(formData.get("body"), 3000);
  const headline = channel === "resultats" ? clean(formData.get("headline"), 120) : "";
  if (body.length < 2) return { error: "Ton message est vide." };

  let image: { mime: string; data: Buffer } | null = null;
  const file = formData.get("image");
  if (file instanceof File && file.size > 0) {
    if (file.size > 2.5 * 1024 * 1024) return { error: "Photo trop lourde (2,5 Mo maximum)." };
    const data = Buffer.from(await file.arrayBuffer());
    const mime = sniffImage(data);
    if (!mime) return { error: "Format de photo non pris en charge (JPEG, PNG ou WebP)." };
    image = { mime, data };
  }

  if (v.kind === "member") {
    const today = new Date().toISOString().slice(0, 10);
    const n = await one<{ n: number }>("SELECT COUNT(*) AS n FROM posts WHERE customer_id = ? AND created_at >= ?", [v.id, today]);
    if (Number(n?.n) >= 15) return { error: "Tu as atteint la limite de 15 posts par jour." };
  }

  const r = await one<{ id: number }>(
    "INSERT INTO posts (customer_id, channel, body, headline, pinned, created_at) VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
    [v.id, channel, body, headline || null, v.kind === "admin" && formData.get("pin") ? 1 : 0, nowIso()],
  );
  if (image) await run("INSERT INTO post_images (post_id, mime, data) VALUES (?, ?, ?)", [r!.id, image.mime, image.data]);
  if (v.kind === "member") {
    if (channel === "resultats") await award(v.id, POINTS.result, "result", `post:${r!.id}`);
    else await award(v.id, POINTS.post, "post", `post:${r!.id}`);
  }
  revalidatePath("/club", "layout");
  return { ok: "Publié." };
}

async function ownPostOrAdmin(postId: number) {
  const v = await viewerOrBack();
  const p = await one<{ id: number; customer_id: number | null; pinned: number }>("SELECT id, customer_id, pinned FROM posts WHERE id = ? AND deleted_at IS NULL", [postId]);
  if (!p) redirect("/club/fil");
  return { v, p, can: v.kind === "admin" || p.customer_id === v.id };
}

export async function deletePost(formData: FormData) {
  const { p, can } = await ownPostOrAdmin(Number(formData.get("id")));
  if (can) {
    await run("UPDATE posts SET deleted_at = ? WHERE id = ?", [nowIso(), p.id]);
    await run("DELETE FROM post_images WHERE post_id = ?", [p.id]);
  }
  revalidatePath("/club", "layout");
  redirect(String(formData.get("back") || "/club/fil"));
}

export async function togglePin(formData: FormData) {
  const { v, p } = await ownPostOrAdmin(Number(formData.get("id")));
  if (v.kind === "admin") await run("UPDATE posts SET pinned = ? WHERE id = ?", [p.pinned ? 0 : 1, p.id]);
  revalidatePath("/club", "layout");
}

export async function toggleLike(formData: FormData) {
  const v = await viewerOrBack();
  if (v.kind !== "member") return;
  const postId = Number(formData.get("id"));
  const p = await one<{ customer_id: number | null }>("SELECT customer_id FROM posts WHERE id = ? AND deleted_at IS NULL", [postId]);
  if (!p) return;
  const del = await run("DELETE FROM likes WHERE post_id = ? AND customer_id = ?", [postId, v.id]);
  if (!del.rowsAffected) {
    await run("INSERT INTO likes (post_id, customer_id, created_at) VALUES (?, ?, ?)", [postId, v.id, nowIso()]);
    if (p.customer_id && p.customer_id !== v.id) await award(p.customer_id, POINTS.likeReceived, "like", `like:${postId}:${v.id}`);
  }
  revalidatePath("/club", "layout");
}

export async function addComment(formData: FormData) {
  const v = await viewerOrBack();
  const postId = Number(formData.get("post_id"));
  const body = clean(formData.get("body"), 1500);
  const p = await one<{ id: number }>("SELECT id FROM posts WHERE id = ? AND deleted_at IS NULL", [postId]);
  if (!p || body.length < 1) redirect(`/club/fil/${postId}`);
  const r = await one<{ id: number }>("INSERT INTO comments (post_id, customer_id, body, created_at) VALUES (?, ?, ?, ?) RETURNING id", [
    postId,
    v.id,
    body,
    nowIso(),
  ]);
  if (v.kind === "member") await award(v.id, POINTS.comment, "comment", `comment:${r!.id}`);
  revalidatePath("/club", "layout");
  redirect(`/club/fil/${postId}#c${r!.id}`);
}

export async function deleteComment(formData: FormData) {
  const v = await viewerOrBack();
  const id = Number(formData.get("id"));
  const c = await one<{ post_id: number; customer_id: number | null }>("SELECT post_id, customer_id FROM comments WHERE id = ?", [id]);
  if (!c) redirect("/club/fil");
  if (v.kind === "admin" || c.customer_id === v.id) await run("UPDATE comments SET deleted_at = ? WHERE id = ?", [nowIso(), id]);
  revalidatePath("/club", "layout");
  redirect(`/club/fil/${c.post_id}`);
}

// ─── Formations ───────────────────────────────────────────

export async function completeLesson(formData: FormData) {
  const v = await viewerOrBack();
  const lessonId = Number(formData.get("id"));
  const l = await one<{ id: number; course_id: number }>("SELECT id, course_id FROM lessons WHERE id = ?", [lessonId]);
  if (!l) redirect("/club/formations");
  const next = String(formData.get("next") || `/club/formations/${l.course_id}`);
  if (v.kind === "member") {
    const r = await run("INSERT INTO lesson_progress (customer_id, lesson_id, completed_at) VALUES (?, ?, ?) ON CONFLICT DO NOTHING", [
      v.id,
      lessonId,
      nowIso(),
    ]);
    if (r.rowsAffected) {
      await award(v.id, POINTS.lesson, "lesson", `lesson:${lessonId}:${v.id}`);
      const left = await one<{ n: number }>(
        `SELECT COUNT(*) AS n FROM lessons l WHERE l.course_id = ?
         AND NOT EXISTS (SELECT 1 FROM lesson_progress p WHERE p.lesson_id = l.id AND p.customer_id = ?)`,
        [l.course_id, v.id],
      );
      if (Number(left?.n) === 0) await award(v.id, POINTS.course, "course", `course:${l.course_id}:${v.id}`);
    }
  }
  revalidatePath("/club", "layout");
  redirect(next.startsWith("/club/") ? next : "/club/formations");
}

// ─── Récompenses ──────────────────────────────────────────

export async function claimReward(formData: FormData) {
  const v = await viewerOrBack();
  if (v.kind !== "member") redirect("/club/recompenses?erreur=" + encodeURIComponent("Les récompenses sont réservées aux membres."));
  const r = await one<Reward>("SELECT * FROM rewards WHERE id = ? AND active = 1", [Number(formData.get("id"))]);
  if (!r) redirect("/club/recompenses");
  if (r.stock !== null && r.stock <= 0) redirect("/club/recompenses?erreur=" + encodeURIComponent("Cette récompense n'est plus disponible."));
  const { balance } = await pointsOf(v.id);
  if (balance < r.cost_points) redirect("/club/recompenses?erreur=" + encodeURIComponent("Pas assez de points pour l'instant."));

  const claim = await one<{ id: number }>(
    "INSERT INTO reward_claims (reward_id, customer_id, reward_title, cost_points, created_at) VALUES (?, ?, ?, ?, ?) RETURNING id",
    [r.id, v.id, r.title, r.cost_points, nowIso()],
  );
  await award(v.id, -r.cost_points, "claim", `claim:${claim!.id}`);
  if (r.stock !== null) await run("UPDATE rewards SET stock = stock - 1 WHERE id = ?", [r.id]);
  await logEvent(null, "club_claim", `${v.member.display_name} demande « ${r.title} »`);

  const s = await getSettings();
  await sendEmail({
    to: s.adminNotifyEmail,
    subject: `Récompense demandée : ${r.title}`,
    html: layout({
      title: "Récompense à envoyer",
      body: `<p><b>${esc(v.member.display_name)}</b> (${esc(v.customer.email)}) a échangé ${r.cost_points} points contre <b>${esc(r.title)}</b>.</p><p>Contacte-le, puis marque la demande comme faite dans l'admin.</p>`,
      cta: { label: "Ouvrir l'admin du club", url: `${siteUrl()}/admin/club` },
    }),
  });
  revalidatePath("/club", "layout");
  redirect("/club/recompenses?ok=" + encodeURIComponent(`Demande envoyée : « ${r.title} ». Je te recontacte vite.`));
}

// ─── Profil & abonnement ──────────────────────────────────

export async function updateProfile(_prev: FormState, formData: FormData): Promise<FormState> {
  const v = await viewerOrBack();
  if (v.kind !== "member") return { error: "Réservé aux membres." };
  const pseudo = clean(formData.get("display_name"), 24).replace(/\s+/g, " ");
  const bio = clean(formData.get("bio"), 280);
  if (!PSEUDO_RE.test(pseudo)) return { error: "Pseudo : 3 à 24 caractères, lettres, chiffres, espace, point, tiret ou _." };
  if (await pseudoTaken(pseudo, v.id)) return { error: "Ce pseudo est déjà pris." };
  await run("UPDATE members SET display_name = ?, bio = ? WHERE customer_id = ?", [pseudo, bio, v.id]);
  revalidatePath("/club", "layout");
  return { ok: "Profil enregistré." };
}

export async function manageSubscription(formData: FormData) {
  const me = await currentCustomer();
  if (!me) redirect("/compte");
  const m = await getMember(me.id);
  if (!m) redirect("/club");
  const action = String(formData.get("action"));
  if (action === "portal" && !isDemo() && !m.demo) {
    const url = await billingPortalUrl(me.id);
    if (url) redirect(url);
  }
  if (action === "cancel" || action === "resume") {
    await setCancelAtPeriodEnd(m, action === "cancel");
    await logEvent(null, "club_cancel", `${m.display_name} : ${action === "cancel" ? "résiliation demandée" : "résiliation annulée"}`);
  }
  revalidatePath("/club", "layout");
  redirect("/club/profil?ok=" + encodeURIComponent(action === "cancel" ? "Abonnement résilié. Ton accès reste ouvert jusqu'à la fin du mois payé." : "C'est noté."));
}

export async function clubLogout() {
  await logoutCustomer();
  redirect("/club");
}
