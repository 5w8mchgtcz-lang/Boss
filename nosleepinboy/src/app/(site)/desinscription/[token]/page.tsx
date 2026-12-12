import Link from "next/link";
import { run } from "@/lib/db";

export const dynamic = "force-dynamic";

export default async function Unsubscribe({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  await run("DELETE FROM subscribers WHERE token = ?", [token]);
  return (
    <section className="mx-auto max-w-lg px-5 py-24 text-center">
      <h1 className="font-display text-[2.2rem]">C'est fait.</h1>
      <p className="mt-4 text-soft">Tu ne recevras plus nos emails. Tu peux revenir quand tu veux.</p>
      <Link href="/" className="btn-lime mt-8 inline-block rounded-full px-6 py-3 font-bold">Retour à l'accueil</Link>
    </section>
  );
}
