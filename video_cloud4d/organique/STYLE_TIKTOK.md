# Style « TikTok viral » (relevé sur 2 TikTok de semelles à succès + 6 vidéos de conseils)

## Ce que font les vidéos qui marchent
- **Aucune voix, aucun montage « pub »** : plans de mains qui plient, pressent, montrent la semelle (ASMR), coupes toutes les 1,5 à 2 s, son tendance ajouté dans TikTok.
- **Hook = 2 étiquettes côte à côte au-dessus des pieds**, dès la 1re image : « You after a long shift 😮‍💨🦶 » | « My feet ☁️🦶 » (autre vidéo : « 6'0 » | « Short king 👑 »).
- **Textes** : blanc, police TikTok « Classic » (sans-serif géométrique semi-gras, type Proxima Nova), contour sombre fin + ombre douce, 2 lignes max, centrés, emoji en fin de ligne, pas de cadre.
- **Étiquettes (labels)** : pastille blanche arrondie, texte noir semi-gras, emoji en fin (« thousands of amazing reviews ✨ »). Une carte « prix + livraison offerte » en pastille blanche, texte majuscule gras.
- **Fin** : texte blanc gras centré « Click the link to get yours for 73% off!! ».
- Placement : milieu de l'image, au-dessus de la zone des icônes TikTok (droite) et de la légende (bas).

## Notre version (Cocoon & Cie), outil `tools/tt_native.py`
- Police **Poppins SemiBold** (équivalent libre de la police TikTok), texte blanc + contour sombre fin + ombre douce ; pastille blanche arrondie, texte prune (62,24,56).
- Emojis Twemoji doux et féminins : ☁️ 🦶 🎀 💕 🌸 ✨ 😮‍💨 🥹 👟.
- Pop-in rapide (petit rebond) à chaque texte. Aucun son pour TikTok (on ajoute un son tendance) ; version Facebook avec petits « pops » doux.
- Règles : pas de lien ni de code promo, pas de faux avis ; fin = « Clique sur mon profil 💕 ». Phrases courtes, mignonnes, vraies (pas de promesse santé).
- Spec : `specs/tt01.json` (TikTok) et `specs/tt01_fb.json` (Facebook).
