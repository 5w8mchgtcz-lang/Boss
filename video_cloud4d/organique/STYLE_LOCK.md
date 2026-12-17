# Style verrouillé Cocoon & Cie : à appliquer à CHAQUE vidéo

Version 1, 11/12/2026. Source : le rendu validé par Lucas (Reel « script Céline », format TikTok natif).
Les réglages ci-dessous sont ceux de `tools/tt_native.py`. Ne rien changer sans l'accord de Lucas.
Les références du dossier Drive de Lucas (sous-titres, effets sonores, créatives à refaire) sont à intégrer
dès qu'elles ont été analysées : voir « À compléter » en bas.

## 1. Format
- Vertical 9:16, 720 × 1280 px, 30 images par seconde, H.264, audio AAC.
- Durée d'un Reel : 15 à 30 s. Un plan dure 1,5 à 3 s (jamais plus de 5 s). Zoom lent de 5 % sur chaque plan.
- Zone de sécurité : texte dans les 80 % de la largeur centrale, jamais sur le bord droit (icônes TikTok) ni dans les 20 % du bas.

## 2. Voix (obligatoire : aucun Reel sans voix off)
- Voix : Céline, Higgsfield, moteur ElevenLabs (voix « Céline », identifiant dans `tools/lot7.py`).
- Une phrase = un fichier audio. Chaque phrase démarre avec son plan et son sous-titre.
- Accélération de la voix : x1,25. Réglage final : -16 LUFS.
- Le texte affiché est exactement la phrase dite, mot pour mot.
- Pas de musique. Pas de « pops » sur les versions TikTok. Les effets sonores seront ceux de la référence Drive (à compléter).

## 3. Sous-titres (style TikTok « Classic »)
- Police : Poppins SemiBold, blanc.
- Contour sombre (20, 12, 18), épaisseur taille/11 (minimum 3 px), ombre douce (flou 6, opacité 70 %, décalage 3 px).
- Taille 44 px, largeur maximale 80 %, centré, position verticale 30 % de la hauteur.
- Au maximum 3 lignes. Un emoji Twemoji à la fin de la phrase, collé au dernier mot.
- Apparition « pop » en 0,14 s : taille 86 % puis 107 % puis 100 %.
- Le même mot n'apparaît jamais deux fois à l'écran.

## 4. Étiquettes (pastilles)
- Pastille blanche arrondie (opacité 96 %, rayon 55 % de la taille), texte prune (62, 24, 56) en Poppins Bold.
- Taille 36 px (31 px pour une phrase longue), position verticale 58 %, largeur maximale 86 %.
- Usage : tailles, prix, livraison.
- Accroche : deux étiquettes côte à côte (x 30 % et 73 %, y 34 %, taille 40) : « Toi après 10 h debout » et « Et moi ».

## 5. Appel à l'action de fin
- Gros texte blanc au style « Classic », taille 52, position 45 %, sur un plan de ciel ou de nuages.
- Un seul appel à l'action par publication : clique sur mon profil, ta pointure en commentaire, enregistre, envoie à une amie, abonne-toi, like.

## 6. Couleurs et images
- Rose `#C24D7F`, prune `#3B2035`, rose pâle `#FFF1F5`, blanc.
- Plans : uniquement nos plans (dossier `clips/`). Pas de plan qui suggère une douleur (par exemple une femme qui se tient le dos).
- Visuels 4:5 : serif italique Instrument Serif prune, pastille rose, fond du site avec voile rose.

## 7. Interdits
- Aucun lien, adresse de site ni code promo dans l'organique.
- Aucune promesse de santé, aucun faux avis, aucune fausse rareté.
- Aucune mention de découpe ni de « du 35 au 46 ». Tailles : 35-39 ou 40-44.
- Aucune génération payante sans l'accord explicite de Lucas.

## 8. Comment refaire une vidéo à l'identique
1. Écrire le script phrase par phrase (une phrase = un plan).
2. Générer la voix de chaque phrase avec Céline, puis `tools/tt_native.py` avec la spec JSON (modèle : `specs/tt04.json`).
3. Vérifier à l'image : texte complet, pas de ligne orpheline, aucun mot affiché deux fois.
4. Recompresser (`crf 24`) et livrer.

## À compléter après analyse des vidéos du Drive
- Sous-titres : police, couleur, contour, taille, rythme exacts de la vidéo « Style de sous-titres à recréer à l'identique ».
- Effets sonores : un son par moment (accroche, texte qui apparaît, transition, fin) d'après la vidéo « Effets sonores à rajouter à l'identique ».
- Créatives à refaire : structure de la vidéo « Créatives à refaire ».
- Dossiers encore vides lors de la lecture : « Montage dynamique », « Hooks », « Instruction ».

## Voix verrouillée (décision de Lucas, 17 décembre 2026)
- **Toutes les vidéos avec voix off utilisent la voix de Céline** (Higgsfield, ElevenLabs, voice_id 57ccb351-84d7-54ba-afd4-26b566ca6023). Aucune autre voix sans l'accord de Lucas.
- Voix **rapide** : tempo x1,3 (jamais en dessous de x1,25).
- Une phrase = un fichier audio (0,3 crédit Higgsfield chacune), pour pouvoir remplacer la voix sans refaire le montage (tools/noel_v2/compose.py, VOICE=celine, fichiers `<id>_celine.wav`).
- Accroche choc dans les 2 premières secondes : montage de coupes très courtes, mouvements rapides et incohérents du personnage, flash blanc à chaque coupe.
- Plans de b-roll toutes les 1 à 2 secondes pour illustrer le script, transitions variées (flash, zoom, glissement, whip, glitch).

## Fonds interdits (règle de Lucas, 17 déc.)
- Aucune image PNG/JPG à fond blanc ou gris (packshots détourés, mockups SMS / recherche Google, fonds unis clairs) : jugé moche.
- Fonds autorisés : scènes 3D rose/crème/bleu pastel, vraies photos produit en situation (baskets, mains), plans vidéo.
- Les packshots à fond blanc ne servent que de référence pour la génération, jamais affichés tels quels.
- Images : GPT Image 2.6 (MuAPI gpt-image-2.6-flare-image-to-image, 9:16, quality high, ~0,075 $/image) avec les photos produit en référence. Jamais de plan « semelle seule » : toujours la semelle dans une scène (mannequin, basket, cadeau, salon de Noël coloré).

## Sous-titres et montage « dynamique » (retours de Lucas, 17 déc.)
- Aucun blanc : pas de texte blanc, pas d'éclair blanc entre les plans, pas de plans à fond blanc/gris. Texte bordeaux foncé (105,0,58), contour rose clair, éclairs de transition roses.
- Sous-titres légèrement transparents, surtout dans le bas des lettres (opacité 100 % en haut → environ 50 % en bas).
- Voix de Céline continue (x1,4, 0,02 s entre les phrases), coupe toutes les 0,7–0,9 s, zoom d'impact à chaque coupe, transitions flash rose / zoom / whip / glitch.

## Rectificatif sous-titres (17 déc., soir)
- Retour aux premiers sous-titres : BLANCS (Poppins Bold, contour sombre, @cocooncie), transparents uniquement dans la partie basse des lettres (100 % jusqu'à 45 % de la hauteur, puis environ 30 % en bas). Le reste de la règle « pas de blanc » ne vaut que pour les décors, éclairs de transition et cartes de fin.
- Structure de la pub rose (modèle : pub produit beauté virale) : semelles qui tombent dans une boîte, puis chaque semelle arrive en plan héros avec un argument, appel à l'action final.

## Pub rose : règles v6 (validées par Lucas)
- Aucun appel à l'action commercial dans cette pub : ni prix, ni livraison offerte, ni « commander ». Contenu = caractéristiques, bienfaits, problème sans la semelle (confort, jamais de promesse de santé), bienfait avec.
- Sous-titres : blanc, contour noir très fin, effet 3D (extrusion + ombre), plaque de fond semi-transparente.
- Dynamisme et début de la v5 inchangés (semelles dans la boîte, coupes de 1 à 1,5 s, zoom d'impact).
- Clips IA : toujours vérifier qu'aucun texte parasite n'apparaît (ex. e5 coupé à 1,1 s en aller-retour).
