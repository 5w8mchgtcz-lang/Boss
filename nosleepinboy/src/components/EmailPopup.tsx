"use client";

import { useActionState, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { subscribe, type SubscribeState } from "@/lib/newsletter";

const KEY = "nsb-popup";
const DELAY_MS = 9000;
const SNOOZE_DAYS = 7;

/** Pop-up de capture d'email : s'ouvre après quelques secondes (ou quand la souris quitte la page), une fois par semaine au plus. */
export function EmailPopup() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const [state, action, pending] = useActionState<SubscribeState, FormData>(subscribe, null);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (/^\/(compte|reserver|reservation|paiement-demo|club\/(fil|formations|classement|recompenses|profil))/.test(path)) return;
    try {
      const v = localStorage.getItem(KEY);
      if (v === "done" || (v && Date.now() < Number(v))) return;
    } catch {}
    const show = () => setOpen(true);
    const t = setTimeout(show, DELAY_MS);
    const onLeave = (e: MouseEvent) => { if (e.clientY <= 0) show(); };
    document.addEventListener("mouseout", onLeave);
    return () => { clearTimeout(t); document.removeEventListener("mouseout", onLeave); };
  }, [path]);

  useEffect(() => {
    if (!open) return;
    input.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open]);

  useEffect(() => {
    if (state?.ok) try { localStorage.setItem(KEY, "done"); } catch {}
  }, [state]);

  function close() {
    setOpen(false);
    try { if (localStorage.getItem(KEY) !== "done") localStorage.setItem(KEY, String(Date.now() + SNOOZE_DAYS * 864e5)); } catch {}
  }

  if (!open) return null;
  return (
    <div className="popup-scrim fixed inset-0 z-[60] grid place-items-end bg-black/70 p-3 backdrop-blur-sm sm:place-items-center" onClick={close}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="popup-title"
        onClick={(e) => e.stopPropagation()}
        className="popup-card relative w-full max-w-[440px] overflow-hidden rounded-[28px] border border-white/10 bg-night-2 p-7 shadow-[0_0_80px_rgba(255,61,219,.25)]"
      >
        <button onClick={close} aria-label="Fermer" className="absolute right-4 top-4 grid h-9 w-9 place-items-center rounded-full bg-white/10 text-lg text-soft hover:bg-white/20 hover:text-white active:scale-95">×</button>
        {state?.ok ? (
          <div className="py-6 text-center">
            <p className="font-display text-[1.9rem]">C'est parti <em>🔥</em></p>
            <p className="mt-3 text-soft">{state.message}</p>
            <button onClick={close} className="btn-lime mt-6 rounded-full px-6 py-3 font-bold active:scale-[0.97]">Continuer</button>
          </div>
        ) : (
          <>
            <p className="eyebrow">Accès gratuit</p>
            <h2 id="popup-title" className="font-display mt-2 text-[2rem] leading-[1.05]">
              Pendant qu'ils dorment, <em>toi tu avances.</em>
            </h2>
            <p className="mt-3 text-[1.02rem] text-soft">
              Chaque semaine : mes méthodes pour lancer ton business, les coulisses du club et les dispos PS5 avant tout le monde.
            </p>
            <form action={action} className="mt-5 flex flex-col gap-3">
              <input type="hidden" name="source" value={path === "/" ? "accueil" : path.slice(1, 40)} />
              <input type="text" name="website" tabIndex={-1} autoComplete="off" className="hidden" aria-hidden />
              <label htmlFor="popup-email" className="sr-only">Ton email</label>
              <input
                ref={input}
                id="popup-email"
                name="email"
                type="email"
                required
                autoComplete="email"
                placeholder="ton@email.com"
                className="h-13 rounded-2xl border border-white/15 bg-black/40 px-4 py-3.5 text-[1.05rem] text-white placeholder:text-muted focus:border-lime focus:outline-none"
              />
              <button disabled={pending} className="btn-lime h-13 rounded-2xl py-3.5 text-[1.05rem] font-bold active:scale-[0.98] disabled:opacity-60">
                {pending ? "Un instant…" : "Je veux en être"}
              </button>
              {state && !state.ok && <p role="alert" className="text-sm text-danger">{state.message}</p>}
            </form>
            <p className="mt-4 text-[12px] leading-snug text-muted">
              Gratuit. Désinscription en un clic dans chaque email. Voir la{" "}
              <Link href="/confidentialite" className="underline">politique de confidentialité</Link>.
            </p>
          </>
        )}
      </div>
    </div>
  );
}
