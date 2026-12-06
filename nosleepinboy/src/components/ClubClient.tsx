"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useActionState, useRef, useState } from "react";
import { createPost, joinClub, updateProfile } from "@/app/(site)/club/actions";

const NAV = [
  ["/club", "Accueil"],
  ["/club/fil", "Fil"],
  ["/club/formations", "Formations"],
  ["/club/classement", "Classement"],
  ["/club/recompenses", "Récompenses"],
  ["/club/profil", "Profil"],
] as const;

export function ClubNav() {
  const path = usePathname();
  return (
    <nav className="sticky top-16 z-30 border-b border-white/5 bg-night/80 backdrop-blur-xl">
      <div className="mx-auto flex max-w-4xl gap-1 overflow-x-auto px-4 py-2.5 [scrollbar-width:none]">
        {NAV.map(([href, label]) => {
          const on = href === "/club" ? path === "/club" : path.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={`whitespace-nowrap rounded-full px-4 py-2 text-sm font-semibold transition ${on ? "bg-lime text-on-lime shadow-[0_0_18px_rgba(51,240,255,.35)]" : "text-soft hover:bg-white/10 hover:text-white"}`}
            >
              {label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}

type State = { error?: string; ok?: string } | null;

function Message({ state }: { state: State }) {
  if (!state) return null;
  return <p className={`text-sm ${state.error ? "text-danger" : "text-lime"}`}>{state.error ?? state.ok}</p>;
}

/** Réduit la photo dans le navigateur (1600 px max, JPEG) pour qu'elle passe vite. */
async function shrink(file: File): Promise<File> {
  if (!file.type.startsWith("image/") || file.type === "image/gif") return file;
  try {
    const bmp = await createImageBitmap(file);
    const scale = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bmp.width * scale);
    canvas.height = Math.round(bmp.height * scale);
    canvas.getContext("2d")!.drawImage(bmp, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((r) => canvas.toBlob(r, "image/jpeg", 0.82));
    return blob ? new File([blob], "photo.jpg", { type: "image/jpeg" }) : file;
  } catch {
    return file;
  }
}

export function Composer({ channel, isAdmin }: { channel: string; isAdmin: boolean }) {
  const [ch, setCh] = useState(channel || "general");
  const [preview, setPreview] = useState<string | null>(null);
  const photo = useRef<File | null>(null);
  const form = useRef<HTMLFormElement>(null);
  const [state, action, pending] = useActionState(async (prev: State, fd: FormData) => {
    fd.delete("image");
    if (photo.current) fd.set("image", photo.current);
    const r = await createPost(prev, fd);
    if (r?.ok) {
      form.current?.reset();
      photo.current = null;
      setPreview(null);
    }
    return r;
  }, null);

  return (
    <form ref={form} action={action} className="card space-y-3 rounded-[1.6rem] p-5">
      <div className="flex flex-wrap gap-2">
        {[
          ["general", "Général"],
          ["resultats", "🏆 Résultat"],
          ["questions", "Question"],
        ].map(([v, l]) => (
          <label key={v} className="cursor-pointer rounded-full bg-white/5 px-3.5 py-1.5 text-sm font-semibold text-soft has-[:checked]:bg-lime has-[:checked]:text-on-lime">
            <input type="radio" name="channel" value={v} checked={ch === v} onChange={() => setCh(v)} className="sr-only" />
            {l}
          </label>
        ))}
      </div>
      {ch === "resultats" && (
        <input name="headline" maxLength={120} placeholder="Ton résultat en une ligne (ex. : première vente !)" className="field" />
      )}
      <textarea
        name="body"
        required
        rows={3}
        maxLength={3000}
        placeholder={ch === "resultats" ? "Raconte : ce que tu as fait, ce qui a marché, ce que tu vas tester ensuite." : ch === "questions" ? "Pose ta question le plus précisément possible." : "Écris quelque chose à la communauté…"}
        className="field min-h-24 resize-y"
      />
      {preview && (
        <div className="relative inline-block">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={preview} alt="Aperçu de la photo" className="max-h-40 rounded-xl border border-line" />
          <button
            type="button"
            onClick={() => {
              photo.current = null;
              setPreview(null);
            }}
            className="absolute right-1.5 top-1.5 grid h-7 w-7 place-items-center rounded-full bg-black/70 text-sm text-white"
            aria-label="Retirer la photo"
          >
            ✕
          </button>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <label className="cursor-pointer rounded-full bg-white/5 px-3.5 py-2 text-sm font-semibold text-soft hover:bg-white/10">
          📷 Photo
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp,image/heic"
            className="sr-only"
            onChange={async (e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (!f) return;
              photo.current = await shrink(f);
              setPreview(URL.createObjectURL(photo.current));
            }}
          />
        </label>
        {isAdmin && (
          <label className="flex items-center gap-2 text-sm text-soft">
            <input type="checkbox" name="pin" className="accent-lime" /> Épingler
          </label>
        )}
        <span className="flex-1" />
        <Message state={state} />
        <button disabled={pending} className="btn-lime rounded-full px-6 py-2.5 text-sm font-bold">
          {pending ? "Envoi…" : "Publier"}
        </button>
      </div>
    </form>
  );
}

export function JoinForm({ email, firstName, pseudo, price }: { email?: string; firstName?: string; pseudo?: string; price: string }) {
  const [state, action, pending] = useActionState(joinClub, null);
  return (
    <form action={action} className="space-y-4">
      <div>
        <label className="label" htmlFor="email">Email</label>
        {email ? (
          <p className="field opacity-70">{email}</p>
        ) : (
          <input id="email" name="email" type="email" required autoComplete="email" className="field" />
        )}
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="label" htmlFor="first_name">Prénom</label>
          <input id="first_name" name="first_name" defaultValue={firstName} autoComplete="given-name" className="field" />
        </div>
        <div>
          <label className="label" htmlFor="display_name">Pseudo dans le club</label>
          <input id="display_name" name="display_name" required minLength={3} maxLength={24} defaultValue={pseudo} className="field" />
        </div>
      </div>
      <label className="flex items-start gap-3 text-sm text-soft">
        <input type="checkbox" name="accept_terms" required className="mt-1 accent-lime" />
        <span>
          J'accepte les <Link href="/cgv-club" target="_blank" className="text-white underline">conditions de l'abonnement</Link> : {price} par mois, renouvelé
          automatiquement, résiliable à tout moment.
        </span>
      </label>
      <label className="flex items-start gap-3 text-sm text-soft">
        <input type="checkbox" name="accept_waiver" required className="mt-1 accent-lime" />
        <span>
          Je veux accéder au club tout de suite et je renonce à mon droit de rétractation de 14 jours pour les contenus déjà accessibles.
        </span>
      </label>
      <button disabled={pending} className="btn-lime w-full rounded-full py-4 text-lg font-extrabold">
        {pending ? "Un instant…" : `Payer ${price} et entrer`}
      </button>
      <Message state={state} />
      <p className="text-center text-xs text-muted">Paiement sécurisé par Stripe. Aucun engagement.</p>
    </form>
  );
}

export function ProfileForm({ pseudo, bio }: { pseudo: string; bio: string }) {
  const [state, action, pending] = useActionState(updateProfile, null);
  return (
    <form action={action} className="space-y-4">
      <div>
        <label className="label" htmlFor="display_name">Pseudo</label>
        <input id="display_name" name="display_name" required minLength={3} maxLength={24} defaultValue={pseudo} className="field" />
      </div>
      <div>
        <label className="label" htmlFor="bio">Ton projet en une phrase</label>
        <textarea id="bio" name="bio" maxLength={280} rows={2} defaultValue={bio} className="field" placeholder="Ex. : je lance ma marque de vêtements" />
      </div>
      <div className="flex items-center gap-4">
        <button disabled={pending} className="btn-lime rounded-full px-6 py-2.5 text-sm font-bold">{pending ? "…" : "Enregistrer"}</button>
        <Message state={state} />
      </div>
    </form>
  );
}
