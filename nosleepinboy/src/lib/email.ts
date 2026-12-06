import "server-only";
import { Resend } from "resend";
import { run, nowIso } from "./db";

export type Attachment = { filename: string; content: Buffer };

let resend: Resend | null = null;

export async function sendEmail(opts: { to: string; subject: string; html: string; attachments?: Attachment[] }) {
  const to = opts.to.trim();
  if (!to) return;
  let status = "logged";
  let error: string | null = null;
  if (process.env.RESEND_API_KEY) {
    try {
      resend ??= new Resend(process.env.RESEND_API_KEY);
      const r = await resend.emails.send({
        from: process.env.EMAIL_FROM || "Nosleepinboy <onboarding@resend.dev>",
        to,
        subject: opts.subject,
        html: opts.html,
        attachments: opts.attachments?.map((a) => ({ filename: a.filename, content: a.content })),
      });
      if (r.error) {
        status = "error";
        error = r.error.message;
      } else status = "sent";
    } catch (e) {
      status = "error";
      error = e instanceof Error ? e.message : String(e);
    }
  } else {
    console.log(`[email non envoyé, Resend non configuré] À : ${to} | ${opts.subject}`);
  }
  await run("INSERT INTO email_log (to_addr, subject, html, status, error, created_at) VALUES (?, ?, ?, ?, ?, ?)", [
    to,
    opts.subject,
    opts.html,
    status,
    error,
    nowIso(),
  ]);
}

const esc = (s: string) =>
  s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export { esc };

/** Gabarit d'email sombre, compatible avec la plupart des messageries. */
export function layout(opts: { title: string; body: string; cta?: { label: string; url: string }; footer?: string }) {
  const cta = opts.cta
    ? `<tr><td style="padding:8px 32px 28px"><a href="${opts.cta.url}" style="display:inline-block;background:#33f0ff;color:#05030c;text-decoration:none;font-weight:700;padding:14px 26px;border-radius:999px;font-family:Arial,sans-serif">${esc(opts.cta.label)}</a></td></tr>`
    : "";
  return `<!doctype html><html lang="fr"><body style="margin:0;background:#07050d;padding:24px 0">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center">
<table role="presentation" width="560" cellspacing="0" cellpadding="0" style="max-width:560px;width:100%;background:#120d1e;border-radius:18px;border:1px solid #2b2142">
<tr><td style="padding:28px 32px 10px"><table role="presentation" cellspacing="0" cellpadding="0"><tr><td style="width:30px;height:30px;background:#ff9e3d;background-image:linear-gradient(180deg,#ffd36b,#ff9e3d 50%,#ff3fb4);border-radius:50%"></td><td style="padding-left:10px;font-family:Arial,sans-serif;font-size:15px;color:#fff;vertical-align:bottom">nosleepinboy</td></tr></table></td></tr>
<tr><td style="padding:0 32px 8px;font-family:Georgia,serif;font-size:28px;line-height:1.15;color:#fff;font-weight:400">${esc(opts.title)}</td></tr>
<tr><td style="padding:8px 32px 20px;font-family:Arial,sans-serif;font-size:15px;line-height:1.6;color:#d3cbe9">${opts.body}</td></tr>
${cta}
<tr><td style="padding:18px 32px 26px;border-top:1px solid #2b2142;font-family:Arial,sans-serif;font-size:12px;line-height:1.5;color:#9b90b8">${opts.footer ?? "Nosleepinboy, location de PS5. Une question ? Réponds simplement à cet email."}</td></tr>
</table></td></tr></table></body></html>`;
}

export function detailsTable(rows: [string, string][]) {
  return `<table role="presentation" cellspacing="0" cellpadding="0" style="width:100%;margin:12px 0;border-collapse:collapse">${rows
    .map(
      ([k, v]) =>
        `<tr><td style="padding:8px 0;color:#9b90b8;font-size:13px;width:42%;vertical-align:top;border-bottom:1px solid #2b2142">${esc(k)}</td><td style="padding:8px 0;color:#fff;font-size:14px;font-weight:600;border-bottom:1px solid #2b2142">${v}</td></tr>`,
    )
    .join("")}</table>`;
}
