#!/usr/bin/env python3
"""Pages du site « Cocoon & Cie » comme les génèrerait Claude (style boutique : Inter, blanc, accent #1E5EFF) -> captures PNG pour les cartes de la vidéo lisseur.
usage : python lisseur_pages.py   (écrit n2/img/siteA.png et siteB.png)"""
import base64, pathlib
SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad"; IMG = SP + "/n2/img/"
prod = base64.b64encode(open(SP + "/n2/lisseur.jpg", "rb").read()).decode()
CSS = """
*{box-sizing:border-box;margin:0;padding:0}body{font-family:Inter,'Helvetica Neue',sans-serif;background:#fff;color:#000;width:390px;-webkit-font-smoothing:antialiased}
.top{background:#000;color:#fff;font-size:11px;text-align:center;padding:8px;letter-spacing:.02em}
.hd{display:flex;align-items:center;justify-content:space-between;padding:14px 18px;border-bottom:1px solid #DFDFDF}
.hd b{font-size:16px;font-weight:700;letter-spacing:-.01em}.ic{width:20px;height:20px;stroke:#000;fill:none;stroke-width:1.8}
.wrap{padding:16px 18px}
.imw{width:100%;aspect-ratio:1/1;border-radius:16px;overflow:hidden;background:#EDE7F6}.img{width:100%;height:100%;object-fit:cover;display:block;transform:scale(1.4);transform-origin:46% 72%}
.stars{font-size:12px;color:#333;margin:14px 0 6px;font-weight:500}.stars i{color:#1E5EFF;font-style:normal;letter-spacing:1px}
h1{font-size:30px;line-height:1.08;letter-spacing:-.03em;font-weight:700;margin:4px 0 10px}
h2{font-size:24px;line-height:1.12;letter-spacing:-.025em;font-weight:700;margin:6px 0 14px;text-align:center}
p{font-size:14px;line-height:1.5;color:#333}
.btn{display:block;background:#1E5EFF;color:#fff;font-weight:600;font-size:15px;text-align:center;padding:15px;border-radius:14px;margin:16px 0 8px}
.sm{font-size:11.5px;color:#666;text-align:center}
.row{display:flex;gap:8px;margin:12px 0}.tag{background:#F3F6FF;color:#1E5EFF;font-size:11.5px;font-weight:600;padding:6px 10px;border-radius:999px}
.c{background:#F6F7F9;border:1px solid #E8E8EC;border-radius:14px;padding:13px 14px;margin-bottom:9px}.c b{color:#1E5EFF;font-size:14px;display:block;margin-bottom:3px}.c span{font-size:12px;color:#555}
.price{border:2px solid #1E5EFF;border-radius:18px;padding:16px;text-align:center;margin-top:14px;position:relative}
.price .bd{position:absolute;top:-11px;left:50%;transform:translateX(-50%);background:#1E5EFF;color:#fff;font-size:10.5px;font-weight:600;padding:4px 10px;border-radius:999px;white-space:nowrap}
.price big{font-size:34px;font-weight:700;letter-spacing:-.03em}.price s{color:#888;font-size:15px;margin-left:6px}
"""
ICONS = '''<svg class="ic" viewBox="0 0 24 24"><path d="M3 6h18M3 12h18M3 18h18"/></svg><b>Cocoon &amp; Cie</b><span style="display:flex;gap:14px"><svg class="ic" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg><svg class="ic" viewBox="0 0 24 24"><path d="M6 8h12l-1 12H7zM9 8a3 3 0 016 0"/></svg></span>'''
A = f"""<div class=top>Livraison offerte dès 49 € · Retours 14 jours</div><div class=hd>{ICONS}</div><div class=wrap>
<div class=imw><img class=img src="data:image/jpeg;base64,{prod}"></div><div class=stars><i>★★★★★</i> 4,8 · 2 300 avis</div>
<h1>Des boucles parfaites, en 10 minutes.</h1><p>Chaque matin, Léa se battait avec son fer. Aujourd'hui, elle pose le boucleur, appuie, et ses boucles se forment toutes seules. Sans chaleur excessive, sans brûlure.</p>
<div class=row><span class=tag>Céramique 28 mm</span><span class=tag>Auto-rotation</span></div><a class=btn>Je veux mes boucles · 39,90 €</a><div class=sm>Paiement sécurisé · Satisfaite ou remboursée</div></div>"""
B = f"""<div class=top>Offre de lancement · −33 %</div><div class=hd>{ICONS}</div><div class=wrap>
<h2>Ce que tu ne subis plus</h2>
<div class=c><b>Fini les 45 minutes au miroir</b><span>Dix minutes, et ta coiffure est prête.</span></div>
<div class=c><b>Fini les brûlures</b><span>Chaleur douce et régulée, cheveux protégés.</span></div>
<div class=c><b>Fini les boucles qui retombent</b><span>Une tenue qui dure toute la journée.</span></div>
<div class=price><span class=bd>Meilleure offre du moment</span><big>39,90 €<s>59,90 €</s></big><a class=btn style="margin:12px 0 4px">Je prends mon boucleur</a><div class=sm>Livraison offerte · Retours 14 jours</div></div>
<div class=c style="margin-top:14px"><b style="color:#000">★★★★★ « Mes boucles ont tenu toute la journée ! »</b><span>Léa, Lyon · achat vérifié</span></div></div>"""
import subprocess, json
pages = {}
for name, body in (("siteA", A), ("siteB", B)):
    f = SP + f"/n2/pg/{name}.html"; open(f, "w").write(f"<meta charset=utf-8><style>{CSS}</style>{body}"); pages[name] = f
js = "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:390,height:800},deviceScaleFactor:3});" \
     + "const pg=" + json.dumps(pages) + ";for(const k in pg){await p.goto('file://'+pg[k]);await p.waitForTimeout(300);await p.screenshot({path:'" + IMG + "'+k+'.png',clip:{x:0,y:0,width:390,height:800}});}await b.close();})()"
open(SP + "/n2/pg/shot.js", "w").write(js); subprocess.run(["node", SP + "/n2/pg/shot.js"], check=True); print("ok")
