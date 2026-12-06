import { one } from "@/lib/db";
import { getViewer } from "@/lib/club";

export const dynamic = "force-dynamic";

/** Photo jointe à un post : visible uniquement des membres. */
export async function GET(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  if (!(await getViewer())) return new Response("Réservé aux membres", { status: 403 });
  const { id } = await params;
  const img = await one<{ mime: string; data: ArrayBuffer }>(
    "SELECT i.mime, i.data FROM post_images i JOIN posts p ON p.id = i.post_id WHERE i.post_id = ? AND p.deleted_at IS NULL",
    [Number(id)],
  );
  if (!img) return new Response("Introuvable", { status: 404 });
  return new Response(new Uint8Array(img.data), {
    headers: { "Content-Type": img.mime, "Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff" },
  });
}
