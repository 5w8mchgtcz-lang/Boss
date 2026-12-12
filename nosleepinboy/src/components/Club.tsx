import Link from "next/link";
import { Avatar } from "@/components/Logo";
import { ConfirmButton } from "@/components/ConfirmButton";
import { ago } from "@/lib/format";
import { CHANNELS, levelFor, type FeedComment, type FeedPost, type Viewer } from "@/lib/club";
import { deleteComment, deletePost, toggleLike, togglePin } from "@/app/(site)/club/actions";

const GRADIENTS = [
  "from-[#33f0ff] to-[#8a5cff]",
  "from-[#ff3fb4] to-[#ff9e3d]",
  "from-[#8a5cff] to-[#ff3fb4]",
  "from-[#ff9e3d] to-[#ffd36b]",
  "from-[#33f0ff] to-[#ff3fb4]",
];

/** Avatar d'un membre (initiale sur dégradé) ; `null` = toi, le fondateur, avec ta photo. */
export function MemberAvatar({ name, className = "h-10 w-10 text-base" }: { name: string | null; className?: string }) {
  if (name === null) return <Avatar className={className} />;
  const h = [...name].reduce((a, ch) => a + ch.charCodeAt(0), 0);
  return (
    <span aria-hidden className={`grid shrink-0 place-items-center rounded-full bg-gradient-to-br font-display font-bold text-night ${GRADIENTS[h % GRADIENTS.length]} ${className}`}>
      {[...name][0]?.toUpperCase()}
    </span>
  );
}

export function LevelTag({ xp }: { xp: number }) {
  const { current, index } = levelFor(xp);
  const color = ["text-muted", "text-lime", "text-pink", "text-sun", "neon-text"][index] ?? "text-lime";
  return <span className={`font-grotesk text-[11px] font-bold uppercase tracking-wider ${color}`}>{current.name}</span>;
}

export function Author({ name, xp, when }: { name: string | null; xp: number; when: string }) {
  return (
    <div className="flex min-w-0 items-center gap-3">
      <MemberAvatar name={name} />
      <div className="min-w-0 leading-tight">
        <p className="truncate font-semibold text-white">{name ?? "nosleepinboy"}</p>
        <p className="text-xs text-muted">
          {name === null ? <span className="font-grotesk text-[11px] font-bold uppercase tracking-wider text-sun">Fondateur</span> : <LevelTag xp={xp} />}
          {" · "}
          {ago(when)}
        </p>
      </div>
    </div>
  );
}

export function LevelBar({ xp }: { xp: number }) {
  const { current, next, progress } = levelFor(xp);
  return (
    <div>
      <div className="flex items-baseline justify-between text-sm">
        <span className="font-display text-lg">{current.name}</span>
        <span className="text-muted">{next ? `${next.min - xp} pts avant ${next.name}` : "Niveau max"}</span>
      </div>
      <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-white/10">
        <div className="h-full rounded-full bg-gradient-to-r from-[#33f0ff] via-[#8a5cff] to-[#ff3fb4]" style={{ width: `${Math.max(4, progress * 100)}%` }} />
      </div>
    </div>
  );
}

const CHANNEL_COLORS: Record<string, string> = {
  general: "bg-white/10 text-soft",
  resultats: "bg-sun/15 text-sun",
  questions: "bg-lime/15 text-lime",
};

/** Un post du fil. `full` : page du post (texte entier, pas de lien « commentaires »). */
export function PostCard({ p, viewer, full = false }: { p: FeedPost; viewer: Viewer; full?: boolean }) {
  const mine = viewer.kind === "admin" || (p.customer_id !== null && p.customer_id === viewer.id);
  const long = !full && p.body.length > 600;
  return (
    <article id={`p${p.id}`} className={`card rounded-[1.6rem] p-5 ${p.pinned ? "border-sun/40" : ""}`}>
      <div className="flex items-start justify-between gap-3">
        <Author name={p.customer_id === null ? null : p.author ?? "Ancien membre"} xp={p.author_xp} when={p.created_at} />
        <div className="flex shrink-0 items-center gap-2">
          {p.pinned ? <span className="text-xs font-semibold text-sun">📌 Épinglé</span> : null}
          <Link href={`/club/fil?canal=${p.channel}`} className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${CHANNEL_COLORS[p.channel]}`}>
            {CHANNELS[p.channel].label}
          </Link>
        </div>
      </div>

      {p.headline && (
        <p className="font-display mt-4 text-[1.35rem] leading-tight">
          <em>{p.headline}</em>
        </p>
      )}
      <p className="mt-3 whitespace-pre-wrap break-words text-[0.97rem] leading-relaxed text-text">
        {long ? p.body.slice(0, 600).trimEnd() + "…" : p.body}
      </p>
      {long && (
        <Link href={`/club/fil/${p.id}`} className="mt-1 inline-block text-sm font-semibold text-lime">Lire la suite</Link>
      )}
      {p.has_image ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={`/api/club/image/${p.id}`} alt="Photo jointe au post" loading="lazy" className="mt-4 max-h-[520px] w-full rounded-2xl border border-line object-contain bg-black/30" />
      ) : null}

      <div className="mt-4 flex flex-wrap items-center gap-2 text-sm">
        <form action={toggleLike}>
          <input type="hidden" name="id" value={p.id} />
          <button
            disabled={viewer.kind !== "member"}
            className={`rounded-full px-3.5 py-1.5 font-semibold transition ${p.liked ? "bg-pink/20 text-pink" : "bg-white/5 text-soft hover:bg-white/10"} disabled:cursor-default`}
            aria-label={p.liked ? "Retirer mon like" : "Liker"}
          >
            {p.liked ? "♥" : "♡"} {p.likes}
          </button>
        </form>
        {!full && (
          <Link href={`/club/fil/${p.id}`} className="rounded-full bg-white/5 px-3.5 py-1.5 font-semibold text-soft hover:bg-white/10">
            💬 {p.comments} {p.comments > 1 ? "commentaires" : "commentaire"}
          </Link>
        )}
        <span className="flex-1" />
        {viewer.kind === "admin" && (
          <form action={togglePin}>
            <input type="hidden" name="id" value={p.id} />
            <button className="rounded-full px-3 py-1.5 text-muted hover:text-white">{p.pinned ? "Désépingler" : "Épingler"}</button>
          </form>
        )}
        {mine && (
          <form action={deletePost}>
            <input type="hidden" name="id" value={p.id} />
            <ConfirmButton message="Supprimer ce post ?" className="rounded-full px-3 py-1.5 text-muted hover:text-danger">Supprimer</ConfirmButton>
          </form>
        )}
      </div>
    </article>
  );
}

export function CommentItem({ c, viewer }: { c: FeedComment; viewer: Viewer }) {
  const mine = viewer.kind === "admin" || (c.customer_id !== null && c.customer_id === viewer.id);
  return (
    <li id={`c${c.id}`} className="border-t border-line py-4 first:border-t-0">
      <div className="flex items-start justify-between gap-3">
        <Author name={c.customer_id === null ? null : c.author ?? "Ancien membre"} xp={c.author_xp} when={c.created_at} />
        {mine && (
          <form action={deleteComment}>
            <input type="hidden" name="id" value={c.id} />
            <ConfirmButton message="Supprimer ce commentaire ?" className="text-xs text-muted hover:text-danger">Supprimer</ConfirmButton>
          </form>
        )}
      </div>
      <p className="mt-2 whitespace-pre-wrap break-words pl-[52px] text-[0.95rem] leading-relaxed">{c.body}</p>
    </li>
  );
}

export function ProgressBar({ value, className = "" }: { value: number; className?: string }) {
  return (
    <div className={`h-2 overflow-hidden rounded-full bg-white/10 ${className}`}>
      <div className="h-full rounded-full bg-lime shadow-[0_0_12px_rgba(51,240,255,.5)]" style={{ width: `${Math.round(value * 100)}%` }} />
    </div>
  );
}

export function Flash({ ok, erreur }: { ok?: string; erreur?: string }) {
  if (!ok && !erreur) return null;
  return (
    <p className={`mb-5 rounded-2xl border px-5 py-3 text-sm ${erreur ? "border-danger/50 bg-danger/10 text-danger" : "border-lime/40 bg-lime/10 text-lime"}`}>
      {erreur || ok}
    </p>
  );
}
