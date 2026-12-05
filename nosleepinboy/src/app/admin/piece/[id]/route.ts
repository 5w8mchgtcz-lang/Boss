import { NextResponse } from "next/server";
import { isAdmin } from "@/lib/auth";
import { one } from "@/lib/db";

export const dynamic = "force-dynamic";

export async function GET(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  if (!(await isAdmin())) return new NextResponse("Non autorisé", { status: 403 });
  const { id } = await params;
  const doc = await one<{ mime: string; filename: string; data: ArrayBuffer | null }>(
    "SELECT mime, filename, data FROM id_documents WHERE booking_id = ?",
    [Number(id)],
  );
  if (!doc?.data) return new NextResponse("Introuvable", { status: 404 });
  return new NextResponse(new Uint8Array(doc.data), {
    headers: {
      "Content-Type": doc.mime,
      "Content-Disposition": `inline; filename="piece-identite-${id}"`,
      "Cache-Control": "private, no-store",
      "X-Robots-Tag": "noindex",
    },
  });
}
