"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { z } from "zod";
import { one } from "@/lib/db";
import { createMagicLink, consumeMagicLink, currentCustomer, loginCustomer, logoutCustomer } from "@/lib/auth";
import { magicLinkEmail } from "@/lib/notifications";
import { cancelBooking, getBookingByRef } from "@/lib/bookings";
import { getMember, hasAccess } from "@/lib/club";

export async function requestLink(_prev: unknown, formData: FormData) {
  const email = z.string().trim().toLowerCase().email().safeParse(formData.get("email"));
  if (!email.success) return { ok: false, message: "Email invalide." };
  const c = await one<{ id: number }>("SELECT id FROM customers WHERE email = ?", [email.data]);
  // Même réponse que le compte existe ou non (on ne révèle pas qui est client).
  if (c) await magicLinkEmail(email.data, await createMagicLink(email.data, 1));
  return { ok: true, message: "Si un compte existe pour cet email, un lien de connexion vient d'être envoyé." };
}

export async function verifyLink(formData: FormData) {
  const token = String(formData.get("token") ?? "");
  const email = await consumeMagicLink(token);
  if (!email) redirect("/compte?erreur=lien");
  const c = await one<{ id: number }>("SELECT id FROM customers WHERE email = ?", [email]);
  if (!c) redirect("/compte?erreur=lien");
  await loginCustomer(c.id);
  redirect(hasAccess(await getMember(c.id)) ? "/club" : "/compte");
}

export async function logout() {
  await logoutCustomer();
  redirect("/compte");
}

export async function cancelMyBooking(formData: FormData) {
  const me = await currentCustomer();
  if (!me) redirect("/compte");
  const b = await getBookingByRef(String(formData.get("ref")));
  if (!b || b.customer_id !== me.id) redirect("/compte");
  await cancelBooking(b.id, { by: "client" });
  revalidatePath("/compte");
  redirect("/compte?annulee=" + b.ref);
}
