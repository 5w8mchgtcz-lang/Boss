import { NextResponse } from "next/server";
import { getSettings, maxDuration } from "@/lib/settings";
import { monthAvailability } from "@/lib/rental";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  const url = new URL(req.url);
  const month = url.searchParams.get("month") ?? "";
  const days = Number(url.searchParams.get("days") ?? "1");
  if (!/^\d{4}-\d{2}$/.test(month)) return NextResponse.json({ error: "month invalide" }, { status: 400 });
  const s = await getSettings();
  if (!Number.isInteger(days) || days < 1 || days > maxDuration(s)) {
    return NextResponse.json({ error: "days invalide" }, { status: 400 });
  }
  const data = await monthAvailability(month, days, s);
  return NextResponse.json({ days: data }, { headers: { "Cache-Control": "no-store" } });
}
