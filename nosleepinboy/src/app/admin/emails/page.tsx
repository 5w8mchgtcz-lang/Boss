import { requireAdmin } from "@/lib/auth";
import { all } from "@/lib/db";
import { paris } from "@/lib/format";
import { Card } from "@/components/admin";

export const dynamic = "force-dynamic";

export default async function Emails({ searchParams }: { searchParams: Promise<{ id?: string }> }) {
  await requireAdmin();
  const { id } = await searchParams;
  const rows = await all<{ id: number; to_addr: string; subject: string; html: string; status: string; error: string | null; created_at: string }>(
    "SELECT * FROM email_log ORDER BY id DESC LIMIT 100",
  );
  const selected = rows.find((r) => String(r.id) === id) ?? null;
  return (
    <div className="space-y-6">
      <h1 className="font-display text-5xl">Emails envoyés</h1>
      {!process.env.RESEND_API_KEY && (
        <p className="rounded-2xl border border-danger/30 bg-danger/10 px-5 py-3 text-sm text-danger">
          Resend n'est pas configuré : les emails ne partent pas encore, mais tu peux les lire ici (liens de connexion compris).
        </p>
      )}
      <div className="grid gap-6 lg:grid-cols-[1fr_1.2fr]">
        <Card>
          <ul className="divide-y divide-white/5 text-sm">
            {rows.length === 0 && <li className="py-2 text-muted">Aucun email.</li>}
            {rows.map((r) => (
              <li key={r.id}>
                <a href={`/admin/emails?id=${r.id}`} className={`block rounded-xl px-2 py-2.5 hover:bg-white/5 ${String(r.id) === id ? "bg-white/10" : ""}`}>
                  <div className="flex justify-between gap-3">
                    <span className="truncate font-semibold">{r.subject}</span>
                    <span className={`shrink-0 text-xs ${r.status === "sent" ? "text-lime" : r.status === "error" ? "text-lime" : "text-danger"}`}>
                      {r.status === "sent" ? "envoyé" : r.status === "error" ? "erreur" : "non envoyé"}
                    </span>
                  </div>
                  <div className="text-xs text-muted">{r.to_addr} · {paris(r.created_at).toFormat("dd/MM HH:mm")}</div>
                  {r.error && <div className="text-xs text-lime">{r.error}</div>}
                </a>
              </li>
            ))}
          </ul>
        </Card>
        {selected && (
          <Card title={selected.subject}>
            <iframe srcDoc={`<base target="_blank">${selected.html}`} sandbox="allow-popups allow-popups-to-escape-sandbox" className="h-[640px] w-full rounded-xl bg-night" title="Aperçu" />
          </Card>
        )}
      </div>
    </div>
  );
}
