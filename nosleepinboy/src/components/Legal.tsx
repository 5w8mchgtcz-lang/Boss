export function LegalPage({ title, updated, children }: { title: string; updated: string; children: React.ReactNode }) {
  return (
    <div className="mx-auto max-w-3xl px-5 py-16">
      <h1 className="font-display text-5xl md:text-6xl">{title}</h1>
      <p className="mt-2 text-sm text-muted">Dernière mise à jour : {updated}</p>
      <div className="prose-legal mt-8">{children}</div>
    </div>
  );
}

/** Affiche la valeur, ou un surlignage jaune « à compléter » si elle est vide. */
export function V({ v, todo }: { v?: string; todo: string }) {
  return v ? <>{v}</> : <span className="todo">[{todo}]</span>;
}
