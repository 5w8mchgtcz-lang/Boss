import "server-only";
import { createHash, randomBytes, timingSafeEqual } from "node:crypto";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { SignJWT, jwtVerify } from "jose";
import { one, run } from "./db";
import { siteUrl } from "./settings";

const CUSTOMER_COOKIE = "nsb_session";
const ADMIN_COOKIE = "nsb_admin";

function secret() {
  // Sans SESSION_SECRET, on dérive une clé du jeton de la base (secret lui aussi) : une variable de moins à régler.
  const s =
    process.env.SESSION_SECRET ||
    (process.env.DATABASE_AUTH_TOKEN ? createHash("sha256").update("nsb-session:" + process.env.DATABASE_AUTH_TOKEN).digest("hex") : "");
  if (!s && process.env.NODE_ENV === "production") throw new Error("SESSION_SECRET manquant.");
  return new TextEncoder().encode(s || "dev-only-secret-change-me-dev-only-secret");
}

async function sign(payload: Record<string, unknown>, maxAgeDays: number) {
  return new SignJWT(payload)
    .setProtectedHeader({ alg: "HS256" })
    .setIssuedAt()
    .setExpirationTime(`${maxAgeDays}d`)
    .sign(secret());
}

async function verify(token: string | undefined) {
  if (!token) return null;
  try {
    const { payload } = await jwtVerify(token, secret());
    return payload;
  } catch {
    return null;
  }
}

const cookieOpts = (days: number) => ({
  httpOnly: true,
  sameSite: "lax" as const,
  secure: process.env.NODE_ENV === "production",
  path: "/",
  maxAge: days * 86400,
});

// ─── Clients ───────────────────────────────────────────────

export type Customer = {
  id: number;
  email: string;
  first_name: string | null;
  last_name: string | null;
  phone: string | null;
  address: string | null;
  birth_date: string | null;
  stripe_customer_id: string | null;
};

export async function currentCustomer(): Promise<Customer | null> {
  const jar = await cookies();
  const p = await verify(jar.get(CUSTOMER_COOKIE)?.value);
  if (!p || p.role !== "customer") return null;
  return one<Customer>("SELECT * FROM customers WHERE id = ?", [Number(p.sub)]);
}

export async function loginCustomer(customerId: number) {
  const jar = await cookies();
  jar.set(CUSTOMER_COOKIE, await sign({ role: "customer", sub: String(customerId) }, 30), cookieOpts(30));
}

export async function logoutCustomer() {
  (await cookies()).delete(CUSTOMER_COOKIE);
}

const hash = (t: string) => createHash("sha256").update(t).digest("hex");

/** Crée un lien de connexion à usage unique (valable `hours` heures). */
export async function createMagicLink(email: string, hours = 72): Promise<string> {
  const token = randomBytes(32).toString("base64url");
  const expires = new Date(Date.now() + hours * 3600_000).toISOString();
  await run("INSERT INTO login_tokens (token_hash, email, expires_at) VALUES (?, ?, ?)", [hash(token), email, expires]);
  return `${siteUrl()}/compte/connexion/verifier?token=${token}`;
}

export async function consumeMagicLink(token: string): Promise<string | null> {
  const row = await one<{ email: string; expires_at: string; used_at: string | null }>(
    "SELECT email, expires_at, used_at FROM login_tokens WHERE token_hash = ?",
    [hash(token)],
  );
  if (!row || row.used_at || row.expires_at < new Date().toISOString()) return null;
  await run("UPDATE login_tokens SET used_at = ? WHERE token_hash = ?", [new Date().toISOString(), hash(token)]);
  return row.email;
}

// ─── Admin ────────────────────────────────────────────────

export async function isAdmin(): Promise<boolean> {
  const jar = await cookies();
  const p = await verify(jar.get(ADMIN_COOKIE)?.value);
  return p?.role === "admin";
}

export async function requireAdmin() {
  if (!(await isAdmin())) redirect("/admin/connexion");
}

export function checkAdminPassword(input: string): boolean {
  const expected = process.env.ADMIN_PASSWORD || (process.env.NODE_ENV === "production" ? "" : "admin");
  if (!expected) return false;
  const a = Buffer.from(hash(input));
  const b = Buffer.from(hash(expected));
  return timingSafeEqual(a, b);
}

export async function loginAdmin() {
  (await cookies()).set(ADMIN_COOKIE, await sign({ role: "admin" }, 7), cookieOpts(7));
}

export async function logoutAdmin() {
  (await cookies()).delete(ADMIN_COOKIE);
}

export const randomToken = (bytes = 24) => randomBytes(bytes).toString("base64url");
