/**
 * Images générées (Higgsfield), servies directement depuis leur CDN.
 * Si un fichier du même nom existe dans public/visuels/, c'est lui qui s'affiche en priorité.
 * Pour ne plus dépendre du CDN : télécharge chaque image dans public/visuels/<nom>.jpg.
 */
export const REMOTE_VISUALS: Record<string, string> = {
  profil:
    "https://d8j0ntlcm91z4.cloudfront.net/user_3FgVs4n6lZheXf8BxL9lv9u2fFU/hf_20261212_173314_83abb1ba-d21c-4659-8b91-efb0d724c9e6.png",
  business:
    "https://d8j0ntlcm91z4.cloudfront.net/user_3FgVs4n6lZheXf8BxL9lv9u2fFU/hf_20261212_173313_5b54d382-31ce-43b1-bc51-91d88013e02c.png",
  console:
    "https://d8j0ntlcm91z4.cloudfront.net/user_3FgVs4n6lZheXf8BxL9lv9u2fFU/hf_20261212_173318_93f0d3bf-d5f7-4476-9ac1-0764cbbc3da9.png",
};

/** Calques CSS d'une image : fichier local d'abord, puis l'image distante. */
export function visualLayers(name: string): string {
  const remote = REMOTE_VISUALS[name];
  return `url("/visuels/${name}.jpg")${remote ? `, url("${remote}")` : ""}`;
}
