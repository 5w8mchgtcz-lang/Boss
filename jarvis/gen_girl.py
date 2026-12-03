import os, sys
sys.path.insert(0, "/home/user/Boss/doudou")
from muapi_doudou import Muapi, download
api = Muapi(os.environ["MUAPI_KEY"], 0.30)
BASE = ("A hologram projection of an original stylized doll-like robot girl, the friendly AI assistant, full body standing, front view, centered, hair in two pigtail buns, short pinafore dress over a collared blouse, "
        "knee socks, small shoes, visible doll-style joint seams at the shoulders and elbows so she is clearly a robot doll and not a real person, calm friendly expression, wholesome and child-friendly, fully clothed. "
        "Pure black background, no floor, no text, no logo, vertical 9:16. ")
STYLES = {
 "A_verre": "Style: translucent volumetric glass hologram in glowing cyan-blue, fine horizontal scan lines across the body, bright glowing edges and contours, soft light particles around her, slight digital glitch.",
 "B_points": "Style: hologram made of thousands of tiny glowing cyan dots and a fine wireframe mesh, like a 3D scan point cloud, brighter at the contours, faint horizontal scan lines, a few light particles floating up.",
 "C_neon": "Style: neon line-art hologram, thin bright cyan and white glowing outlines with a soft inner glow and fine scan lines, mostly transparent interior, minimal and elegant.",
}
for k, st in STYLES.items():
    out = f"girl_{k}.jpg"
    if os.path.exists(out): continue
    u = api.run("nano-banana-2-1", {"prompt": BASE + st, "aspect_ratio": "9:16", "resolution": "1k"}, k, retries=2, pause=10)
    download(u, out)
print("spent", api.spent)
