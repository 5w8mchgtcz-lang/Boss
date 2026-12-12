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
  const subs = await all<{ email: string; source: string; created_at: string }>(
    "SELECT email, source, created_at FROM subscribers ORDER BY id DESC LIMIT 200",
  );
  const subCount = (await all<{ n: number }>("SELECT COUNT(*) AS n FROM subscribers"))[0]?.n ?? 0;
  return (
    <div className="space-y-6">
      <h1 className="font-display text-5xl">Emails</h1>
      <Card title={`Inscrits via le pop-up (${subCount})`}>
        {subs.length === 0 ? (
          <p className="text-sm text-muted">Personne pour l'instant. Le pop-up s'affiche après quelques secondes sur le site.</p>
        ) : (
          <>
            <a href="/admin/emails/inscrits" className="mb-3 inline-block rounded-full bg-white/10 px-4 py-2 text-sm font-semibold hover:bg-white/20">Télécharger la liste (CSV)</a>
            <ul className="max-h-72 divide-y divide-white/5 overflow-y-auto text-sm">
              {subs.map((r) => (
                <li key={r.email} className="flex justify-between gap-3 py-2">
                  <span className="truncate">{r.email}</span>
                  <span className="shrink-0 text-xs text-muted">{r.source} · {paris(r.created_at).toFormat("dd/MM HH:mm")}</span>
                </li>
              ))}
            </ul>
          </>
        )}
      </Card>
      <h2 className="font-display text-3xl">Emails envoyés</h2>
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
