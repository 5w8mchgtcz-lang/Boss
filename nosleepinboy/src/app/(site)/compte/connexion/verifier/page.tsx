import { verifyLink } from "../../actions";

export const dynamic = "force-dynamic";

// Une page avec bouton (et pas une connexion directe au clic du lien) : les antivirus de messagerie
// qui « ouvrent » les liens ne consomment ainsi pas le lien à usage unique.
export default async function Verify({ searchParams }: { searchParams: Promise<{ token?: string }> }) {
  const { token } = await searchParams;
  return (
    <div className="mx-auto max-w-md px-5 py-24">
      <div className="glass rounded-[2rem] p-8 text-center">
        <h1 className="font-display text-4xl">Connexion</h1>
        <p className="mt-2 text-soft">Clique pour accéder à ton espace client.</p>
        <form action={verifyLink} className="mt-6">
          <input type="hidden" name="token" value={token ?? ""} />
          <button className="btn-sunset w-full rounded-full py-3.5 font-bold">Accéder à mon espace</button>
        </form>
      </div>
    </div>
  );
}
