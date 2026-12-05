import { NextResponse } from "next/server";
import { currentCustomer, isAdmin } from "@/lib/auth";
import { getBookingByRef } from "@/lib/bookings";
import { getSettings } from "@/lib/settings";
import { invoicePdf } from "@/lib/invoice";

export const dynamic = "force-dynamic";

export async function GET(req: Request, { params }: { params: Promise<{ ref: string }> }) {
  const { ref } = await params;
  const credit = new URL(req.url).searchParams.get("type") === "avoir";
  const b = await getBookingByRef(ref);
  if (!b) return new NextResponse("Introuvable", { status: 404 });
  const me = await currentCustomer();
  if (!(await isAdmin()) && me?.id !== b.customer_id) return new NextResponse("Non autorisé", { status: 403 });
  const number = credit ? b.credit_note_number : b.invoice_number;
  if (!number) return new NextResponse("Pas de document", { status: 404 });
  const pdf = await invoicePdf(b, await getSettings(), credit ? "credit" : "invoice");
  return new NextResponse(new Uint8Array(pdf), {
    headers: {
      "Content-Type": "application/pdf",
      "Content-Disposition": `inline; filename="${credit ? "Avoir" : "Facture"}-${number}.pdf"`,
      "Cache-Control": "private, no-store",
    },
  });
}
