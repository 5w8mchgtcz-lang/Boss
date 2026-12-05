import "server-only";
import { createClient, type Client, type InValue, type Transaction } from "@libsql/client";

const SCHEMA = [
  `CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS pickup_points (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    sort INTEGER NOT NULL DEFAULT 0
  )`,
  `CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    first_name TEXT, last_name TEXT, phone TEXT, address TEXT, birth_date TEXT,
    stripe_customer_id TEXT,
    created_at TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref TEXT NOT NULL UNIQUE,
    customer_id INTEGER NOT NULL,
    pickup_point_id INTEGER,
    pickup_point_label TEXT,
    start_at TEXT NOT NULL,
    end_at TEXT NOT NULL,
    days INTEGER NOT NULL,
    price_cents INTEGER NOT NULL,
    status TEXT NOT NULL,
    hold_expires_at TEXT,
    email TEXT NOT NULL,
    first_name TEXT NOT NULL, last_name TEXT NOT NULL, phone TEXT NOT NULL, address TEXT NOT NULL, birth_date TEXT NOT NULL,
    is_minor INTEGER NOT NULL DEFAULT 0,
    guardian_name TEXT, guardian_phone TEXT, guardian_email TEXT,
    checkout_session_id TEXT, payment_intent_id TEXT, payment_method_id TEXT, stripe_customer_id TEXT, paid_at TEXT,
    deposit_cents INTEGER NOT NULL DEFAULT 0,
    deposit_status TEXT NOT NULL DEFAULT 'none',
    deposit_pi_id TEXT, deposit_held_at TEXT, deposit_captured_cents INTEGER NOT NULL DEFAULT 0, deposit_token TEXT,
    refunded_cents INTEGER NOT NULL DEFAULT 0,
    cancelled_at TEXT, cancel_reason TEXT,
    picked_up_at TEXT, returned_at TEXT, reminder_sent_at TEXT,
    invoice_number TEXT, credit_note_number TEXT,
    admin_notes TEXT NOT NULL DEFAULT '',
    demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
  )`,
  `CREATE INDEX IF NOT EXISTS bookings_start ON bookings(start_at)`,
  `CREATE INDEX IF NOT EXISTS bookings_status ON bookings(status)`,
  `CREATE INDEX IF NOT EXISTS bookings_customer ON bookings(customer_id)`,
  `CREATE TABLE IF NOT EXISTS id_documents (
    booking_id INTEGER PRIMARY KEY,
    mime TEXT, filename TEXT, data BLOB,
    uploaded_at TEXT NOT NULL, purged_at TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS blocks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_at TEXT NOT NULL, end_at TEXT NOT NULL, reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS login_tokens (
    token_hash TEXT PRIMARY KEY, email TEXT NOT NULL, expires_at TEXT NOT NULL, used_at TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS email_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    to_addr TEXT NOT NULL, subject TEXT NOT NULL, html TEXT NOT NULL,
    status TEXT NOT NULL, error TEXT, created_at TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS counters (name TEXT PRIMARY KEY, value INTEGER NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER, type TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL
  )`,
];

const DEFAULT_PICKUP_POINTS = [
  { name: "Point retrait n°1", address: "Adresse à définir dans l'admin", details: "" },
];

let client: Client | null = null;
let ready: Promise<void> | null = null;

function getClient(): Client {
  if (!client) {
    client = createClient({
      url: process.env.DATABASE_URL || "file:data/nosleepinboy.db",
      authToken: process.env.DATABASE_AUTH_TOKEN || undefined,
    });
  }
  return client;
}

async function migrate(c: Client) {
  await c.batch(SCHEMA, "write");
  const pts = await c.execute("SELECT COUNT(*) AS n FROM pickup_points");
  if (Number(pts.rows[0].n) === 0) {
    for (const [i, p] of DEFAULT_PICKUP_POINTS.entries()) {
      await c.execute({
        sql: "INSERT INTO pickup_points (name, address, details, sort) VALUES (?, ?, ?, ?)",
        args: [p.name, p.address, p.details, i],
      });
    }
  }
}

export async function getDb(): Promise<Client> {
  const c = getClient();
  if (!ready) {
    ready = migrate(c).catch((e) => {
      ready = null;
      throw e;
    });
  }
  await ready;
  return c;
}

export type Row = Record<string, unknown>;

export async function all<T = Row>(sql: string, args: InValue[] = []): Promise<T[]> {
  const c = await getDb();
  const r = await c.execute({ sql, args });
  return r.rows.map((row) => ({ ...row }) as T);
}

export async function one<T = Row>(sql: string, args: InValue[] = []): Promise<T | null> {
  const rows = await all<T>(sql, args);
  return rows[0] ?? null;
}

export async function run(sql: string, args: InValue[] = []) {
  const c = await getDb();
  return c.execute({ sql, args });
}

export async function tx<T>(fn: (t: Transaction) => Promise<T>): Promise<T> {
  const c = await getDb();
  const t = await c.transaction("write");
  try {
    const out = await fn(t);
    await t.commit();
    return out;
  } catch (e) {
    await t.rollback().catch(() => {});
    throw e;
  } finally {
    t.close();
  }
}

export async function nextCounter(name: string): Promise<number> {
  const c = await getDb();
  const r = await c.execute({
    sql: `INSERT INTO counters (name, value) VALUES (?, 1)
          ON CONFLICT(name) DO UPDATE SET value = value + 1
          RETURNING value`,
    args: [name],
  });
  return Number(r.rows[0].value);
}

export async function logEvent(bookingId: number | null, type: string, message: string) {
  await run("INSERT INTO events (booking_id, type, message, created_at) VALUES (?, ?, ?, ?)", [
    bookingId,
    type,
    message,
    new Date().toISOString(),
  ]);
}

export const nowIso = () => new Date().toISOString();
