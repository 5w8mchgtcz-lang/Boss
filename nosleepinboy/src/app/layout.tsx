import type { Metadata, Viewport } from "next";
import "@fontsource/instrument-serif/400.css";
import "@fontsource/instrument-serif/400-italic.css";
import "@fontsource-variable/space-grotesk";
import "@fontsource-variable/inter";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Nosleepinboy, location de PS5 24 h", template: "%s · Nosleepinboy" },
  description:
    "Loue une PS5 avec 2 manettes et 5 jeux (GTA 5, UFC, NBA, FIFA, Fortnite) pour 24 h. Réservation et paiement en ligne, retrait en point relais.",
};

export const viewport: Viewport = { themeColor: "#060807" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
