import { visualLayers } from "@/lib/visuals";

/**
 * Visuel plein cadre. Les images vont dans public/visuels/<nom>.jpg.
 * Tant qu'une image manque, on voit un dégradé coucher de soleil à sa place.
 */
const FALLBACK =
  "radial-gradient(70% 60% at 70% 30%, rgba(255,158,61,.55), rgba(255,63,180,.35) 40%, rgba(138,92,255,.25) 65%, rgba(7,5,13,0) 85%), linear-gradient(180deg, #1a0f33 0%, #07050d 100%)";

export function Visual({
  name,
  className = "",
  shade = "linear-gradient(180deg, rgba(7,5,13,.15) 0%, rgba(7,5,13,.35) 50%, rgba(7,5,13,.92) 100%)",
  position = "center",
  label,
  children,
}: {
  name: string;
  className?: string;
  shade?: string;
  position?: string;
  label?: string;
  children?: React.ReactNode;
}) {
  return (
    <div
      role={label ? "img" : undefined}
      aria-label={label}
      className={`visual ${className}`}
      style={{ backgroundImage: `${shade}, ${visualLayers(name)}, ${FALLBACK}`, backgroundPosition: position }}
    >
      {children}
    </div>
  );
}
