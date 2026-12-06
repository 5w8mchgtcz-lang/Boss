import Link from "next/link";
import { notFound } from "next/navigation";
import { one } from "@/lib/db";
import { lessonsFor, requireViewer, videoEmbed, POINTS } from "@/lib/club";
import { completeLesson } from "../../../../actions";

export const dynamic = "force-dynamic";

export default async function LessonPage({ params }: { params: Promise<{ courseId: string; lessonId: string }> }) {
  const [{ courseId, lessonId }, viewer] = await Promise.all([params, requireViewer()]);
  const course = await one<{ id: number; title: string; published: number }>("SELECT id, title, published FROM courses WHERE id = ?", [Number(courseId)]);
  if (!course || (!course.published && viewer.kind !== "admin")) notFound();
  const lessons = await lessonsFor(viewer.id, course.id);
  const i = lessons.findIndex((l) => l.id === Number(lessonId));
  if (i < 0) notFound();
  const l = lessons[i];
  const prev = lessons[i - 1];
  const next = lessons[i + 1];
  const video = videoEmbed(l.video_url);

  return (
    <div className="space-y-5">
      <Link href={`/club/formations/${course.id}`} className="text-sm font-semibold text-soft hover:text-white">← {course.title}</Link>
      <div>
        <p className="font-grotesk text-sm font-semibold text-lime">Leçon {i + 1} sur {lessons.length}</p>
        <h1 className="font-display mt-1 text-[2rem] leading-tight">{l.title}</h1>
      </div>

      {video?.kind === "iframe" && (
        <div className="aspect-video overflow-hidden rounded-[1.4rem] border border-line bg-black">
          <iframe src={video.src} title={l.title} className="h-full w-full" allow="autoplay; fullscreen; picture-in-picture; encrypted-media" allowFullScreen />
        </div>
      )}
      {video?.kind === "video" && <video src={video.src} controls className="w-full rounded-[1.4rem] border border-line bg-black" />}
      {video?.kind === "link" && (
        <a href={video.src} target="_blank" rel="noreferrer" className="card block rounded-2xl px-5 py-4 font-semibold text-lime">▶ Ouvrir la vidéo de la leçon</a>
      )}

      {l.body && <div className="card whitespace-pre-wrap rounded-[1.6rem] p-6 text-[1rem] leading-relaxed">{l.body}</div>}

      <div className="flex flex-wrap items-center gap-3">
        {prev && (
          <Link href={`/club/formations/${course.id}/${prev.id}`} className="rounded-full bg-white/5 px-5 py-3 text-sm font-semibold text-soft hover:bg-white/10">← Précédente</Link>
        )}
        <span className="flex-1" />
        {l.done ? (
          <>
            <span className="text-sm font-semibold text-lime">✓ Leçon validée</span>
            {next && <Link href={`/club/formations/${course.id}/${next.id}`} className="btn-lime rounded-full px-6 py-3 text-sm font-bold">Leçon suivante →</Link>}
          </>
        ) : viewer.kind === "member" ? (
          <form action={completeLesson}>
            <input type="hidden" name="id" value={l.id} />
            <input type="hidden" name="next" value={next ? `/club/formations/${course.id}/${next.id}` : `/club/formations/${course.id}`} />
            <button className="btn-lime rounded-full px-6 py-3 text-sm font-bold">Valider la leçon (+{POINTS.lesson} pts) {next ? "→" : ""}</button>
          </form>
        ) : (
          next && <Link href={`/club/formations/${course.id}/${next.id}`} className="btn-lime rounded-full px-6 py-3 text-sm font-bold">Leçon suivante →</Link>
        )}
      </div>
    </div>
  );
}
