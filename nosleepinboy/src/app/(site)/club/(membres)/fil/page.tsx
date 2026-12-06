import type { Metadata } from "next";
import Link from "next/link";
import { CHANNELS, feed, isChannel, requireViewer } from "@/lib/club";
import { Composer } from "@/components/ClubClient";
import { PostCard } from "@/components/Club";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Le fil du club" };

export default async function Fil({ searchParams }: { searchParams: Promise<{ canal?: string; page?: string }> }) {
  const [sp, viewer] = await Promise.all([searchParams, requireViewer()]);
  const channel = isChannel(sp.canal) ? sp.canal : null;
  const page = Math.max(0, Number(sp.page) || 0);
  const { posts, more } = await feed(viewer.id, channel, page);
  const tab = (c: string | null, label: string) => (
    <Link
      key={label}
      href={c ? `/club/fil?canal=${c}` : "/club/fil"}
      className={`whitespace-nowrap rounded-full px-4 py-1.5 text-sm font-semibold ${channel === c ? "bg-white text-night" : "bg-white/5 text-soft hover:bg-white/10"}`}
    >
      {label}
    </Link>
  );

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-[2.2rem]">Le <em>fil</em></h1>
        <p className="text-soft">{channel ? CHANNELS[channel].hint : "Discussions, questions et résultats de tous les membres."}</p>
      </div>
      <div className="flex gap-2 overflow-x-auto pb-1">
        {tab(null, "Tout")}
        {Object.entries(CHANNELS).map(([k, c]) => tab(k, c.label))}
      </div>
      <Composer channel={channel ?? "general"} isAdmin={viewer.kind === "admin"} />
      {posts.length === 0 && <p className="py-6 text-center text-soft">Rien ici pour l'instant. Sois le premier à poster !</p>}
      <div className="space-y-4">
        {posts.map((p) => (
          <PostCard key={p.id} p={p} viewer={viewer} />
        ))}
      </div>
      <div className="flex justify-between">
        {page > 0 ? (
          <Link href={`/club/fil?${channel ? `canal=${channel}&` : ""}page=${page - 1}`} className="text-sm font-semibold text-lime">← Plus récents</Link>
        ) : <span />}
        {more && (
          <Link href={`/club/fil?${channel ? `canal=${channel}&` : ""}page=${page + 1}`} className="text-sm font-semibold text-lime">Plus anciens →</Link>
        )}
      </div>
    </div>
  );
}
