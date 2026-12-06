import "server-only";
import { sendEmail, layout, detailsTable, esc } from "./email";
import { euros, longDateTime } from "./format";
import { siteUrl, type Settings } from "./settings";
import { createMagicLink } from "./auth";
import { invoicePdf } from "./invoice";
import type { Booking } from "./bookings";

const adminUrl = (b: Booking) => `${siteUrl()}/admin/reservations/${b.id}`;

function bookingRows(b: Booking): [string, string][] {
  return [
    ["Référence", esc(b.ref)],
    ["Retrait", esc(longDateTime(b.start_at))],
    ["Retour", esc(longDateTime(b.end_at))],
    ["Point de retrait", esc(b.pickup_point_label ?? "")],
    ["Montant payé", euros(b.price_cents)],
  ];
}

function depositSentence(b: Booking, s: Settings) {
  if (b.deposit_status === "held")
    return `La caution de <b>${euros(b.deposit_cents)}</b> est bloquée sur ta carte par empreinte bancaire. Elle <b>n'est pas débitée</b> et sera libérée après le retour de la console en bon état.`;
  return `Une caution de <b>${euros(b.deposit_cents)}</b> sera bloquée sur ta carte par empreinte bancaire (non débitée) dans les ${s.depositAutoHoldDays} jours avant le retrait, puis libérée après le retour de la console en bon état.`;
}

export async function bookingConfirmed(b: Booking, s: Settings) {
  const link = await createMagicLink(b.email, 24 * 7);
  const pdf = await invoicePdf(b, s, "invoice");
  await sendEmail({
    to: b.email,
    subject: `Réservation confirmée, ${b.ref}`,
    html: layout({
      title: `C'est validé, ${esc(b.first_name)} ! 🎮`,
      body: `Ta PS5 est réservée. ${detailsTable(bookingRows(b))}
        <p><b>Dans le pack :</b> ${esc(s.packItems.join(", "))}.<br><b>Jeux :</b> ${esc(s.games.join(", "))}.</p>
        <p>${depositSentence(b, s)}</p>
        <p><b>Le jour J :</b> présente-toi au point de retrait avec ta pièce d'identité${b.is_minor ? " <b>et ton responsable légal</b>" : ""}.</p>
        <p style="color:#8a83b3;font-size:13px">Annulation : remboursement intégral jusqu'à ${s.fullRefundHours} h avant le retrait, ${s.partialRefundPercent} % ensuite, plus rien après l'heure de retrait. Ta facture est en pièce jointe.</p>`,
      cta: { label: "Accéder à mon espace", url: link },
    }),
    attachments: [{ filename: `Facture-${b.invoice_number}.pdf`, content: pdf }],
  });
  await sendEmail({
    to: s.adminNotifyEmail,
    subject: `🔔 Nouvelle réservation ${b.ref}, ${longDateTime(b.start_at)}`,
    html: layout({
      title: "Nouvelle réservation",
      body: `${detailsTable([
        ...bookingRows(b),
        ["Client", esc(`${b.first_name} ${b.last_name}`)],
        ["Téléphone", esc(b.phone)],
        ["Email", esc(b.email)],
        ["Mineur", b.is_minor ? `Oui, responsable : ${esc(b.guardian_name ?? "")} (${esc(b.guardian_phone ?? "")})` : "Non"],
        ["Caution", b.deposit_status === "held" ? "Empreinte bloquée ✅" : "Sera bloquée avant le retrait"],
      ])}`,
      cta: { label: "Ouvrir dans l'admin", url: adminUrl(b) },
    }),
  });
}

export async function reminder(b: Booking, s: Settings) {
  await sendEmail({
    to: b.email,
    subject: `Rappel : ta PS5 t'attend, ${longDateTime(b.start_at)}`,
    html: layout({
      title: "C'est bientôt ! ⏰",
      body: `Petit rappel pour ta location. ${detailsTable(bookingRows(b))}
        <p>N'oublie pas ta <b>pièce d'identité</b>${b.is_minor ? " et la présence de ton <b>responsable légal</b>" : ""}.</p>
        ${b.deposit_status !== "held" ? `<p>${depositSentence(b, s)}</p>` : ""}`,
      cta: { label: "Voir ma réservation", url: `${siteUrl()}/compte` },
    }),
  });
}

export async function depositActionRequired(b: Booking, s: Settings, url: string) {
  await sendEmail({
    to: b.email,
    subject: `Action requise : valide ta caution, ${b.ref}`,
    html: layout({
      title: "Valide ta caution",
      body: `Ta banque demande une validation pour bloquer la caution de <b>${euros(b.deposit_cents)}</b> (empreinte, <b>non débitée</b>) avant ton retrait du ${esc(longDateTime(b.start_at))}.
        <p>Ça prend 30 secondes. Sans caution validée, la console ne pourra pas être remise.</p>`,
      cta: { label: "Valider ma caution", url },
    }),
  });
  await adminInfo(
    b,
    s,
    `⚠️ Caution à valider par le client, ${b.ref}`,
    `L'empreinte automatique n'a pas pu être posée. Un lien a été envoyé au client. Lien : ${esc(url)}`,
  );
}

export async function depositReleased(b: Booking, _s: Settings) {
  await sendEmail({
    to: b.email,
    subject: `Caution libérée, ${b.ref}`,
    html: layout({
      title: "Merci, à la prochaine ! 👋",
      body: `La console est bien rentrée. L'empreinte de caution de <b>${euros(b.deposit_cents)}</b> a été libérée : rien ne sera débité. Selon ta banque, elle disparaît de ton compte sous quelques jours.`,
      cta: { label: "Réserver à nouveau", url: `${siteUrl()}/reserver` },
    }),
  });
}

export async function depositCaptured(b: Booking, _s: Settings, reason: string) {
  await sendEmail({
    to: b.email,
    subject: `Caution retenue, ${b.ref}`,
    html: layout({
      title: "Caution retenue",
      body: `Suite au retour de la console, <b>${euros(b.deposit_captured_cents)}</b> ont été prélevés sur la caution de ${euros(b.deposit_cents)}.
        <p><b>Motif :</b> ${esc(reason)}</p><p>Le reste de l'empreinte est libéré automatiquement. Pour toute contestation, réponds à cet email.</p>`,
    }),
  });
}

export async function bookingCancelled(b: Booking, s: Settings, by: "client" | "admin") {
  const attachments = b.refunded_cents > 0 ? [{ filename: `Avoir-${b.credit_note_number}.pdf`, content: await invoicePdf(b, s, "credit") }] : [];
  await sendEmail({
    to: b.email,
    subject: `Réservation annulée, ${b.ref}`,
    html: layout({
      title: "Réservation annulée",
      body: `${by === "client" ? "Ton annulation est bien prise en compte." : `${esc(s.businessName)} a dû annuler ta réservation. Désolé pour la gêne.`}
        ${detailsTable([
          ["Référence", esc(b.ref)],
          ["Retrait prévu", esc(longDateTime(b.start_at))],
          ["Remboursement", b.refunded_cents > 0 ? `${euros(b.refunded_cents)} (sous 5 à 10 jours sur ta carte)` : "Aucun"],
        ])}
        ${b.deposit_cents && b.deposit_status !== "none" ? "<p>L'empreinte de caution éventuelle est libérée.</p>" : ""}`,
    }),
    attachments,
  });
  await adminInfo(b, s, `Annulation ${b.ref}`, `Annulée par ${by === "client" ? "le client" : "toi"}. Remboursement : ${euros(b.refunded_cents)}.`);
}

export async function conflict(b: Booking, s: Settings) {
  await sendEmail({
    to: b.email,
    subject: `Créneau indisponible, remboursement, ${b.ref}`,
    html: layout({
      title: "Oups, créneau déjà pris",
      body: `Ton paiement est arrivé après la fin du délai de réservation et le créneau a été pris entre-temps. Tu as été <b>remboursé intégralement</b> (${euros(b.price_cents)}). Désolé ! Choisis un autre créneau :`,
      cta: { label: "Choisir un autre créneau", url: `${siteUrl()}/reserver` },
    }),
  });
  await adminInfo(b, s, `Conflit ${b.ref}`, "Paiement reçu après expiration sur un créneau déjà pris : client remboursé automatiquement.");
}

export async function adminInfo(b: Booking, s: Settings, subject: string, message: string) {
  await sendEmail({
    to: s.adminNotifyEmail,
    subject,
    html: layout({
      title: subject,
      body: `<p>${message}</p>${detailsTable(bookingRows(b))}`,
      cta: { label: "Ouvrir dans l'admin", url: adminUrl(b) },
    }),
  });
}

export async function magicLinkEmail(email: string, link: string) {
  await sendEmail({
    to: email,
    subject: "Ton lien de connexion Nosleepinboy",
    html: layout({
      title: "Connexion à ton espace",
      body: "Clique sur le bouton pour accéder à ton espace (réservations et club). Le lien est valable 1 heure et ne fonctionne qu'une fois.",
      cta: { label: "Me connecter", url: link },
      footer: "Tu n'as pas demandé ce lien ? Ignore simplement cet email.",
    }),
  });
}
