import "server-only";
import { redirect } from "next/navigation";
import { all, one, run, nowIso } from "./db";
import { currentCustomer, isAdmin, type Customer } from "./auth";

// ─── Membres ───────────────────────────────────────────────

export type Member = {
  customer_id: number;
  display_name: string;
  bio: string;
  status: string;
  stripe_subscription_id: string | null;
  current_period_end: string | null;
  cancel_at_period_end: number;
  join_token: string | null;
  terms_accepted_at: string | null;
  banned: number;
  demo: number;
  joined_at: string | null;
  created_at: string;
};

/** Statuts Stripe qui donnent accès au club (past_due : la banque réessaie, on laisse l'accès). */
export const ACCESS_STATUSES = ["active", "trialing", "past_due"];

export const MEMBER_STATUS_LABELS: Record<string, string> = {
  pending: "Paiement non finalisé",
  active: "Actif",
  trialing: "Essai",
  past_due: "Paiement en retard",
  canceled: "Résilié",
  unpaid: "Impayé",
  incomplete: "Paiement non finalisé",
  incomplete_expired: "Paiement expiré",
  paused: "En pause",
};

export const hasAccess = (m: Member | null): boolean => !!m && !m.banned && ACCESS_STATUSES.includes(m.status);

export const getMember = (customerId: number) => one<Member>("SELECT * FROM members WHERE customer_id = ?", [customerId]);

/** Qui regarde le club : un membre abonné, ou toi (admin), qui postes en tant que fondateur. */
export type Viewer =
  | { kind: "member"; id: number; customer: Customer; member: Member }
  | { kind: "admin"; id: null };

export async function getViewer(): Promise<Viewer | null> {
  const c = await currentCustomer();
  if (c) {
    const m = await getMember(c.id);
    if (m && hasAccess(m)) return { kind: "member", id: c.id, customer: c, member: m };
  }
  if (await isAdmin()) return { kind: "admin", id: null };
  return null;
}

export async function requireViewer(): Promise<Viewer> {
  const v = await getViewer();
  if (!v) redirect("/club");
  return v;
}

export const PSEUDO_RE = /^[\p{L}\p{N}][\p{L}\p{N} ._-]{1,22}[\p{L}\p{N}]$/u;

// ─── Canaux du fil ────────────────────────────────────────

export const CHANNELS = {
  general: { label: "Général", hint: "Présente-toi, discute, partage tes idées." },
  resultats: { label: "Résultats", hint: "Tes avancées, tes chiffres, tes victoires (petites ou grandes)." },
  questions: { label: "Questions", hint: "Bloqué ? Pose ta question, la communauté répond." },
} as const;
export type Channel = keyof typeof CHANNELS;
export const isChannel = (c: unknown): c is Channel => typeof c === "string" && c in CHANNELS;

// ─── Points, niveaux, badges ─────────────────────────────

export const POINTS = {
  post: 5,
  result: 15,
  comment: 2,
  likeReceived: 1,
  lesson: 10,
  course: 50,
  month: 25,
};
/** Nombre max d'actions récompensées par jour (anti-spam). */
const DAILY_CAP: Record<string, number> = { post: 3, result: 2, comment: 10 };

export const POINT_RULES: [string, number][] = [
  ["Chaque mois d'abonnement", POINTS.month],
  ["Valider une leçon", POINTS.lesson],
  ["Terminer une formation", POINTS.course],
  ["Partager un résultat", POINTS.result],
  ["Publier un post", POINTS.post],
  ["Commenter", POINTS.comment],
  ["Recevoir un like", POINTS.likeReceived],
];

/** Ajoute des points. `refKey` rend l'opération idempotente (une seule fois par clé). */
export async function award(customerId: number, delta: number, reason: string, refKey?: string): Promise<boolean> {
  const cap = DAILY_CAP[reason];
  if (cap) {
    const today = new Date().toISOString().slice(0, 10);
    const n = await one<{ n: number }>(
      "SELECT COUNT(*) AS n FROM point_events WHERE customer_id = ? AND reason = ? AND created_at >= ?",
      [customerId, reason, today],
    );
    if (Number(n?.n) >= cap) return false;
  }
  const r = await run(
    "INSERT INTO point_events (customer_id, delta, reason, ref_key, created_at) VALUES (?, ?, ?, ?, ?) ON CONFLICT(ref_key) DO NOTHING",
    [customerId, delta, reason, refKey ?? null, nowIso()],
  );
  return r.rowsAffected > 0;
}

export async function pointsOf(customerId: number) {
  const r = await one<{ balance: number; xp: number }>(
    "SELECT COALESCE(SUM(delta), 0) AS balance, COALESCE(SUM(CASE WHEN delta > 0 THEN delta END), 0) AS xp FROM point_events WHERE customer_id = ?",
    [customerId],
  );
  return { balance: Number(r?.balance ?? 0), xp: Number(r?.xp ?? 0) };
}

export const LEVELS = [
  { min: 0, name: "Rookie" },
  { min: 150, name: "Hustler" },
  { min: 400, name: "Boss" },
  { min: 900, name: "Big Boss" },
  { min: 2000, name: "Légende" },
];

export function levelFor(xp: number) {
  let i = 0;
  while (i + 1 < LEVELS.length && xp >= LEVELS[i + 1].min) i++;
  const current = LEVELS[i];
  const next = LEVELS[i + 1] ?? null;
  const progress = next ? (xp - current.min) / (next.min - current.min) : 1;
  return { index: i, current, next, progress };
}

export type Stats = {
  posts: number;
  results: number;
  comments: number;
  likesReceived: number;
  lessonsDone: number;
  coursesDone: number;
  monthsPaid: number;
};

export async function statsOf(customerId: number): Promise<Stats> {
  const r = await one<Record<string, number>>(
    `SELECT
      (SELECT COUNT(*) FROM posts WHERE customer_id = ?1 AND deleted_at IS NULL) AS posts,
      (SELECT COUNT(*) FROM posts WHERE customer_id = ?1 AND deleted_at IS NULL AND channel = 'resultats') AS results,
      (SELECT COUNT(*) FROM comments WHERE customer_id = ?1 AND deleted_at IS NULL) AS comments,
      (SELECT COUNT(*) FROM likes l JOIN posts p ON p.id = l.post_id WHERE p.customer_id = ?1 AND l.customer_id <> ?1) AS likesReceived,
      (SELECT COUNT(*) FROM lesson_progress WHERE customer_id = ?1) AS lessonsDone,
      (SELECT COUNT(*) FROM point_events WHERE customer_id = ?1 AND reason = 'course') AS coursesDone,
      (SELECT COUNT(*) FROM point_events WHERE customer_id = ?1 AND reason = 'month') AS monthsPaid`,
    [customerId],
  );
  const n = (k: string) => Number(r?.[k] ?? 0);
  return {
    posts: n("posts"),
    results: n("results"),
    comments: n("comments"),
    likesReceived: n("likesReceived"),
    lessonsDone: n("lessonsDone"),
    coursesDone: n("coursesDone"),
    monthsPaid: n("monthsPaid"),
  };
}

export const BADGES: { id: string; label: string; hint: string; test: (s: Stats) => boolean }[] = [
  { id: "first-post", label: "Premier post", hint: "Publie ton premier post", test: (s) => s.posts >= 1 },
  { id: "first-result", label: "Premier résultat", hint: "Partage un premier résultat", test: (s) => s.results >= 1 },
  { id: "student", label: "Élève sérieux", hint: "Valide 5 leçons", test: (s) => s.lessonsDone >= 5 },
  { id: "graduate", label: "Diplômé", hint: "Termine une formation", test: (s) => s.coursesDone >= 1 },
  { id: "helper", label: "Entraide", hint: "Écris 10 commentaires", test: (s) => s.comments >= 10 },
  { id: "liked", label: "Inspirant", hint: "Reçois 25 likes", test: (s) => s.likesReceived >= 25 },
  { id: "loyal", label: "Fidèle", hint: "3 mois dans le club", test: (s) => s.monthsPaid >= 3 },
];

// ─── Fil ───────────────────────────────────────────────────

export type FeedPost = {
  id: number;
  customer_id: number | null;
  channel: Channel;
  body: string;
  headline: string | null;
  pinned: number;
  created_at: string;
  author: string | null;
  author_xp: number;
  likes: number;
  comments: number;
  liked: number;
  has_image: number;
};

const POST_SELECT = `
  SELECT p.id, p.customer_id, p.channel, p.body, p.headline, p.pinned, p.created_at,
    m.display_name AS author,
    (SELECT COALESCE(SUM(delta), 0) FROM point_events e WHERE e.customer_id = p.customer_id AND e.delta > 0) AS author_xp,
    (SELECT COUNT(*) FROM likes l WHERE l.post_id = p.id) AS likes,
    (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id AND c.deleted_at IS NULL) AS comments,
    EXISTS (SELECT 1 FROM likes l WHERE l.post_id = p.id AND l.customer_id = ?) AS liked,
    EXISTS (SELECT 1 FROM post_images i WHERE i.post_id = p.id) AS has_image
  FROM posts p LEFT JOIN members m ON m.customer_id = p.customer_id
  WHERE p.deleted_at IS NULL`;

export const PAGE_SIZE = 20;

export async function feed(viewerId: number | null, channel: Channel | null, page = 0) {
  const rows = await all<FeedPost>(
    `${POST_SELECT} ${channel ? "AND p.channel = ?" : ""} ORDER BY p.pinned DESC, p.created_at DESC LIMIT ? OFFSET ?`,
    channel ? [viewerId ?? -1, channel, PAGE_SIZE + 1, page * PAGE_SIZE] : [viewerId ?? -1, PAGE_SIZE + 1, page * PAGE_SIZE],
  );
  return { posts: rows.slice(0, PAGE_SIZE), more: rows.length > PAGE_SIZE };
}

export const getPost = (viewerId: number | null, id: number) =>
  one<FeedPost>(`${POST_SELECT} AND p.id = ?`, [viewerId ?? -1, id]);

export type FeedComment = { id: number; customer_id: number | null; body: string; created_at: string; author: string | null; author_xp: number };

export const commentsOf = (postId: number) =>
  all<FeedComment>(
    `SELECT c.id, c.customer_id, c.body, c.created_at, m.display_name AS author,
      (SELECT COALESCE(SUM(delta), 0) FROM point_events e WHERE e.customer_id = c.customer_id AND e.delta > 0) AS author_xp
     FROM comments c LEFT JOIN members m ON m.customer_id = c.customer_id
     WHERE c.post_id = ? AND c.deleted_at IS NULL ORDER BY c.created_at`,
    [postId],
  );

// ─── Formations ───────────────────────────────────────────

export type Course = { id: number; title: string; summary: string; sort: number; published: number; lessons: number; done: number };
export type Lesson = { id: number; course_id: number; title: string; video_url: string; body: string; sort: number; done?: number };

export const coursesFor = (viewerId: number | null, includeDrafts = false) =>
  all<Course>(
    `SELECT c.*, (SELECT COUNT(*) FROM lessons l WHERE l.course_id = c.id) AS lessons,
      (SELECT COUNT(*) FROM lessons l JOIN lesson_progress p ON p.lesson_id = l.id AND p.customer_id = ? WHERE l.course_id = c.id) AS done
     FROM courses c ${includeDrafts ? "" : "WHERE c.published = 1"} ORDER BY c.sort, c.id`,
    [viewerId ?? -1],
  );

export const lessonsFor = (viewerId: number | null, courseId: number) =>
  all<Lesson>(
    `SELECT l.*, EXISTS (SELECT 1 FROM lesson_progress p WHERE p.lesson_id = l.id AND p.customer_id = ?) AS done
     FROM lessons l WHERE l.course_id = ? ORDER BY l.sort, l.id`,
    [viewerId ?? -1, courseId],
  );

/** Transforme un lien YouTube / Vimeo / Loom en lecteur intégrable. */
export function videoEmbed(url: string): { kind: "iframe" | "video" | "link"; src: string } | null {
  const u = url.trim();
  if (!u) return null;
  let m = u.match(/(?:youtube\.com\/(?:watch\?(?:.*&)?v=|shorts\/|embed\/|live\/)|youtu\.be\/)([\w-]{6,})/);
  if (m) return { kind: "iframe", src: `https://www.youtube-nocookie.com/embed/${m[1]}?rel=0` };
  m = u.match(/vimeo\.com\/(?:video\/)?(\d+)(?:\/(\w+))?/);
  if (m) return { kind: "iframe", src: `https://player.vimeo.com/video/${m[1]}${m[2] ? `?h=${m[2]}` : ""}` };
  m = u.match(/loom\.com\/(?:share|embed)\/(\w+)/);
  if (m) return { kind: "iframe", src: `https://www.loom.com/embed/${m[1]}` };
  if (/^https:\/\/.+\.(mp4|webm|mov)(\?.*)?$/i.test(u)) return { kind: "video", src: u };
  if (/^https:\/\//i.test(u)) return { kind: "link", src: u };
  return null;
}

// ─── Classement ───────────────────────────────────────────

export type Ranked = { customer_id: number; display_name: string; points: number; xp: number };

export async function leaderboard(period: "mois" | "total", limit = 50) {
  const since = period === "mois" ? new Date(new Date().getFullYear(), new Date().getMonth(), 1).toISOString() : "";
  return all<Ranked>(
    `SELECT m.customer_id, m.display_name,
      COALESCE(SUM(CASE WHEN e.delta > 0 AND e.created_at >= ? THEN e.delta END), 0) AS points,
      COALESCE(SUM(CASE WHEN e.delta > 0 THEN e.delta END), 0) AS xp
     FROM members m LEFT JOIN point_events e ON e.customer_id = m.customer_id
     WHERE m.status IN ('active','trialing','past_due') AND m.banned = 0
     GROUP BY m.customer_id HAVING points > 0
     ORDER BY points DESC, m.joined_at LIMIT ?`,
    [since, limit],
  );
}

// ─── Récompenses ──────────────────────────────────────────

export type Reward = { id: number; title: string; description: string; cost_points: number; stock: number | null; active: number; sort: number };
export type Claim = {
  id: number;
  reward_id: number;
  customer_id: number;
  reward_title: string;
  cost_points: number;
  status: string;
  note: string;
  created_at: string;
  handled_at: string | null;
};

export const CLAIM_LABELS: Record<string, string> = { pending: "En cours", done: "Reçue", refused: "Refusée (points rendus)" };

export const activeRewards = () => all<Reward>("SELECT * FROM rewards WHERE active = 1 ORDER BY cost_points, sort");
