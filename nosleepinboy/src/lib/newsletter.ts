"use server";

import { randomBytes } from "node:crypto";
import { one, run } from "./db";
import { sendEmail, layout } from "./email";
import { siteUrl } from "./settings";

export type SubscribeState = { ok: boolean; message: string } | null;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

/** Inscription depuis le pop-up : enregistre l'email (une seule fois) et envoie le mail de bienvenue. */
export async function subscribe(_prev: SubscribeState, form: FormData): Promise<SubscribeState> {
  const email = String(form.get("email") ?? "").trim().toLowerCase();
  if (String(form.get("website") ?? "")) return { ok: true, message: "C'est noté." }; // piège à robots
  if (!EMAIL_RE.test(email) || email.length > 200) return { ok: false, message: "Cet email n'a pas l'air valide." };

  const existing = await one<{ id: number }>("SELECT id FROM subscribers WHERE email = ?", [email]);
  if (existing) return { ok: true, message: "Tu es déjà dans la team. On se retrouve dans ta boîte mail." };

  const token = randomBytes(18).toString("base64url");
  await run("INSERT INTO subscribers (email, source, token, created_at) VALUES (?, ?, ?, ?)", [
    email,
    String(form.get("source") ?? "popup").slice(0, 40),
    token,
    new Date().toISOString(),
  ]);
  await sendEmail({
    to: email,
    subject: "Bienvenue dans la team Nosleepinboy",
    html: layout({
      title: "Tu viens de faire le premier pas.",
      body: `<p>La plupart des gens rêvent. Toi, tu viens d'agir.</p>
        <p>Chaque semaine, tu recevras mes méthodes pour lancer ton business, les coulisses du club et les dispos de la PS5 en avant-première.</p>
        <p style="font-size:12px;color:#888">Tu ne veux plus recevoir ces emails ? <a href="${siteUrl()}/desinscription/${token}">Se désinscrire</a>.</p>`,
      cta: { label: "Découvrir le club", url: `${siteUrl()}/club` },
    }),
  }).catch(() => {});
  return { ok: true, message: "Bienvenue dans la team. Regarde ta boîte mail." };
}
