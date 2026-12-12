import type { Metadata } from "next";
import { getSettings, maxDuration, getPickupPoints } from "@/lib/settings";
import { currentCustomer } from "@/lib/auth";
import { BookingForm } from "./BookingForm";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Réserver une PS5" };

export default async function ReserverPage({ searchParams }: { searchParams: Promise<{ annule?: string }> }) {
  const [s, points, customer, sp] = await Promise.all([getSettings(), getPickupPoints(), currentCustomer(), searchParams]);
  return (
    <div className="relative">
      <div className="halo absolute inset-x-0 top-0 -z-10 h-96" />
      <div className="mx-auto max-w-5xl px-5 pb-24 pt-12">
        <p className="eyebrow">[ Réservation ]</p>
        <h1 className="font-display mt-2 text-5xl md:text-6xl">Choisis ton créneau</h1>
        <p className="mt-2 max-w-xl text-soft">
          {s.packItems.join(", ")} et {s.games.length} jeux. Retrait tous les jours de {s.openHour} h à minuit, retour 24 h plus tard.
        </p>
        {sp.annule && (
          <p className="mt-6 rounded-2xl border border-lime/30 bg-lime/10 px-5 py-3 text-sm text-lime">
            Paiement annulé : ta réservation n'a pas été enregistrée. Tu peux recommencer quand tu veux.
          </p>
        )}
        <BookingForm
          settings={{
            maxDays: maxDuration(s),
            depositCents: s.depositCents,
            weekdayPriceCents: s.weekdayPriceCents,
            weekendPriceCents: s.weekendPriceCents,
            fullRefundHours: s.fullRefundHours,
            partialRefundPercent: s.partialRefundPercent,
            maxAdvanceDays: s.maxAdvanceDays,
          }}
          points={points.map((p) => ({ id: p.id, name: p.name, address: p.address, details: p.details }))}
          prefill={
            customer
              ? {
                  email: customer.email,
                  firstName: customer.first_name ?? "",
                  lastName: customer.last_name ?? "",
                  phone: customer.phone ?? "",
                  address: customer.address ?? "",
                  birthDate: customer.birth_date ?? "",
                }
              : null
          }
        />
      </div>
    </div>
  );
}
