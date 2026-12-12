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
  // ─── Club (abonnement « Lance ton business en 24 h ») ───
  `CREATE TABLE IF NOT EXISTS members (
    customer_id INTEGER PRIMARY KEY,
    display_name TEXT NOT NULL,
    bio TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    stripe_subscription_id TEXT,
    current_period_end TEXT,
    cancel_at_period_end INTEGER NOT NULL DEFAULT 0,
    join_token TEXT,
    terms_accepted_at TEXT,
    banned INTEGER NOT NULL DEFAULT 0,
    demo INTEGER NOT NULL DEFAULT 0,
    joined_at TEXT,
    created_at TEXT NOT NULL
  )`,
  `CREATE UNIQUE INDEX IF NOT EXISTS members_name ON members(display_name COLLATE NOCASE)`,
  `CREATE INDEX IF NOT EXISTS members_sub ON members(stripe_subscription_id)`,
  `CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER,
    channel TEXT NOT NULL,
    body TEXT NOT NULL,
    headline TEXT,
    pinned INTEGER NOT NULL DEFAULT 0,
    deleted_at TEXT,
    created_at TEXT NOT NULL
  )`,
  `CREATE INDEX IF NOT EXISTS posts_channel ON posts(channel, created_at)`,
  `CREATE TABLE IF NOT EXISTS post_images (post_id INTEGER PRIMARY KEY, mime TEXT NOT NULL, data BLOB NOT NULL)`,
  `CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER NOT NULL,
    customer_id INTEGER,
    body TEXT NOT NULL,
    deleted_at TEXT,
    created_at TEXT NOT NULL
  )`,
  `CREATE INDEX IF NOT EXISTS comments_post ON comments(post_id)`,
  `CREATE TABLE IF NOT EXISTS likes (
    post_id INTEGER NOT NULL, customer_id INTEGER NOT NULL, created_at TEXT NOT NULL,
    PRIMARY KEY (post_id, customer_id)
  )`,
  `CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '',
    sort INTEGER NOT NULL DEFAULT 0, published INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL, video_url TEXT NOT NULL DEFAULT '', body TEXT NOT NULL DEFAULT '',
    sort INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS lesson_progress (
    customer_id INTEGER NOT NULL, lesson_id INTEGER NOT NULL, completed_at TEXT NOT NULL,
    PRIMARY KEY (customer_id, lesson_id)
  )`,
  `CREATE TABLE IF NOT EXISTS point_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    delta INTEGER NOT NULL,
    reason TEXT NOT NULL,
    ref_key TEXT UNIQUE,
    created_at TEXT NOT NULL
  )`,
  `CREATE INDEX IF NOT EXISTS points_customer ON point_events(customer_id)`,
  `CREATE TABLE IF NOT EXISTS rewards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
    cost_points INTEGER NOT NULL,
    stock INTEGER,
    active INTEGER NOT NULL DEFAULT 1,
    sort INTEGER NOT NULL DEFAULT 0
  )`,
  `CREATE TABLE IF NOT EXISTS reward_claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reward_id INTEGER NOT NULL,
    customer_id INTEGER NOT NULL,
    reward_title TEXT NOT NULL,
    cost_points INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    handled_at TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS subscribers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL DEFAULT 'popup',
    token TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
  )`,
];

const DEFAULT_PICKUP_POINTS = [
  { name: "Point retrait n°1", address: "Adresse à définir dans l'admin", details: "" },
];


// Récompenses de départ : à adapter dans l'admin (Club → Récompenses).
const DEFAULT_REWARDS = [
  { title: "-50 % sur une location PS5", description: "Une location de 24 h à moitié prix. Code envoyé par message.", cost: 600 },
  { title: "Location PS5 de 24 h offerte", description: "Une journée de location offerte, à réserver quand tu veux.", cost: 1200 },
  { title: "Appel 1-to-1 de 30 min", description: "30 minutes en visio avec moi pour débloquer ton projet.", cost: 2000 },
  { title: "Un mois d'abonnement offert", description: "Ton prochain mois du club est offert.", cost: 2500 },
];

const DEFAULT_COURSE = {
  title: "Démarrer ici",
  summary: "Comment fonctionne le club, et ta première action.",
  lessons: [
    {
      title: "Bienvenue dans le club",
      body: "Bienvenue ! Ici tu trouves les formations, le fil de discussion et l'espace Résultats.\n\nChaque action te rapporte des points : valider une leçon, poster, aider les autres en commentant, partager tes résultats. Tes points montent ton niveau et s'échangent contre des récompenses dans l'onglet Récompenses.\n\nValide cette leçon pour gagner tes premiers points.",
    },
    {
      title: "Présente-toi",
      body: "Va dans le fil, catégorie Général, et présente-toi : qui tu es, ce que tu veux lancer, où tu en es aujourd'hui.\n\nPas besoin d'avoir déjà un projet : dis simplement ce qui t'intéresse. Les membres et moi on te répond.",
    },
  ],
};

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
  const rw = await c.execute("SELECT COUNT(*) AS n FROM rewards");
  if (Number(rw.rows[0].n) === 0) {
    for (const [i, r] of DEFAULT_REWARDS.entries()) {
      await c.execute({
        sql: "INSERT INTO rewards (title, description, cost_points, sort) VALUES (?, ?, ?, ?)",
        args: [r.title, r.description, r.cost, i],
      });
    }
  }
  const cs = await c.execute("SELECT COUNT(*) AS n FROM courses");
  if (Number(cs.rows[0].n) === 0) {
    const now = new Date().toISOString();
    const r = await c.execute({
      sql: "INSERT INTO courses (title, summary, sort, created_at) VALUES (?, ?, 0, ?) RETURNING id",
      args: [DEFAULT_COURSE.title, DEFAULT_COURSE.summary, now],
    });
    const courseId = Number(r.rows[0].id);
    for (const [i, l] of DEFAULT_COURSE.lessons.entries()) {
      await c.execute({
        sql: "INSERT INTO lessons (course_id, title, body, sort, created_at) VALUES (?, ?, ?, ?, ?)",
        args: [courseId, l.title, l.body, i, now],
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
