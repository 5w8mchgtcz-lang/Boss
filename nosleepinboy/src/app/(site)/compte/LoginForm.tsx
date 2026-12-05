"use client";

import { useActionState } from "react";
import { requestLink } from "./actions";

export function LoginForm() {
  const [state, action, pending] = useActionState(requestLink, null);
  return (
    <form action={action} className="mt-6 space-y-4">
      <div>
        <label className="label" htmlFor="email">Email utilisé pour réserver</label>
        <input id="email" name="email" type="email" required className="field" autoComplete="email" />
      </div>
      <button disabled={pending} className="btn-sunset w-full rounded-full py-3.5 font-bold">
        {pending ? "Envoi…" : "Recevoir mon lien de connexion"}
      </button>
      {state && <p className={`text-sm ${state.ok ? "text-cyan" : "text-pink"}`}>{state.message}</p>}
    </form>
  );
}
