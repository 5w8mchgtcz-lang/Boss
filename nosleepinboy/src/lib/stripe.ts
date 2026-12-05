import "server-only";
import Stripe from "stripe";

let stripe: Stripe | null = null;

/** Mode démo tant qu'aucune clé Stripe n'est configurée : le paiement est simulé. */
export const isDemo = () => !process.env.STRIPE_SECRET_KEY;

export function getStripe(): Stripe {
  if (!process.env.STRIPE_SECRET_KEY) throw new Error("Stripe n'est pas configuré (STRIPE_SECRET_KEY).");
  if (!stripe) stripe = new Stripe(process.env.STRIPE_SECRET_KEY);
  return stripe;
}
