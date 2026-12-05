import { notFound, redirect } from "next/navigation";
import { getBookingByRef, confirmBooking } from "@/lib/bookings";
import { isDemo } from "@/lib/stripe";
import { euros, longDateTime } from "@/lib/format";

export const dynamic = "force-dynamic";

async function pay(formData: FormData) {
  "use server";
  if (!isDemo()) return;
  const ref = String(formData.get("ref"));
  const b = await getBookingByRef(ref);
  if (!b) return;
  await confirmBooking(b.id, { paymentIntentId: null, paymentMethodId: null });
  redirect(`/reservation/confirmation?ref=${ref}`);
}

export default async function DemoPayment({ params }: { params: Promise<{ ref: string }> }) {
  if (!isDemo()) notFound();
  const { ref } = await params;
  const b = await getBookingByRef(ref);
  if (!b) notFound();
  return (
    <div className="mx-auto max-w-md px-5 py-16">
      <div className="glass rounded-[2rem] p-8">
        <p className="inline-block rounded-full bg-sun px-3 py-1 text-xs font-bold text-night">MODE DÉMO</p>
        <h1 className="font-display mt-4 text-4xl">Paiement simulé</h1>
        <p className="mt-2 text-sm text-soft">
          Ici s'affichera la page de paiement sécurisée Stripe une fois tes clés configurées. Aucune carte n'est débitée en démo.
        </p>
        <dl className="mt-6 space-y-2 text-sm">
          <div className="flex justify-between"><dt className="text-muted">Réf.</dt><dd className="font-semibold">{b.ref}</dd></div>
          <div className="flex justify-between gap-4"><dt className="text-muted">Retrait</dt><dd className="text-right font-semibold">{longDateTime(b.start_at)}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Montant</dt><dd className="font-display text-sunset text-3xl">{euros(b.price_cents)}</dd></div>
        </dl>
        {b.status === "pending" ? (
          <form action={pay} className="mt-8">
            <input type="hidden" name="ref" value={b.ref} />
            <button className="btn-sunset w-full rounded-full py-4 text-lg font-extrabold">Simuler le paiement</button>
          </form>
        ) : (
          <p className="mt-8 text-sm text-soft">Statut actuel : {b.status}</p>
        )}
      </div>
    </div>
  );
}
