import { NextResponse } from "next/server";
import { DateTime } from "luxon";
import { z } from "zod";
import { createPendingBooking } from "@/lib/bookings";

export const dynamic = "force-dynamic";

const MAX_FILE = 4 * 1024 * 1024;
const ALLOWED = ["image/jpeg", "image/png", "image/webp", "image/heic", "image/heif", "application/pdf"];

const schema = z.object({
  email: z.string().trim().email("Email invalide."),
  firstName: z.string().trim().min(1, "Prénom requis.").max(80),
  lastName: z.string().trim().min(1, "Nom requis.").max(80),
  phone: z
    .string()
    .trim()
    .min(8, "Téléphone invalide.")
    .max(25)
    .regex(/^[+0-9 ().-]+$/, "Téléphone invalide."),
  address: z.string().trim().min(8, "Adresse complète requise.").max(300),
  birthDate: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "Date de naissance invalide."),
  guardianName: z.string().trim().max(120).optional(),
  guardianPhone: z.string().trim().max(25).optional(),
  guardianEmail: z.string().trim().max(160).optional(),
  pickupPointId: z.coerce.number().int().positive("Choisis un point de retrait."),
  start: z.string().min(10, "Choisis un créneau."),
  days: z.coerce.number().int().min(1),
  acceptCgl: z.literal("on", { message: "Tu dois accepter les conditions générales de location." }),
  guardianConsent: z.string().optional(),
});

export async function POST(req: Request) {
  let form: FormData;
  try {
    form = await req.formData();
  } catch {
    return NextResponse.json({ error: "Formulaire invalide ou fichier trop lourd." }, { status: 400 });
  }
  const raw = Object.fromEntries([...form.entries()].filter(([, v]) => typeof v === "string"));
  for (const k of Object.keys(raw)) if (raw[k] === "") delete raw[k];
  const parsed = schema.safeParse(raw);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.issues[0]?.message ?? "Formulaire invalide." }, { status: 400 });
  }
  const d = parsed.data;

  const start = DateTime.fromISO(d.start, { zone: "utc" });
  const birth = DateTime.fromISO(d.birthDate);
  if (!start.isValid || !birth.isValid) return NextResponse.json({ error: "Date invalide." }, { status: 400 });
  const age = start.diff(birth, "years").years;
  if (age < 10 || age > 110) return NextResponse.json({ error: "Date de naissance invalide." }, { status: 400 });
  const isMinor = age < 18;
  if (isMinor) {
    if (!d.guardianName || !d.guardianPhone || !d.guardianEmail || !z.string().email().safeParse(d.guardianEmail).success) {
      return NextResponse.json({ error: "Pour un mineur, les coordonnées complètes du responsable légal sont obligatoires." }, { status: 400 });
    }
    if (d.guardianConsent !== "on") {
      return NextResponse.json({ error: "Le responsable légal doit donner son accord." }, { status: 400 });
    }
  }

  const file = form.get("idDocument");
  if (!(file instanceof File) || file.size === 0) {
    return NextResponse.json({ error: "Ajoute une photo de la pièce d'identité." }, { status: 400 });
  }
  if (file.size > MAX_FILE) return NextResponse.json({ error: "Pièce d'identité trop lourde (4 Mo max)." }, { status: 400 });
  if (!ALLOWED.includes(file.type)) {
    return NextResponse.json({ error: "Format de pièce d'identité non accepté (photo JPG/PNG ou PDF)." }, { status: 400 });
  }

  try {
    const r = await createPendingBooking({
      email: d.email,
      firstName: d.firstName,
      lastName: d.lastName,
      phone: d.phone,
      address: d.address,
      birthDate: d.birthDate,
      isMinor,
      guardianName: isMinor ? d.guardianName : undefined,
      guardianPhone: isMinor ? d.guardianPhone : undefined,
      guardianEmail: isMinor ? d.guardianEmail?.toLowerCase() : undefined,
      pickupPointId: d.pickupPointId,
      startIso: start.toUTC().toISO()!,
      days: d.days,
      idDoc: { mime: file.type, filename: file.name.slice(0, 120), data: Buffer.from(await file.arrayBuffer()) },
    });
    if (!r.ok) return NextResponse.json({ error: r.error }, { status: 409 });
    return NextResponse.json({ redirect: r.redirect });
  } catch (e) {
    console.error(e);
    return NextResponse.json({ error: "Erreur technique, réessaie dans un instant." }, { status: 500 });
  }
}
