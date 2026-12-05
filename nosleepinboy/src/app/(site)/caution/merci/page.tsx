import Link from "next/link";

export default async function CautionMerci({ searchParams }: { searchParams: Promise<{ etat?: string }> }) {
  const { etat } = await searchParams;
  return (
    <div className="mx-auto max-w-lg px-5 py-24 text-center">
      {etat === "invalide" ? (
        <>
          <h1 className="font-display text-5xl">Lien expiré</h1>
          <p className="mt-3 text-soft">Ce lien de caution n'est plus valable. Contacte-nous si besoin.</p>
        </>
      ) : (
        <>
          <h1 className="font-display text-5xl">Caution validée ✅</h1>
          <p className="mt-3 text-soft">L'empreinte est bloquée sur ta carte, sans être débitée. Elle sera libérée au retour de la console.</p>
        </>
      )}
      <Link href="/compte" className="btn-sunset mt-8 inline-block rounded-full px-8 py-3 font-bold">Mon espace</Link>
    </div>
  );
}
