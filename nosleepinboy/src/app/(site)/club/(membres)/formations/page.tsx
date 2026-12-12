import type { Metadata } from "next";
import Link from "next/link";
import { coursesFor, requireViewer } from "@/lib/club";
import { ProgressBar } from "@/components/Club";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Formations" };

export default async function Formations() {
  const viewer = await requireViewer();
  const courses = await coursesFor(viewer.id);
  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-[2.2rem]">Les <em>formations</em></h1>
        <p className="text-soft">Avance à ton rythme. Chaque leçon validée te rapporte des points.</p>
      </div>
      {courses.length === 0 && <p className="text-soft">Les premières formations arrivent très vite.</p>}
      <div className="grid gap-4 sm:grid-cols-2">
        {courses.map((c, i) => {
          const pct = c.lessons ? c.done / c.lessons : 0;
          return (
            <Link key={c.id} href={`/club/formations/${c.id}`} className="card block rounded-[1.6rem] p-6 transition hover:border-lime-line">
              <p className="font-grotesk text-sm font-semibold text-lime">Formation {i + 1}</p>
              <h2 className="font-display mt-1 text-[1.4rem] leading-tight">{c.title}</h2>
              {c.summary && <p className="mt-2 text-sm leading-relaxed text-soft">{c.summary}</p>}
              <div className="mt-5 flex items-center gap-3">
                <ProgressBar value={pct} className="flex-1" />
                <span className="font-grotesk text-sm font-bold text-white">{c.done}/{c.lessons}</span>
              </div>
              {c.lessons > 0 && c.done === c.lessons && <p className="mt-3 text-sm font-semibold text-sun">✓ Terminée</p>}
            </Link>
          );
        })}
      </div>
    </div>
  );
}
