"use client";

import { useActionState } from "react";
import { adminLogin } from "../actions";

export default function AdminLogin() {
  const [state, action, pending] = useActionState(adminLogin, null);
  return (
    <div className="mx-auto mt-20 max-w-sm">
      <form action={action} className="glass rounded-[2rem] p-8">
        <h1 className="font-display text-4xl">Admin</h1>
        <label className="label mt-6" htmlFor="password">Mot de passe</label>
        <input id="password" name="password" type="password" required autoFocus className="field" />
        {state?.error && <p className="mt-3 text-sm text-pink">{state.error}</p>}
        <button disabled={pending} className="btn-sunset mt-6 w-full rounded-full py-3 font-bold">
          {pending ? "…" : "Entrer"}
        </button>
      </form>
    </div>
  );
}
