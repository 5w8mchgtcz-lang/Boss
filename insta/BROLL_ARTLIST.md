# B-rolls Artlist pour le Reel Shopify

Les B-rolls viennent des éléments **déjà dans ton compte Artlist** (tes générations des semelles Cocon) : aucun crédit dépensé.
Les fichiers sont déposés dans un dossier `clips/` avec **exactement** ces noms. `reel4k.py` les place, les recadre en 9:16 et les étalonne en « nuit » (moins de bleu ciel, plus chaud, plus dense) pour qu'ils collent au décor rouge et or.

Quand c'est toi qui parles, ou quand Claude répond avec ses cartes, le Reel garde **ton plan d'origine** : on y voit l'hologramme de Claude, la page du site, les pubs et les icônes des réseaux qui flottent. Il n'y a plus d'écran noir.

| Fichier | Moment du Reel | Ce qu'on entend | Élément Artlist utilisé |
|---|---|---|---|
| `semelles.mp4` | 14,0 → 16,1 s | « Les semelles Cocon, ce produit explose… » | vidéo : la semelle qui vole au-dessus des nuages, à côté de la basket |
| `marge.mp4` | 16,1 → 17,5 s | « …62 % de marge » | vidéo : un doigt qui s'enfonce dans la mousse alvéolée |
| `site.png` | 20,8 → 22,7 s | « Voilà ton site. Regarde. » | image : le visuel « Offre-leur un nuage », posé comme une page qui flotte (Ken Burns) |

Un `.png` ou un `.jpg` est traité comme une image fixe ; un `.mp4` comme une vidéo.

Autres éléments du compte qui peuvent servir pour un prochain Reel :
- la marche sur un trottoir parisien ;
- la semelle glissée dans la basket ;
- le découpage aux ciseaux ;
- la main qui écrase la semelle ;
- le test « Chaque pas compte » (avant / après) ;
- le visuel « 30 s pour les installer ».

Commande :

```bash
python3 insta/reel4k.py rush.mp4 words.json sons/ fonts/ reel_4k.mp4 --clips clips/
```
