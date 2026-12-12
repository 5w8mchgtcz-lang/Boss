import "server-only";
import { PDFDocument, StandardFonts, rgb, type PDFFont, type PDFPage } from "pdf-lib";
import { euros, paris, longDateTime } from "./format";
import type { Settings } from "./settings";
import type { Booking } from "./bookings";

// Les polices standard PDF n'acceptent que l'encodage WinAnsi : on remplace le reste.
const clean = (s: string) =>
  s
    .replace(/[  ]/g, " ")
    .replace(/[^\x20-\x7E -ÿ€’‘“”–—…•]/g, "");

export async function invoicePdf(b: Booking, s: Settings, kind: "invoice" | "credit"): Promise<Buffer> {
  const pdf = await PDFDocument.create();
  const page = pdf.addPage([595.28, 841.89]); // A4
  const font = await pdf.embedFont(StandardFonts.Helvetica);
  const bold = await pdf.embedFont(StandardFonts.HelveticaBold);
  const lime = rgb(1, 0.62, 0.24); // orange coucher de soleil
  const limeDark = rgb(0.85, 0.15, 0.55); // rose néon
  const ink = rgb(0.04, 0.05, 0.045);
  const grey = rgb(0.45, 0.48, 0.46);

  const text = (p: PDFPage, t: string, x: number, y: number, size = 10, f: PDFFont = font, color = ink) =>
    p.drawText(clean(t), { x, y, size, font: f, color });
  const right = (p: PDFPage, t: string, xRight: number, y: number, size = 10, f: PDFFont = font, color = ink) =>
    p.drawText(clean(t), { x: xRight - f.widthOfTextAtSize(clean(t), size), y, size, font: f, color });

  const isCredit = kind === "credit";
  const number = isCredit ? b.credit_note_number : b.invoice_number;
  const amount = isCredit ? b.refunded_cents : b.price_cents;
  const issued = isCredit ? (b.cancelled_at ?? new Date().toISOString()) : (b.paid_at ?? b.created_at);

  page.drawEllipse({ x: 72, y: 790, xScale: 22, yScale: 17, color: lime });
  text(page, s.businessName.toLowerCase(), 102, 776, 15, font, ink);
  text(page, isCredit ? "AVOIR" : "FACTURE", 50, 742, 20, bold, limeDark);
  right(page, `N° ${number ?? "-"}`, 545, 780, 12, bold);
  right(page, `Date : ${paris(issued).toFormat("dd/MM/yyyy")}`, 545, 764, 10);
  if (isCredit && b.invoice_number) right(page, `Réf. facture : ${b.invoice_number}`, 545, 750, 10);

  // Vendeur
  let y = 710;
  text(page, "Émetteur", 50, y, 9, bold, grey);
  y -= 15;
  const seller = [
    s.legalName || s.businessName,
    s.legalName ? `${s.businessName}, ${s.legalStatus}` : s.legalStatus,
    ...s.legalAddress.split("\n"),
    s.siret ? `SIRET : ${s.siret}` : "SIRET : à compléter",
    s.contactEmail,
    s.contactPhone,
  ].filter(Boolean);
  for (const l of seller) {
    text(page, l, 50, y, 10);
    y -= 13;
  }

  // Client
  let yc = 710;
  text(page, "Client", 320, yc, 9, bold, grey);
  yc -= 15;
  for (const l of [`${b.first_name} ${b.last_name}`, ...b.address.split("\n"), b.email, b.phone]) {
    text(page, l, 320, yc, 10);
    yc -= 13;
  }

  // Tableau
  y = Math.min(y, yc) - 30;
  page.drawRectangle({ x: 50, y: y - 6, width: 495, height: 22, color: lime });
  text(page, "Désignation", 58, y, 9, bold);
  right(page, "Montant", 537, y, 9, bold);
  y -= 28;
  const label = isCredit
    ? `Remboursement, annulation de la réservation ${b.ref}`
    : `Location console PS5 (pack complet), ${b.days} × 24 h`;
  text(page, label, 58, y, 10, bold);
  right(page, `${isCredit ? "-" : ""}${euros(amount)}`, 537, y, 10, bold);
  y -= 14;
  text(page, `Réservation ${b.ref}, retrait : ${b.pickup_point_label ?? ""}`, 58, y, 9, font, grey);
  y -= 12;
  text(page, `Du ${longDateTime(b.start_at)} au ${longDateTime(b.end_at)}`, 58, y, 9, font, grey);
  y -= 12;
  if (!isCredit) {
    text(page, `Contenu : ${s.packItems.join(", ")}. Jeux : ${s.games.join(", ")}.`, 58, y, 9, font, grey);
    y -= 12;
  }
  y -= 10;
  page.drawLine({ start: { x: 50, y }, end: { x: 545, y }, thickness: 0.6, color: grey });
  y -= 22;
  text(page, isCredit ? "Total remboursé" : "Total payé", 350, y, 11, bold);
  right(page, `${isCredit ? "-" : ""}${euros(amount)}`, 537, y, 13, bold, limeDark);
  y -= 16;
  right(page, s.vatMention, 537, y, 9, font, grey);
  y -= 30;
  text(
    page,
    isCredit
      ? "Remboursement effectué sur la carte bancaire utilisée lors du paiement."
      : `Payée par carte bancaire le ${paris(b.paid_at ?? b.created_at).toFormat("dd/MM/yyyy")}.`,
    50,
    y,
    9,
    font,
    grey,
  );
  if (!isCredit) {
    y -= 13;
    text(
      page,
      `Caution de ${euros(b.deposit_cents)} par empreinte bancaire, non débitée sauf dommage, perte ou retard (voir CGL).`,
      50,
      y,
      9,
      font,
      grey,
    );
  }

  text(page, `${s.businessName}, location de consoles de jeux`, 50, 40, 8, font, grey);
  return Buffer.from(await pdf.save());
}
