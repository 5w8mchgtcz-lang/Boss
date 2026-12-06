# B-rolls Artlist pour le Reel Shopify (banque d'images)

Le connecteur Artlist ne donne pas accès à la banque de vidéos : il faut télécharger ces plans à la main sur artlist.io (Stock Footage), en 4K si possible, puis les déposer dans un dossier `clips/` avec **exactement** ces noms.
`reel4k.py` les place tout seul (option `--clips clips/`), recadrés en 9:16 et étalonnés comme le reste. Sans le fichier, la fenêtre affiche un fond flou du décor.

Choisis des plans de nuit, lumière chaude, avec du rouge, du noir et de l'or. Pas de logo de marque lisible.

| Fichier | Moment du Reel | Durée à couvrir | Ce qu'on entend | Recherche Artlist |
|---|---|---|---|---|
| `roulette.mp4` | 5,6 → 7,2 s | 1,6 s | « …une partie de roulette. » | `roulette wheel spinning`, `casino roulette close up` |
| `terrasse.mp4` | 10,3 → 14,0 s | 3,7 s | « J'aimerais que tu trouves un produit viral… » | `laptop cafe night`, `man laptop terrace night` |
| `semelles.mp4` | 14,0 → 17,5 s | 3,5 s | « Les semelles Cocon, ce produit explose… 62 % de marge » | `insoles`, `shoe insole close up`, `sneakers product shot dark` |
| `laptop.mp4` | 17,5 → 20,8 s | 3,3 s | « Fais-moi un site internet qui va donner aux gens envie de payer » | `typing laptop night`, `ecommerce website laptop` |
| `site.mp4` | 20,8 → 24,1 s | 3,3 s | « Voilà ton site. Regarde. … le site il est banger » | `scrolling online store`, `website scroll laptop screen` |
| `telephone.mp4` | 24,1 → 28,1 s | 4,0 s | « Poste sur tous les réseaux… C'est envoyé. » | `phone notifications night`, `posting on social media phone` |

Commande :

```bash
python3 insta/reel4k.py rush.mp4 words.json sons/ fonts/ reel_4k.mp4 --clips clips/
```
