/**
 * Images générées sur Artlist, servies directement depuis leur CDN (liens signés valables jusqu'en 2036).
 * Si un fichier du même nom existe dans public/visuels/, c'est lui qui s'affiche en priorité.
 * Pour ne plus dépendre d'Artlist : télécharge chaque image dans public/visuels/<nom>.jpg.
 */
export const REMOTE_VISUALS: Record<string, string> = {
  profil:
    "https://cms-toolkit-artifacts.artlist.io/content/-e-x-t-e-r-n-a-l_-i-m-a-g-e_-t-o_-i-m-a-g-e-v1/media__8/image-8a459c10-3ce3-4c42-8fad-3483cc58239a.png?Expires=2111925516&Key-Pair-Id=K2ZDLYDZI2R1DF&Signature=nUN7qC61Uuwlg3OVXD3Yp5eGpxKLczSehng~t9U0k1W9tRfuZVWgw7a3UO6aVv2NghAdXPwrFDbe77V-JI~Kyi6eZQFQMBbvdZ0HGykd0Dc8JZUBJvWgiKhbRIz0vEuczAM18nFliOuiXb22Jr5Jr6R6ApY7NkEbFPEbFjuELEqTSS6Q2e5lu5tTmJfNpC8lh6f1LFkrQUmmo5kOk5BDEdHttZhCwdM2eTmKV84jdlA0o3Z6eKXLFVs2HzKFMJ0xnXnDAOm~msIpV7iwoicmxqoCjgTv1IirAMGEuZ1ObkRuhdHtoNBxXhnFlGDRnaIjXGcfs7JNXG9cadHg6wFHHA__",
  business:
    "https://cms-toolkit-artifacts.artlist.io/content/-e-x-t-e-r-n-a-l_-i-m-a-g-e_-t-o_-i-m-a-g-e-v1/media__4/image-f8c2b1e2-12ea-43b1-b857-1fb2154dd938.png?Expires=2111921104&Key-Pair-Id=K2ZDLYDZI2R1DF&Signature=z1~Dnlrg~H3~6vr~bnVNAIubqPUqMl3fwVLgyeTubCD9QAVTupaBCspOYFDfC7lXQBMrTVONO9nvlsf63BTqyxXc0yJcS54trSUyxwUnea0GUZT~JWnX9TrdcJjGz1-6n3l6ppfsRkpy8UXlN3Z0fKpQGH2A9y~0p6TW3xxT5BqIYz4~kcHYEHcBTrXnlj915JxVEbvTXJw2-mXx68GAICrL5Dam8pPenqa-CqeLWe0VryA5KoronP~l1cYcvcyLFJI87UdtA3jnBXs~aonRhpwE43Kr0VvChjZlHqMmXHqlkTySeSgqxUp9P6a6Ffrm78Eac2v2Sasu6LuctmpZNQ__",
  console:
    "https://cms-toolkit-artifacts.artlist.io/content/-e-x-t-e-r-n-a-l_-i-m-a-g-e_-t-o_-i-m-a-g-e-v1/media__8/image-5bbbffe3-617a-4ce6-b1c8-9d6e2c2b9956.png?Expires=2111924848&Key-Pair-Id=K2ZDLYDZI2R1DF&Signature=h9V8G96sf6hi6RRQifgBadcSwgo5PZ50OCu1xhK4NFm1TI17nR9i8Nmyo4RQSS4Z3cYeksSpTJ-FdTTkAGXgBhQk5TEqmWij2ZP-wyU~vLoObI21~5f2Msn8idD8SW3Kz5m5G6Swn5TMqOU6uRIf7MJ6mH4CwUS~LNq8oijVV239qffpRy82ZxsT0T-mIFxn84R9HWjSaCsT1dHcifcbDcDehQuKYGeYMbcwzK2iCz0e1NHTyQn43pmDfrSP0krGU8jHVScpd71j9-ZsflG1WlZVfca564C7~-aE2Jrh00MvS3pccfQMjzIM2cLKkXyJNIo-mP9Jjq0I3N4IRfXhaA__",
};

/** Calques CSS d'une image : fichier local d'abord, puis l'image Artlist. */
export function visualLayers(name: string): string {
  const remote = REMOTE_VISUALS[name];
  return `url("/visuels/${name}.jpg")${remote ? `, url("${remote}")` : ""}`;
}
