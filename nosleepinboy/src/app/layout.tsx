import type { Metadata, Viewport } from "next";
import "@fontsource-variable/unbounded";
import "@fontsource-variable/space-grotesk";
import "@fontsource-variable/inter";
import "./globals.css";
import { siteUrl } from "@/lib/settings";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl()),
  openGraph: { siteName: "Nosleepinboy", locale: "fr_FR", type: "website" },
  title: { default: "Nosleepinboy, location de PS5 24 h", template: "%s · Nosleepinboy" },
  description:
    "Loue une PS5 avec 2 manettes et 5 jeux (GTA, FIFA 26, NBA 2K26, UFC, Fortnite) pour 24 h. Réservation et paiement en ligne, retrait en point relais.",
};

export const viewport: Viewport = { themeColor: "#07050d" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
