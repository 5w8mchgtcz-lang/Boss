#!/usr/bin/env python3
"""Allô Doudou - 20 premières secondes avec Lucas dans tous les rôles, via l'API Muapi.

La clé API est lue dans la variable d'environnement MUAPI_KEY : elle n'est jamais écrite dans un fichier
ni affichée. Prérequis : Python 3, `pip install requests`, ffmpeg dans le PATH.

Exemples (PowerShell) :
  $env:MUAPI_KEY = "sk-..."                       # clé de test (is_test) = 0 coût, résultats factices
  python muapi_doudou.py --photo lucas.jpg --source dc2aa4ac-v26044gc0000dc27sivog65shtke9ipg.mp4
  python muapi_doudou.py --photo lucas.jpg --source ...mp4 --only 0,1 --images-only   # d'abord 2 images
  python muapi_doudou.py --assemble-only --source ...mp4                              # remonter sans régénérer

Endpoints vérifiés dans la doc publique (api.muapi.ai/openapi.json) :
  POST /api/v1/upload_file                  (multipart, champ "file")  -> URL hébergée
  POST /api/v1/nano-banana-2-1-edit         {prompt, images_list[], aspect_ratio, resolution}
  POST /api/v1/seedance-pro-i2v-fast        {prompt, image_url, resolution, duration}
  GET  /api/v1/predictions/{request_id}/result -> {status, outputs[], cost{amount_usd}}
Le script s'arrête dès que le coût cumulé dépasse --max-usd.
"""
import argparse, json, math, os, subprocess, sys, time
import requests

BASE = "https://api.muapi.ai/api/v1"
IMG_MODEL, VID_MODEL = "nano-banana-2-1-edit", "seedance-pro-i2v-fast"

PERSO = ("the same young man as in the reference photo: identical face, long black locs tied back, "
         "light goatee, a small gold stud earring, a thin gold chain necklace, a gold bracelet and a couple of "
         "gold rings (subtle, not excessive)")
STYLE = ("Semi-realistic 3D animated render, colorful toy town in the spirit of Roblox but with realistic lighting "
         "and materials, vertical 9:16, no readable text or lettering anywhere")

# n, début s, fin s, décor/rôle (image), mouvement (vidéo)
SCENES = [
    (0, 0.00, 3.80, f"Aerial top-down bird's-eye view of a colorful toy town, rows of red, yellow and blue houses along a long main street, snowy mountains at the horizon; in the middle of the street one tiny figure: {PERSO}, standing still, seen from far above",
        "the camera swoops down fast from high above the town toward the young man in the street; the moment it reaches him the music kicks in and he and the whole crowd burst into wild dancing"),
    (1, 3.80, 5.30, f"{PERSO}, close-up, wearing a bright yellow t-shirt, huge happy smile, mid-dance, colorful houses and a crowd blurred behind him",
        "he freezes for a beat then explodes into a crazy dance, eyes wide, the crowd goes wild behind him"),
    (2, 5.30, 7.27, f"{PERSO}, as a city bus driver wearing a blue cap with locs hanging out, sitting at the wheel of a green city bus, seen through the front windshield, smiling",
        "the bus races in reverse backwards down the street, the driver steers with one hand and dances, other cars swerve and honk, wrong-way chaos"),
    (3, 7.27, 9.87, f"{PERSO}, as a football goalkeeper in an orange jersey and green gloves, standing relaxed in front of a goal net during a penalty kick, a football resting on the penalty spot in the foreground, snowy mountains behind",
        "the ball is kicked toward the goal; the goalkeeper calmly steps aside and politely lets the ball roll into the net, then shrugs and dances"),
    (4, 9.87, 12.33, f"{PERSO}, as a pizza delivery guy in a red uniform and red cap holding a tall stack of pizza boxes, standing in front of a red door of a yellow house",
        "he dances and the whole stack of pizza boxes slides off his hands, boxes open and pizzas fly and splat on the ground, he looks shocked then keeps dancing"),
    (5, 12.33, 14.90, f"{PERSO}, as a French mayor in a black suit with a blue-white-red tricolor sash, at an outdoor wedding, green tree and pastel balloons behind him",
        "the mayor kicks off a breakdance on the wedding aisle, guests cheer, balloons burst into the air"),
    (6, 14.90, 16.63, f"{PERSO}, playfully dressed as a grandma: grey locs, round glasses, purple dress, leaning on a walker frame, in front of red and orange houses, happy",
        "she spins the walker like a hoverboard and does a flip, cheerful and funny"),
    (7, 16.63, 18.43, f"{PERSO}, wearing a green t-shirt standing next to a large brown dog in front of a yellow house, looking at the camera",
        "the dog stands up on its hind legs and dances with him in sync"),
    (8, 18.43, 20.00, f"{PERSO}, wearing a green t-shirt in the foreground of a public square with a giant black loudspeaker on a wooden stage, festival bunting flags, a small crowd and colorful houses in the distance",
        "the giant loudspeaker starts pulsing and shaking with the bass, the camera pushes in toward it while he looks at it determined"),
]


FONT, FONTSDIR = "Inter ExtraBold", "/usr/share/fonts/opentype/inter"   # sur Windows : "Arial Black" et FONTSDIR=None
# Légendes : UNE SEULE LIGNE, 1 à 3 mots, timings mesurés sur les sous-titres incrustés de la vidéo d'origine
CAPS = [
    (0.10, 0.50, "DANS CETTE"), (0.50, 0.95, "VILLE,"), (0.95, 1.40, "QUAND ALLÔ"), (1.40, 1.70, "DOUDOU"), (1.70, 2.47, "PASSE,"),
    (2.47, 2.67, "TOUT LE"), (2.67, 3.00, "MONDE"), (3.00, 3.80, "DANSE."),
    (4.40, 5.45, "LE CHAUFFEUR"), (5.45, 6.80, "DE BUS."),
    (7.37, 8.13, "LE GARDIEN"), (8.13, 8.37, "PENDANT LE"), (8.37, 9.40, "PÉNALTY."),
    (9.97, 10.77, "LE LIVREUR"), (10.77, 11.17, "DEVANT TA"), (11.17, 11.87, "PORTE."),
    (12.40, 13.03, "LE MAIRE"), (13.03, 13.50, "EN PLEIN"), (13.50, 14.43, "MARIAGE."),
    (14.97, 16.17, "MÊME MAMIE."), (16.73, 17.03, "MÊME LE"), (17.03, 17.97, "CHIEN."),
    (18.53, 19.10, "MAIS IL Y A"), (19.10, 19.70, "UN DÉFI"), (19.70, 20.00, "QUE PERSONNE"),
]


def ass_time(t): return f"{int(t//3600)}:{int(t%3600//60):02d}:{int(t%60):02d}.{int(round(t%1*100)):02d}"


def write_ass(path):
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: Cap,{FONT},86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,8,3,2,40,40,640,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head)
        for a, b, t in CAPS:
            f.write(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\fscx116\\fscy116\\t(0,90,\\fscx100\\fscy100)}}{t}\n")


class Muapi:
    def __init__(self, key, max_usd):
        self.h, self.spent, self.max_usd = {"x-api-key": key}, 0.0, max_usd

    def _cost(self, j):
        c = (j or {}).get("cost") or {}
        return float(c.get("amount_usd") or 0)

    def upload(self, path):
        with open(path, "rb") as f:
            r = requests.post(f"{BASE}/upload_file", headers=self.h, files={"file": f}, timeout=120)
        r.raise_for_status(); j = r.json()
        url = j.get("url") or j.get("file_url") or next((v for v in j.values() if isinstance(v, str) and v.startswith("http")), None)
        if not url: raise RuntimeError(f"réponse upload inattendue : {j}")
        return url

    def run(self, endpoint, body, label, retries=3, pause=20):
        for attempt in range(1, retries + 1):
            if self.spent >= self.max_usd:
                raise SystemExit(f"Arrêt : budget de {self.max_usd} $ atteint ({self.spent:.3f} $ dépensés).")
            r = requests.post(f"{BASE}/{endpoint}", headers={**self.h, "Content-Type": "application/json"}, json=body, timeout=120)
            if r.status_code >= 400: raise SystemExit(f"{label}: HTTP {r.status_code} {r.text[:300]}")
            j = r.json(); charged = self._cost(j); rid = j["request_id"]
            while True:
                time.sleep(4)
                g = requests.get(f"{BASE}/predictions/{rid}/result", headers=self.h, timeout=60)
                try: res = g.json()
                except ValueError: res = {}
                res = res.get("detail", res) if isinstance(res.get("detail", None), dict) else res
                st = res.get("status")
                if st == "completed":
                    self.spent += charged
                    print(f"  {label}: ok ({charged:.3f} $, total {self.spent:.3f} $)", flush=True)
                    return res["outputs"][0]
                if st in ("failed", "cancelled"):                       # échec = remboursé côté Muapi ; on retente après une pause
                    print(f"  {label}: échec ({res.get('error')}), tentative {attempt}/{retries}", flush=True); break
            time.sleep(pause)
        raise SystemExit(f"{label}: échec après {retries} tentatives")


def download(url, path):
    r = requests.get(url, timeout=300); r.raise_for_status(); open(path, "wb").write(r.content)


def srt_time(t): return f"{int(t//3600):02d}:{int(t%3600//60):02d}:{int(t%60):02d},{int(t%1*1000):03d}"


def assemble(out, source):
    segs = []
    SW = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    def zoom(z0, z1, d): return (f"scale=w='trunc(1080*({z0}+({z1}-{z0})*t/{d})/2)*2':h='trunc(1920*({z0}+({z1}-{z0})*t/{d})/2)*2':eval=frame,crop=1080:1920")
    a0, b0 = os.path.join(out, "clip_0a.mp4"), os.path.join(out, "clip_0b.mp4")
    if os.path.exists(a0) and os.path.exists(b0):
        # scène 1 en deux plans, coupe pile sur le début de la musique (2,30 s = image 69 à 30 fps) + zoom continu
        for name, src, frames, z in (("seg_0a.mp4", a0, 69, zoom(1.0, 1.10, 2.3)), ("seg_0b.mp4", b0, 45, zoom(1.10, 1.18, 1.5))):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-an", "-vf", f"fps=30,{SW},{z},setsar=1", "-frames:v", str(frames),
                            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", os.path.join(out, name)], check=True)
        with open(os.path.join(out, "list0.txt"), "w") as f: f.write("file 'seg_0a.mp4'\nfile 'seg_0b.mp4'\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(out, "list0.txt"), "-c", "copy", os.path.join(out, "seg_0.mp4")], check=True)
        segs.append(os.path.join(out, "seg_0.mp4"))
    for n, t0, t1, *_ in SCENES:
        if n == 0 and segs: continue
        clip = os.path.join(out, f"clip_{n}.mp4")
        if not os.path.exists(clip): print(f"  plan {n} absent, ignoré"); continue
        seg = os.path.join(out, f"seg_{n}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-t", f"{t1 - t0:.3f}", "-an",
                        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1",
                        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", seg], check=True)
        segs.append(seg)
    if not segs: raise SystemExit("aucun plan à assembler")
    with open(os.path.join(out, "list.txt"), "w") as f: f.write("".join(f"file '{os.path.basename(s)}'\n" for s in segs))
    write_ass(os.path.join(out, "subs.ass"))
    final = "doudou_20s.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-ss", "0", "-t", "20", "-i", os.path.abspath(source),
                    "-map", "0:v", "-map", "1:a", "-vf", "ass=subs.ass" + (f":fontsdir={FONTSDIR}" if FONTSDIR and os.path.isdir(FONTSDIR) else ""),
                    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", "20",
                    "-movflags", "+faststart", final], check=True, cwd=out)
    print("Terminé :", os.path.join(out, final))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo"); ap.add_argument("--source", required=True); ap.add_argument("--out", default="out_doudou")
    ap.add_argument("--max-usd", type=float, default=3.0); ap.add_argument("--only", default="")
    ap.add_argument("--res", default="480p", choices=["480p", "720p", "1080p"]); ap.add_argument("--images-only", action="store_true"); ap.add_argument("--assemble-only", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    if not a.assemble_only:
        key = os.environ.get("MUAPI_KEY") or sys.exit("Définissez la variable d'environnement MUAPI_KEY (clé Muapi).")
        if not a.photo: sys.exit("--photo requis")
        api = Muapi(key, a.max_usd); todo = {int(x) for x in a.only.split(",") if x} or {s[0] for s in SCENES}
        photo_url = api.upload(a.photo); print("photo envoyée")
        for n, t0, t1, decor, motion in SCENES:
            if n not in todo: continue
            img = os.path.join(a.out, f"img_{n}.jpg")
            if not os.path.exists(img):
                url = api.run(IMG_MODEL, {"prompt": f"{STYLE}. {decor}", "images_list": [photo_url], "aspect_ratio": "9:16", "resolution": "1k"}, f"image {n}")
                download(url, img)
            if a.images_only: continue
            clip = os.path.join(a.out, f"clip_{n}.mp4")
            if not os.path.exists(clip):
                iurl = api.upload(img)
                url = api.run(VID_MODEL, {"prompt": f"{motion}. Keep the same face, locs and gold jewelry.", "image_url": iurl,
                                          "resolution": a.res, "duration": max(2, math.ceil(t1 - t0))}, f"vidéo {n}")
                download(url, clip)
        print(f"Dépensé : {api.spent:.3f} $")
    if not a.images_only: assemble(a.out, a.source)


if __name__ == "__main__":
    main()
