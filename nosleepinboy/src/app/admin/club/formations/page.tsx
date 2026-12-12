import Link from "next/link";
import { coursesFor } from "@/lib/club";
import { Card, Flash } from "@/components/admin";
import { saveCourse } from "../actions";

export const dynamic = "force-dynamic";

export default async function AdminCourses({ searchParams }: { searchParams: Promise<{ ok?: string; erreur?: string }> }) {
  const sp = await searchParams;
  const courses = await coursesFor(null, true);
  return (
    <div className="space-y-6">
      <Flash ok={sp.ok} erreur={sp.erreur} />
      <h1 className="font-display text-5xl">Formations</h1>
      <Card title="Tes formations">
        {courses.length === 0 && <p className="text-sm text-muted">Aucune formation.</p>}
        <ul className="divide-y divide-white/5">
          {courses.map((c) => (
            <li key={c.id}>
              <Link href={`/admin/club/formations/${c.id}`} className="flex items-center justify-between gap-3 py-3 hover:text-lime">
                <span className="font-semibold">{c.title}{!c.published && <span className="ml-2 rounded-full bg-white/10 px-2 py-0.5 text-xs text-muted">brouillon</span>}</span>
                <span className="text-sm text-muted">{c.lessons} leçon{c.lessons > 1 ? "s" : ""} →</span>
              </Link>
            </li>
          ))}
        </ul>
      </Card>
      <Card title="➕ Nouvelle formation">
        <form action={saveCourse} className="grid gap-4">
          <div><label className="label">Titre</label><input name="title" required className="field" placeholder="Ex. : Trouver ton idée en 1 h" /></div>
          <div><label className="label">Résumé</label><textarea name="summary" rows={2} className="field" /></div>
          <div className="flex flex-wrap items-center gap-6">
            <div><label className="label">Ordre</label><input name="sort" type="number" defaultValue={courses.length} className="field !w-24" /></div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" name="published" className="accent-lime" /> Publier tout de suite</label>
          </div>
          <div><button className="btn-lime rounded-full px-6 py-2.5 text-sm font-bold">Créer</button></div>
        </form>
      </Card>
    </div>
  );
}
