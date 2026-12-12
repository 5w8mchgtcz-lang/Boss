"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { DateTime } from "luxon";

type SlotInfo = { time: string; iso: string; ok: boolean };
type DayInfo = { date: string; priceCents: number; slots: SlotInfo[]; free: number };
type Point = { id: number; name: string; address: string; details: string };
type Props = {
  settings: {
    maxDays: number;
    depositCents: number;
    weekdayPriceCents: number;
    weekendPriceCents: number;
    fullRefundHours: number;
    partialRefundPercent: number;
    maxAdvanceDays: number;
  };
  points: Point[];
  prefill: null | { email: string; firstName: string; lastName: string; phone: string; address: string; birthDate: string };
};

const ZONE = "Europe/Paris";
const euros = (c: number) => `${(c / 100).toLocaleString("fr-FR", { maximumFractionDigits: 2 })} €`;
const fmt = (iso: string) => {
  const d = DateTime.fromISO(iso, { zone: "utc" }).setZone(ZONE).setLocale("fr");
  const h = d.hour === 0 && d.minute === 0 ? "minuit" : d.toFormat("HH'h'mm");
  return `${d.toFormat("cccc d LLLL")} à ${h}`;
};

/** Réduit les photos (souvent 5 à 10 Mo sur téléphone) avant l'envoi. */
async function compressImage(file: File): Promise<File> {
  if (!file.type.startsWith("image/") || file.type === "image/heic" || file.type === "image/heif") return file;
  try {
    const bmp = await createImageBitmap(file);
    const scale = Math.min(1, 2000 / Math.max(bmp.width, bmp.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bmp.width * scale);
    canvas.height = Math.round(bmp.height * scale);
    canvas.getContext("2d")!.drawImage(bmp, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((r) => canvas.toBlob(r, "image/jpeg", 0.85));
    if (!blob) return file;
    return new File([blob], file.name.replace(/\.\w+$/, "") + ".jpg", { type: "image/jpeg" });
  } catch {
    return file;
  }
}

function Step({ n, title, children, done }: { n: number; title: string; children: React.ReactNode; done?: boolean }) {
  return (
    <section className="card mt-6 rounded-[1.75rem] p-5 md:p-8">
      <div className="mb-5 flex items-center gap-3">
        <span
          className={`grid h-9 w-9 place-items-center rounded-full text-sm font-extrabold ${
            done ? "bg-lime text-night" : "step-num"
          }`}
        >
          {done ? "✓" : n}
        </span>
        <h2 className="text-xl font-bold">{title}</h2>
      </div>
      {children}
    </section>
  );
}

export function BookingForm({ settings, points, prefill }: Props) {
  const today = DateTime.now().setZone(ZONE);
  const [days, setDays] = useState(1);
  const [month, setMonth] = useState(today.startOf("month"));
  const [data, setData] = useState<DayInfo[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [date, setDate] = useState<string | null>(null);
  const [slot, setSlot] = useState<string | null>(null);
  const [pointId, setPointId] = useState<number | null>(points.length === 1 ? points[0].id : null);
  const [f, setF] = useState({
    email: prefill?.email ?? "",
    firstName: prefill?.firstName ?? "",
    lastName: prefill?.lastName ?? "",
    phone: prefill?.phone ?? "",
    address: prefill?.address ?? "",
    birthDate: prefill?.birthDate ?? "",
    guardianName: "",
    guardianPhone: "",
    guardianEmail: "",
  });
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [accept, setAccept] = useState(false);
  const [guardianConsent, setGuardianConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const monthKey = month.toFormat("yyyy-MM");
  useEffect(() => {
    let cancel = false;
    setLoading(true);
    fetch(`/api/availability?month=${monthKey}&days=${days}`, { cache: "no-store" })
      .then((r) => r.json())
      .then((j) => !cancel && setData(j.days ?? []))
      .catch(() => !cancel && setData([]))
      .finally(() => !cancel && setLoading(false));
    return () => {
      cancel = true;
    };
  }, [monthKey, days]);

  // Si la durée change, le créneau choisi peut ne plus être libre.
  useEffect(() => {
    if (!data || !date) return;
    const d = data.find((x) => x.date === date);
    if (d && slot && !d.slots.find((s) => s.iso === slot)?.ok) setSlot(null);
  }, [data, date, slot]);

  const dayInfo = data?.find((d) => d.date === date) ?? null;
  const price = dayInfo?.priceCents ?? null;
  const endIso = slot ? DateTime.fromISO(slot).plus({ days }).toUTC().toISO()! : null;

  const isMinor = useMemo(() => {
    if (!f.birthDate || !slot) return false;
    const b = DateTime.fromISO(f.birthDate);
    return b.isValid && DateTime.fromISO(slot).diff(b, "years").years < 18;
  }, [f.birthDate, slot]);

  const grid = useMemo(() => {
    const first = month.startOf("month");
    const pad = first.weekday - 1;
    const cells: (DayInfo | null)[] = Array(pad).fill(null);
    for (let d = 0; d < first.daysInMonth!; d++) {
      const key = first.plus({ days: d }).toISODate()!;
      cells.push(data?.find((x) => x.date === key) ?? { date: key, priceCents: 0, slots: [], free: 0 });
    }
    return cells;
  }, [month, data]);

  const canPrev = month > today.startOf("month");
  const canNext = month < today.plus({ days: settings.maxAdvanceDays }).startOf("month");

  const infoOk =
    f.email && f.firstName && f.lastName && f.phone && f.address && f.birthDate && (!isMinor || (f.guardianName && f.guardianPhone && f.guardianEmail && guardianConsent));
  const ready = slot && pointId && infoOk && file && accept;

  async function onFile(e: React.ChangeEvent<HTMLInputElement>) {
    const raw = e.target.files?.[0];
    if (!raw) return;
    setError(null);
    const out = await compressImage(raw);
    if (out.size > 4 * 1024 * 1024) {
      setError("Fichier trop lourd (4 Mo max). Prends une photo plutôt qu'un scan haute définition.");
      return;
    }
    setFile(out);
    setPreview(out.type.startsWith("image/") && out.type !== "image/heic" ? URL.createObjectURL(out) : null);
  }

  async function submit() {
    if (!ready || !slot) return;
    setSubmitting(true);
    setError(null);
    const fd = new FormData();
    Object.entries(f).forEach(([k, v]) => fd.append(k, v));
    fd.append("pickupPointId", String(pointId));
    fd.append("start", slot);
    fd.append("days", String(days));
    fd.append("acceptCgl", "on");
    if (guardianConsent) fd.append("guardianConsent", "on");
    fd.append("idDocument", file!);
    try {
      const r = await fetch("/api/reservations", { method: "POST", body: fd });
      const j = await r.json();
      if (!r.ok) throw new Error(j.error ?? "Erreur");
      window.location.href = j.redirect;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur");
      setSubmitting(false);
      // le créneau a peut-être été pris : on rafraîchit
      fetch(`/api/availability?month=${monthKey}&days=${days}`, { cache: "no-store" })
        .then((r) => r.json())
        .then((j) => setData(j.days ?? []));
    }
  }

  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
    setF((p) => ({ ...p, [k]: e.target.value }));

  return (
    <div className="lg:grid lg:grid-cols-[1fr_340px] lg:gap-8">
      <div>
        {/* 1. Créneau */}
        <Step n={1} title="Date et heure de retrait" done={!!slot}>
          <div className="mb-5 flex flex-wrap items-center gap-2">
            <span className="mr-1 text-sm text-soft">Durée :</span>
            {[1, 2, 3, 7].filter((n) => n <= settings.maxDays).map((n) => (
              <button
                key={n}
                type="button"
                onClick={() => setDays(n)}
                className={`min-h-11 rounded-full px-4 py-2 text-sm font-semibold transition ${
                  days === n ? "bg-lime text-night" : "bg-white/5 text-soft hover:bg-white/10"
                }`}
              >
                {n === 7 ? "1 semaine" : `${n * 24} h`}
              </button>
            ))}
            <span className="ml-1 inline-flex items-center gap-1 rounded-full bg-white/5 p-1">
              <button
                type="button"
                onClick={() => setDays((d) => Math.max(1, d - 1))}
                disabled={days <= 1}
                className="grid h-9 w-9 place-items-center rounded-full text-lg text-white hover:bg-white/10 disabled:opacity-30"
                aria-label="Un jour de moins"
              >
                −
              </button>
              <span className="min-w-[4.5rem] text-center text-sm font-semibold text-white" aria-live="polite">
                {days} jour{days > 1 ? "s" : ""}
              </span>
              <button
                type="button"
                onClick={() => setDays((d) => Math.min(settings.maxDays, d + 1))}
                disabled={days >= settings.maxDays}
                className="grid h-9 w-9 place-items-center rounded-full text-lg text-white hover:bg-white/10 disabled:opacity-30"
                aria-label="Un jour de plus"
              >
                +
              </button>
            </span>
          </div>

          <div className="flex items-center justify-between">
            <button
              type="button"
              disabled={!canPrev}
              onClick={() => setMonth((m) => m.minus({ months: 1 }))}
              className="rounded-full bg-white/5 px-4 py-2 text-sm disabled:opacity-30"
              aria-label="Mois précédent"
            >
              ←
            </button>
            <p className="font-display text-2xl capitalize">{month.setLocale("fr").toFormat("LLLL yyyy")}</p>
            <button
              type="button"
              disabled={!canNext}
              onClick={() => setMonth((m) => m.plus({ months: 1 }))}
              className="rounded-full bg-white/5 px-4 py-2 text-sm disabled:opacity-30"
              aria-label="Mois suivant"
            >
              →
            </button>
          </div>

          <div className={`mt-4 grid grid-cols-7 gap-1.5 text-center transition-opacity ${loading ? "opacity-50" : ""}`}>
            {["L", "M", "M", "J", "V", "S", "D"].map((d, i) => (
              <span key={i} className="pb-1 text-xs font-semibold text-muted">
                {d}
              </span>
            ))}
            {grid.map((c, i) =>
              c === null ? (
                <span key={i} />
              ) : (
                <button
                  key={c.date}
                  data-date={c.date}
                  type="button"
                  disabled={c.free === 0}
                  onClick={() => {
                    setDate(c.date);
                    setSlot(null);
                  }}
                  className={`flex aspect-square flex-col items-center justify-center rounded-xl text-sm font-bold transition md:aspect-[1.15] ${
                    date === c.date
                      ? "bg-lime text-night "
                      : c.free === 0
                        ? "text-white/20 line-through decoration-white/10"
                        : "bg-white/5 hover:bg-white/10"
                  }`}
                >
                  {Number(c.date.slice(8))}
                  {c.free > 0 && (
                    <span className={`text-[10px] font-semibold ${date === c.date ? "text-white/90" : c.priceCents > settings.weekdayPriceCents * days ? "text-lime-2" : "text-lime"}`}>
                      {euros(c.priceCents)}
                    </span>
                  )}
                </button>
              ),
            )}
          </div>

          {dayInfo && (
            <div className="mt-6">
              <p className="mb-3 text-sm text-soft">
                Heure de retrait le <b className="text-white">{DateTime.fromISO(dayInfo.date).setLocale("fr").toFormat("cccc d LLLL")}</b> :
              </p>
              <div className="grid grid-cols-4 gap-2 sm:grid-cols-6 md:grid-cols-7">
                {dayInfo.slots.map((s) => (
                  <button
                    key={s.iso}
                    data-slot={s.time}
                    type="button"
                    disabled={!s.ok}
                    onClick={() => setSlot(s.iso)}
                    className={`rounded-xl py-2.5 text-sm font-semibold transition ${
                      slot === s.iso
                        ? "bg-lime text-night"
                        : s.ok
                          ? "bg-white/5 hover:bg-white/15"
                          : "cursor-not-allowed text-white/20 line-through"
                    }`}
                  >
                    {s.time === "00:00" ? "00h" : s.time.replace(":", "h")}
                  </button>
                ))}
              </div>
              {slot && endIso && (
                <p className="mt-4 rounded-2xl bg-white/5 px-4 py-3 text-sm text-soft">
                  Retrait <b className="text-white">{fmt(slot)}</b>, retour <b className="text-white">{fmt(endIso)}</b>.
                </p>
              )}
            </div>
          )}
        </Step>

        {/* 2. Point de retrait */}
        <Step n={2} title="Point de retrait" done={!!pointId}>
          <div className="grid gap-3 sm:grid-cols-2">
            {points.map((p) => (
              <label
                key={p.id}
                className={`cursor-pointer rounded-2xl border p-4 transition ${
                  pointId === p.id ? "border-lime bg-danger/10" : "border-white/10 bg-white/5 hover:border-white/25"
                }`}
              >
                <input type="radio" name="point" className="sr-only" checked={pointId === p.id} onChange={() => setPointId(p.id)} />
                <p className="font-bold">📍 {p.name}</p>
                <p className="mt-1 text-sm text-soft">{p.address}</p>
                {p.details && <p className="mt-1 text-xs text-muted">{p.details}</p>}
              </label>
            ))}
          </div>
        </Step>

        {/* 3. Infos */}
        <Step n={3} title="Tes informations" done={!!infoOk}>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label" htmlFor="firstName">Prénom</label>
              <input id="firstName" className="field" autoComplete="given-name" value={f.firstName} onChange={set("firstName")} />
            </div>
            <div>
              <label className="label" htmlFor="lastName">Nom</label>
              <input id="lastName" className="field" autoComplete="family-name" value={f.lastName} onChange={set("lastName")} />
            </div>
            <div>
              <label className="label" htmlFor="email">Email</label>
              <input id="email" type="email" className="field" autoComplete="email" value={f.email} onChange={set("email")} />
            </div>
            <div>
              <label className="label" htmlFor="phone">Téléphone</label>
              <input id="phone" type="tel" className="field" autoComplete="tel" value={f.phone} onChange={set("phone")} placeholder="06 12 34 56 78" />
            </div>
            <div className="sm:col-span-2">
              <label className="label" htmlFor="address">Adresse complète</label>
              <input id="address" className="field" autoComplete="street-address" value={f.address} onChange={set("address")} placeholder="N°, rue, code postal, ville" />
            </div>
            <div>
              <label className="label" htmlFor="birthDate">Date de naissance</label>
              <input id="birthDate" type="date" className="field [color-scheme:dark]" value={f.birthDate} onChange={set("birthDate")} />
            </div>
          </div>

          {isMinor && (
            <div className="mt-6 rounded-2xl border border-lime/30 bg-lime/5 p-5">
              <p className="font-bold text-lime">Tu as moins de 18 ans : un parent ou responsable légal est obligatoire.</p>
              <p className="mt-1 text-sm text-soft">
                Il doit envoyer <b>sa</b> pièce d'identité ci-dessous, payer avec sa carte et être présent au retrait.
              </p>
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="label" htmlFor="gName">Nom du responsable</label>
                  <input id="gName" className="field" value={f.guardianName} onChange={set("guardianName")} />
                </div>
                <div>
                  <label className="label" htmlFor="gPhone">Son téléphone</label>
                  <input id="gPhone" type="tel" className="field" value={f.guardianPhone} onChange={set("guardianPhone")} />
                </div>
                <div>
                  <label className="label" htmlFor="gEmail">Son email</label>
                  <input id="gEmail" type="email" className="field" value={f.guardianEmail} onChange={set("guardianEmail")} />
                </div>
              </div>
              <label className="mt-4 flex items-start gap-3 text-sm text-soft">
                <input type="checkbox" className="mt-1 h-4 w-4 accent-lime" checked={guardianConsent} onChange={(e) => setGuardianConsent(e.target.checked)} />
                Je suis le responsable légal, j'autorise cette location et je me porte garant du matériel et de la caution.
              </label>
            </div>
          )}
        </Step>

        {/* 4. Pièce d'identité */}
        <Step n={4} title={isMinor ? "Pièce d'identité du responsable légal" : "Pièce d'identité"} done={!!file}>
          <p className="mb-4 text-sm text-soft">
            Carte d'identité, passeport ou permis. Elle sert uniquement à sécuriser la location et est <b className="text-white">supprimée automatiquement</b> après le retour de la console.
          </p>
          <label className="flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed border-white/15 bg-white/[.03] p-6 text-center transition hover:border-lime/60">
            {preview ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={preview} alt="Aperçu de la pièce d'identité" className="max-h-48 rounded-xl" />
            ) : file ? (
              <p className="font-semibold">📄 {file.name}</p>
            ) : (
              <>
                <span className="text-3xl">🪪</span>
                <span className="font-semibold">Prendre une photo ou choisir un fichier</span>
                <span className="text-xs text-muted">JPG, PNG ou PDF, 4 Mo max</span>
              </>
            )}
            <input type="file" accept="image/*,application/pdf" className="sr-only" onChange={onFile} />
            {file && <span className="text-xs text-lime underline">Changer</span>}
          </label>
        </Step>

        {/* 5. Validation (mobile) */}
        <div className="lg:hidden">
          {summary()}
        </div>
      </div>

      <aside className="hidden lg:block">
        <div className="sticky top-24">
          {summary()}
        </div>
      </aside>
    </div>
  );

  function summary() {
    return (
      <div className="card mt-6 rounded-[1.75rem] p-6">
        <p className="font-display text-2xl">Récap</p>
        <dl className="mt-4 space-y-3 text-sm">
          <div className="flex justify-between gap-4">
            <dt className="text-muted">Pack</dt>
            <dd className="text-right font-semibold">PS5, 2 manettes, HDMI, 5 jeux</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted">Durée</dt>
            <dd className="font-semibold">{days * 24} h</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted">Retrait</dt>
            <dd className="text-right font-semibold">{slot ? fmt(slot) : "-"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted">Retour</dt>
            <dd className="text-right font-semibold">{endIso ? fmt(endIso) : "-"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted">Point</dt>
            <dd className="text-right font-semibold">{points.find((p) => p.id === pointId)?.name ?? "-"}</dd>
          </div>
        </dl>
        <div className="mt-5 flex items-end justify-between border-t border-white/10 pt-5">
          <span className="text-soft">À payer</span>
          <span className="font-display text-lime text-5xl">{price && slot ? euros(price) : "-"}</span>
        </div>
        <p className="mt-3 rounded-xl bg-white/5 px-3 py-2 text-xs leading-relaxed text-soft">
          💳 + caution de <b className="text-white">{euros(settings.depositCents)}</b> par <b className="text-white">empreinte bancaire</b> : bloquée avant le retrait, <b className="text-white">non débitée</b>, libérée au retour.
        </p>
        <label className="mt-4 flex items-start gap-3 text-xs leading-relaxed text-soft">
          <input type="checkbox" className="mt-0.5 h-4 w-4 shrink-0 accent-lime" checked={accept} onChange={(e) => setAccept(e.target.checked)} />
          <span>
            J'accepte les{" "}
            <Link href="/cgl" target="_blank" className="text-white underline">conditions générales de location</Link>, dont la caution et l'annulation : remboursement à 100 % jusqu'à {settings.fullRefundHours} h avant le retrait, {settings.partialRefundPercent} % ensuite, 0 % après l'heure de retrait.
          </span>
        </label>
        {error && <p className="mt-4 rounded-xl border border-danger/50 bg-danger/10 px-3 py-2 text-sm text-danger">{error}</p>}
        <button type="button" onClick={submit} disabled={!ready || submitting} className="btn-lime mt-5 w-full rounded-full py-4 text-lg font-extrabold">
          {submitting ? "Redirection…" : price && slot ? `Payer ${euros(price)}` : "Payer"}
        </button>
        {!ready && (
          <p className="mt-3 text-center text-xs text-muted">
            {!slot ? "Choisis un créneau" : !pointId ? "Choisis un point de retrait" : !infoOk ? "Complète tes informations" : !file ? "Ajoute ta pièce d'identité" : "Accepte les conditions"}
          </p>
        )}
        <p className="mt-3 text-center text-[11px] text-muted">🔒 Paiement sécurisé par Stripe. Ton compte client est créé automatiquement.</p>
      </div>
    );
  }
}
