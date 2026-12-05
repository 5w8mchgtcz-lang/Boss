import { NextResponse } from "next/server";
import { runScheduledTasks } from "@/lib/bookings";

export const dynamic = "force-dynamic";

/** Tâches quotidiennes : cautions, rappels, expirations, suppression des pièces d'identité. */
export async function GET(req: Request) {
  const secret = process.env.CRON_SECRET;
  const auth = req.headers.get("authorization");
  const key = new URL(req.url).searchParams.get("key");
  if (!secret || (auth !== `Bearer ${secret}` && key !== secret)) {
    return NextResponse.json({ error: "non autorisé" }, { status: 401 });
  }
  const report = await runScheduledTasks();
  return NextResponse.json({ ok: true, report });
}
