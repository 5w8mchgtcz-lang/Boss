import Link from "next/link";
import { notFound } from "next/navigation";
import { commentsOf, getPost, requireViewer } from "@/lib/club";
import { CommentItem, PostCard } from "@/components/Club";
import { addComment } from "../../../actions";

export const dynamic = "force-dynamic";

export default async function PostPage({ params }: { params: Promise<{ id: string }> }) {
  const [{ id }, viewer] = await Promise.all([params, requireViewer()]);
  const p = await getPost(viewer.id, Number(id));
  if (!p) notFound();
  const comments = await commentsOf(p.id);
  return (
    <div className="space-y-5">
      <Link href="/club/fil" className="text-sm font-semibold text-soft hover:text-white">← Retour au fil</Link>
      <PostCard p={p} viewer={viewer} full />
      <section className="card rounded-[1.6rem] p-5">
        <h2 className="font-display text-[1.25rem]">{comments.length} {comments.length > 1 ? "commentaires" : "commentaire"}</h2>
        {comments.length > 0 && (
          <ul className="mt-2">
            {comments.map((c) => (
              <CommentItem key={c.id} c={c} viewer={viewer} />
            ))}
          </ul>
        )}
        <form action={addComment} className="mt-4 space-y-3 border-t border-line pt-4">
          <input type="hidden" name="post_id" value={p.id} />
          <textarea name="body" required rows={2} maxLength={1500} placeholder="Ta réponse…" className="field resize-y" />
          <div className="text-right">
            <button className="btn-lime rounded-full px-6 py-2.5 text-sm font-bold">Commenter</button>
          </div>
        </form>
      </section>
    </div>
  );
}
