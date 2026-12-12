import Link from "next/link";
import { notFound } from "next/navigation";
import { one } from "@/lib/db";
import { lessonsFor, type Lesson } from "@/lib/club";
import { Card, Flash } from "@/components/admin";
import { ConfirmButton } from "@/components/ConfirmButton";
import { deleteCourse, deleteLesson, saveCourse, saveLesson } from "../../actions";

export const dynamic = "force-dynamic";

function LessonForm({ courseId, l, sort }: { courseId: number; l?: Lesson; sort: number }) {
  return (
    <form action={saveLesson} className="grid gap-3">
      <input type="hidden" name="course_id" value={courseId} />
      {l && <input type="hidden" name="id" value={l.id} />}
      <div className="grid gap-3 sm:grid-cols-[1fr_96px]">
        <div><label className="label">Titre de la leçon</label><input name="title" required defaultValue={l?.title} className="field" /></div>
        <div><label className="label">Ordre</label><input name="sort" type="number" defaultValue={l?.sort ?? sort} className="field" /></div>
      </div>
      <div>
        <label className="label">Lien de la vidéo (YouTube non répertoriée, Vimeo, Loom ou fichier .mp4)</label>
        <input name="video_url" type="url" defaultValue={l?.video_url} placeholder="https://…" className="field" />
      </div>
      <div><label className="label">Texte de la leçon</label><textarea name="body" rows={l ? 5 : 4} defaultValue={l?.body} className="field" /></div>
      <div><button className="btn-lime rounded-full px-5 py-2 text-sm font-bold">{l ? "Enregistrer" : "Ajouter la leçon"}</button></div>
    </form>
  );
}

export default async function AdminCourse({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ ok?: string; erreur?: string }> }) {
  const [{ id }, sp] = await Promise.all([params, searchParams]);
  const c = await one<{ id: number; title: string; summary: string; sort: number; published: number }>("SELECT * FROM courses WHERE id = ?", [Number(id)]);
  if (!c) notFound();
  const lessons = await lessonsFor(null, c.id);
  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur} />
      <Link href="/admin/club/formations" className="text-sm text-muted hover:text-white">← Formations</Link>
      <h1 className="font-display text-4xl">{c.title}</h1>

      <Card title="La formation">
        <form action={saveCourse} className="grid gap-4">
          <input type="hidden" name="id" value={c.id} />
          <div><label className="label">Titre</label><input name="title" required defaultValue={c.title} className="field" /></div>
          <div><label className="label">Résumé</label><textarea name="summary" rows={2} defaultValue={c.summary} className="field" /></div>
          <div className="flex flex-wrap items-center gap-6">
            <div><label className="label">Ordre</label><input name="sort" type="number" defaultValue={c.sort} className="field !w-24" /></div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="published" defaultChecked={!!c.published} className="accent-lime" /> Publiée (visible des membres)</label>
          </div>
          <div className="flex flex-wrap gap-3">
            <button className="btn-lime rounded-full px-6 py-2.5 text-sm font-bold">Enregistrer</button>
            <Link href={`/club/formations/${c.id}`} className="rounded-full bg-white/10 px-5 py-2.5 text-sm">Voir côté membre ↗</Link>
          </div>
        </form>
        <form action={deleteCourse} className="mt-4 border-t border-white/5 pt-4">
          <input type="hidden" name="id" value={c.id} />
          <ConfirmButton message="Supprimer cette formation et toutes ses leçons ?" className="text-sm text-muted hover:text-danger">Supprimer la formation</ConfirmButton>
        </form>
      </Card>

      {lessons.map((l, i) => (
        <Card key={l.id} title={`Leçon ${i + 1}`}>
          <LessonForm courseId={c.id} l={l} sort={l.sort} />
          <form action={deleteLesson} className="mt-3">
            <input type="hidden" name="id" value={l.id} />
            <input type="hidden" name="course_id" value={c.id} />
            <ConfirmButton message={`Supprimer la leçon « ${l.title} » ?`} className="text-sm text-muted hover:text-danger">Supprimer la leçon</ConfirmButton>
          </form>
        </Card>
      ))}

      <Card title="➕ Nouvelle leçon">
        <LessonForm courseId={c.id} sort={lessons.length ? Math.max(...lessons.map((l) => l.sort)) + 1 : 0} />
      </Card>
    </div>
  );
}
