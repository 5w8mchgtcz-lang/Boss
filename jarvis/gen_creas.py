"""3 créatives Meta Ads (publicités) pour les semelles Cloud 4D, à partir de la photo du site."""
import os, sys
sys.path.insert(0, "/home/user/Boss/doudou")
from muapi_doudou import Muapi, download
G = sys.argv[1]; api = Muapi(os.environ["MUAPI_KEY"], 0.30); ref = api.upload(os.path.join(G, "hero.jpg"))
STYLE = "Square-ish 4:5 social media advertisement (Meta / Instagram ad), clean modern design, use the exact insole product from the reference image, soft cloud-like blue and white palette, crisp French text, large readable headline, one clear call-to-action button. "
ADS = {
 "crea1": STYLE + "Headline in French: 'Tes pieds méritent un nuage.' Subtext: 'Semelles Cloud 4D — dès 14,90 €'. Button: 'Je les essaie'. The insoles float on soft clouds.",
 "crea2": STYLE + "Headline in French: '8 h debout ? Fini la douleur.' Show the insoles in a split layout, tired feet versus cushioned comfort, with a 5-star rating line '4,8 / 5 — 2 000 clients'. Button: 'Découvrir'.",
 "crea3": STYLE + "Headline in French: '-26 % sur le pack 3 paires'. Subtext: 'Livraison offerte · Retours 14 jours'. Big discount badge, the insoles on clouds. Button: 'J'en profite'.",
}
for k, v in ADS.items():
    out = os.path.join(G, f"{k}.jpg")
    if os.path.exists(out): continue
    u = api.run("nano-banana-2-1-edit", {"prompt": v, "images_list": [ref], "aspect_ratio": "4:5", "resolution": "1k"}, k, retries=2, pause=10); download(u, out)
print("spent", api.spent)
