# Personnages et décor fixes – Cocoon & Cie (à relire avant chaque vidéo)

## Rendu visé
Photo/vidéo de téléphone non retouchée, appartement parisien à **midi** (grande lumière naturelle de fenêtre, ombres douces),
peau réelle (pores, taches de rousseur, imperfections), cadrage un peu imparfait, désordre de vie, léger bruit de capteur.
Jamais : look « shooting », retouche, texte, logo, cadre de téléphone.
Phrase de réalisme à ajouter à chaque prompt : voir `REAL` dans `prompts_cast.json`.

## Personnages (références = URLs dans `urls.json`)
| Id | Qui | Tenue fixe | Images de référence |
|---|---|---|---|
| **F2** | femme ~29 ans, peau claire, taches de rousseur, cheveux châtains mi-longs | t-shirt blanc uni, pantalon large beige, chaussettes blanches | F2.jpg, F2_face, F2_34, F2_pied, F2_pov, F2_produit |
| **M1** | homme ~33 ans, peau olive, cheveux bruns courts, barbe courte | t-shirt marine, jogging gris, chaussettes blanches | M1.jpg, M1_face, M1_34, M1_pied, M1_pov, M1_produit |

## Décor
- **D1 – salon** (décor principal) : canapé en lin beige avec plaid, table basse en bois + mug, parquet chêne en point de Hongrie,
  hautes fenêtres à voilages, radiateur en fonte, plantes, bibliothèque, baskets blanches usées par terre. Angles : D1, D1_canape, D1_fenetre, D1_sol.
- **D2 – entrée** du même appartement : banc en bois, étagère à chaussures, patère avec tote bag, moulures, tache de soleil sur le parquet.

## Poses (règle n°1 : jamais posé)
Toujours un moment pris sur le vif : action en cours, corps asymétrique et détendu (avachi, jambe repliée, poids sur une jambe),
regard ailleurs que l'objectif sauf pour les plans « story », léger flou de mouvement sur la main qui bouge, cadrage décentré.
Ajouter `CAND` (dans `prompts_naturel.json`) à chaque prompt, en plus de `REAL`.
À éviter : debout droit au centre face caméra, bras le long du corps, sourire figé.
Références « naturelles » validées : *_affale, *_marche, *_chaussure, *_story, *_produit (fiche_naturel.jpg).
Pour Veo : décrire un geste précis et lent (« shifts weight, scratches neck, glances at phone, exhales »), garder la caméra à la main, jamais de mouvement de pantin.

## Méthode
1. Image de départ : `nano-banana-2-1-edit` (MuAPI, 2k, 9:16, ~0,06 $) avec `images_list` = [image du personnage, image du décor (+ photo produit)],
   et dans le prompt : « the same woman/man as in @image1 … wearing exactly the same outfit … in the living room shown in @image2 ».
2. Animation : `veo3.1-lite-image-to-video` (MuAPI, 8 s, 9:16, 0,30 $), prompt « handheld smartphone footage … natural slight camera shake ».
3. Pour un test A/B de voix, utiliser des plans **sans visage** (POV mains/pieds) : une seule génération, deux voix off.
4. Photo produit de référence (paire) : Shopify `…8bad1e48…png`. Vérifier que la semelle reste épaisse, dessous nuage blanc/bleuté, dessus maille grise.
