import { isAdmin } from "@/lib/auth";
import { all } from "@/lib/db";

export const dynamic = "force-dynamic";

/** Export CSV des emails récoltés par le pop-up. */
export async function GET() {
  if (!(await isAdmin())) return new Response("Non autorisé", { status: 401 });
  const rows = await all<{ email: string; source: string; created_at: string }>(
    "SELECT email, source, created_at FROM subscribers ORDER BY id DESC",
  );
  const csv = ["email,source,date", ...rows.map((r) => [r.email, r.source, r.created_at].map((v) => `"${v.replace(/"/g, '""')}"`).join(","))].join("\n");
  return new Response(csv, {
    headers: { "content-type": "text/csv; charset=utf-8", "content-disposition": 'attachment; filename="inscrits-nosleepinboy.csv"' },
  });
}
