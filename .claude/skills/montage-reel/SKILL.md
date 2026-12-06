---
name: montage-reel
description: Monte une vidéo envoyée par @nosleepinboy en Reel Instagram 4K dans son style validé (DA noir/rouge/or, sous-titres mot à mot, hook, CTA « commente MOT », zooms d'emphase avec bruitages, transitions punch/whip, lumière studio, B-rolls Artlist). À utiliser dès qu'il envoie une vidéo, un rush ou un lien de vidéo, ou demande de monter / éditer / faire un Reel, même sans préciser le style.
---

# Montage Reel @nosleepinboy

Il a demandé que **chacune de ses vidéos soit éditée comme le Reel Shopify v3**. Ne lui redemande pas le style : applique-le directement.

1. Lis `insta/METHODE.md`. Tout y est : le style validé, les étapes, le format du plan JSON, les sons Artlist à récupérer, les formules de hook et de CTA, et les pièges connus.
2. Prends `insta/plans/shopify_cocktail.json` comme modèle de plan.
3. Le moteur est `insta/reel4k.py --plan insta/plans/<nom>.json`. On écrit un nouveau plan pour chaque vidéo et on ne modifie pas le moteur, sauf pour une amélioration qui vaudra aussi pour les vidéos suivantes.
4. Avant le rendu 4K complet, contrôle toujours une planche `--half --test`.
5. Envoie l'aperçu 1080p, puis commit le plan et pousse.

Contraintes :
- Pour les B-rolls, utilise la banque d'images Artlist (stock) ; à défaut, les éléments déjà présents dans son compte Artlist. Ne lance aucune génération IA payante sans avoir annoncé le coût et obtenu son accord.
- Ne commit aucun média Artlist (sons, musique, B-rolls) : le dépôt est public.
- Le rendu 4K avec `--sr` prend environ 1 h. Lance-le en arrière-plan et préviens-le.
