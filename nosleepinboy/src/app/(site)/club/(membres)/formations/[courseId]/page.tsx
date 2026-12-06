import Link from "next/link";
import { notFound } from "next/navigation";
import { one } from "@/lib/db";
import { lessonsFor, requireViewer, POINTS } from "@/lib/club";
import { ProgressBar } from "@/components/Club";

export const dynamic = "force-dynamic";

export default async function CoursePage({ params }: { params: Promise<{ courseId: string }> }) {
  const [{ courseId }, viewer] = await Promise.all([params, requireViewer()]);
  const course = await one<{ id: number; title: string; summary: string; published: number }>("SELECT * FROM courses WHERE id = ?", [Number(courseId)]);
  if (!course || (!course.published && viewer.kind !== "admin")) notFound();
  const lessons = await lessonsFor(viewer.id, course.id);
  const done = lessons.filter((l) => l.done).length;
  const next = lessons.find((l) => !l.done) ?? lessons[0];
  return (
    <div className="space-y-5">
      <Link href="/club/formations" className="text-sm font-semibold text-soft hover:text-white">← Toutes les formations</Link>
      <div className="card rounded-[1.6rem] p-6">
        <h1 className="font-display text-[2rem] leading-tight">{course.title}</h1>
        {course.summary && <p className="mt-2 text-soft">{course.summary}</p>}
        <div className="mt-5 flex items-center gap-3">
          <ProgressBar value={lessons.length ? done / lessons.length : 0} className="flex-1" />
          <span className="font-grotesk text-sm font-bold">{done}/{lessons.length}</span>
        </div>
        <p className="mt-3 text-sm text-muted">+{POINTS.lesson} pts par leçon, +{POINTS.course} pts quand tu termines la formation.</p>
        {next && (
          <Link href={`/club/formations/${course.id}/${next.id}`} className="btn-lime mt-5 inline-block rounded-full px-6 py-3 text-sm font-bold">
            {done === 0 ? "Commencer" : done === lessons.length ? "Revoir" : "Continuer"}
          </Link>
        )}
      </div>
      <ol className="card divide-y divide-line rounded-[1.6rem]">
        {lessons.map((l, i) => (
          <li key={l.id}>
            <Link href={`/club/formations/${course.id}/${l.id}`} className="flex items-center gap-4 px-5 py-4 hover:bg-white/[.03]">
              <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-full font-grotesk text-sm font-bold ${l.done ? "bg-lime text-on-lime" : "bg-white/10 text-soft"}`}>
                {l.done ? "✓" : i + 1}
              </span>
              <span className="flex-1 font-semibold">{l.title}</span>
              {l.video_url && <span className="text-xs text-muted">▶ vidéo</span>}
            </Link>
          </li>
        ))}
        {lessons.length === 0 && <li className="px-5 py-4 text-soft">Les leçons arrivent bientôt.</li>}
      </ol>
    </div>
  );
}
