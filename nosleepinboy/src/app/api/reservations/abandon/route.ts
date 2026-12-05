import { NextResponse } from "next/server";
import { run } from "@/lib/db";
import { siteUrl } from "@/lib/settings";

export const dynamic = "force-dynamic";

/** Retour depuis Stripe sans payer : on libère tout de suite le créneau. */
export async function GET(req: Request) {
  const ref = new URL(req.url).searchParams.get("ref") ?? "";
  await run("UPDATE bookings SET status = 'expired' WHERE ref = ? AND status = 'pending'", [ref]);
  return NextResponse.redirect(`${siteUrl()}/reserver?annule=1`);
}
