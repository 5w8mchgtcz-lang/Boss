import numpy as np, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1350
SERIF='fonts/instrument-serif-italic.ttf'; I6='fonts/inter600.ttf'
PLUM=(59,32,53); ROSE=(194,77,127); BLUSH=(255,241,245); WHITE=(255,255,255); BEIGE=(246,226,214)
def F(p,s): return ImageFont.truetype(p,s)
def base(name,scale=1.0,dy=0,feather=50):
    src=Image.open(glob.glob('prod/%s*'%name)[0]).convert('RGB')
    bg=src.resize((W,H)).filter(ImageFilter.GaussianBlur(40))
    bg=bg.resize((int(W*1.15),int(H*1.15))).crop((int(W*.075),int(H*.075),int(W*.075)+W,int(H*.075)+H))
    fw,fh=int(W*scale),int(H*scale)
    fg=src.resize((fw,fh),Image.LANCZOS)
    m=Image.new('L',(fw,fh),255); d=ImageDraw.Draw(m)
    d.rectangle((0,0,fw,fh),outline=0,width=1)
    m=Image.new('L',(fw,fh),0); ImageDraw.Draw(m).rectangle((feather,feather,fw-feather,fh-feather),fill=255)
    m=m.filter(ImageFilter.GaussianBlur(feather/2.2))
    if scale>=1: m=Image.new('L',(fw,fh),255)
    out=bg.copy(); out.paste(fg,((W-fw)//2,dy+(H-fh)//2),m)
    return out.convert('RGBA')
def veil(im,top=0.16,bot=0.18):
    # voile crépuscule rose / beige très léger
    a=np.zeros((H,W,4),np.uint8)
    t=np.linspace(0,1,H)[:,None]
    c0=np.array([240,150,175]);c1=np.array([250,190,150])
    col=(c0*(1-t)+c1*t)
    al=(top*(1-t)+bot*t)*255
    a[...,:3]=col[:,None,:]; a[...,3]=np.repeat(al,W,1)
    return Image.alpha_composite(im,Image.fromarray(a,'RGBA'))
def text(d,xy,t,font,fill,anchor='la',stroke=0):
    d.text(xy,t,font=font,fill=fill,anchor=anchor,stroke_width=stroke,stroke_fill=fill)
def pill(im,box,fill,t,font,color=WHITE,r=None,alpha=255):
    L=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(L)
    x0,y0,x1,y1=box; r=r or (y1-y0)//2
    d.rounded_rectangle(box,r,fill=fill+(alpha,))
    text(d,((x0+x1)//2,(y0+y1)//2),t,font,color,'mm')
    return Image.alpha_composite(im,L)
def panel(im,box,alpha=225,r=44,fill=BLUSH):
    L=Image.new('RGBA',im.size,(0,0,0,0)); d=ImageDraw.Draw(L)
    sh=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((box[0],box[1]+14,box[2],box[3]+14),r,fill=(59,32,53,60))
    sh=sh.filter(ImageFilter.GaussianBlur(22))
    d.rounded_rectangle(box,r,fill=fill+(alpha,))
    return Image.alpha_composite(Image.alpha_composite(im,sh),L)
def centered(im,y,lines,font,fill,gap=1.05,stroke=1):
    d=ImageDraw.Draw(im); 
    for i,t in enumerate(lines):
        text(d,(W//2,y+i*int(font.size*gap)),t,font,fill,'ma',stroke)
def band(im,t,y=1250):
    return pill(im,(60,y,W-60,y+84),PLUM,t,F(SERIF,46),WHITE)

# 1 — le produit + le prix en un coup d'oeil
im=veil(base('8bad1e48',0.80,dy=60))
im=panel(im,(60,48,W-60,300))
centered(im,66,["Des nuages","sous tes pieds."],F(SERIF,104),PLUM,1.0,1)
im=pill(im,(60,1010,560,1120),ROSE,"dès 14,90 €",F(I6,62))
im=pill(im,(580,1010,W-60,1120),WHITE,"Cloud 4D",F(SERIF,62),PLUM,alpha=235)
im=band(im,"Livraison offerte dès 29 € · Retours 14 jours")
im.convert('RGB').save('prop/A_produit_prix.png')

# 2 — les 3 formules, lisibles tout de suite
im=veil(base('608076a4',0.80,dy=-40))
im=panel(im,(60,48,W-60,250))
centered(im,64,["Choisis ta formule"],F(SERIF,100),PLUM,1.0,1)
rows=[("1 paire","14,90 €",None),("2 paires","24,90 €","Notre conseil"),("3 paires","32,90 €","Meilleur prix")]
y=830
for a,b,tag in rows:
    on=tag=="Notre conseil"
    im=panel(im,(60,y,W-60,y+110),alpha=245 if on else 225,r=55,fill=(255,225,236) if on else BLUSH)
    d=ImageDraw.Draw(im)
    text(d,(120,y+55),a,F(I6,54),PLUM,'lm')
    text(d,(W-120,y+55),b,F(SERIF,70),ROSE,'rm',1)
    if tag: 
        im=pill(im,(430,y+30,690,y+80),ROSE,tag,F(I6,28))
    y+=128
im=band(im,"Livraison offerte dès 29 € · Retours 14 jours",1250) if False else im
im.convert('RGB').save('prop/B_formules.png')

# 3 — 30 secondes, 3 gestes
im=veil(base('hf_20261201_035951_68716c',1.0))
im=panel(im,(60,48,W-60,300))
centered(im,66,["30 secondes.","3 gestes."],F(SERIF,110),PLUM,1.0,1)
xs=[(60,380),(400,720),(740,W-60)]
labs=["1  Retire","2  Découpe","3  Glisse"]
for (x0,x1),t in zip(xs,labs):
    im=pill(im,(x0,1130,x1,1230),ROSE if t[0]=='3' else PLUM,t,F(I6,44))
im=pill(im,(60,1250,W-60,1330),BLUSH,"Pointures 35 à 46 · dès 14,90 €",F(I6,40),PLUM,alpha=240)
im.convert('RGB').save('prop/C_30s.png')

# 4 — le bénéfice émotionnel (femme)
im=veil(base('1f699041',1.0))
L=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(L)
for yy in range(H-520,H):
    a=int(235*((yy-(H-520))/520)**1.3); d.line((0,yy,W,yy),fill=PLUM+(a,))
im=Image.alpha_composite(im,L)
centered(im,H-470,["Fini les pieds","en feu le soir."],F(SERIF,112),WHITE,1.0,1)
im=pill(im,(60,1150,560,1250),ROSE,"dès 14,90 €",F(I6,58))
im=pill(im,(580,1150,W-60,1250),WHITE,"Semelles Cloud 4D",F(SERIF,50),PLUM,alpha=240)
im=pill(im,(60,1262,W-60,1330),BLUSH,"Livraison offerte dès 29 € · Retours 14 jours",F(I6,34),PLUM,alpha=235)
im.convert('RGB').save('prop/D_benefice.png')

# 5 — la matière (macro)
im=veil(base('6c7c24ea',1.0),0.14,0.16)
panel_box=(60,48,W-60,300)
im=panel(im,panel_box)
centered(im,66,["Mousse nuage 4D"],F(SERIF,100),PLUM,1.0,1)
d=ImageDraw.Draw(im); text(d,(W//2,200),"douce à chaque pas",F(SERIF,64),ROSE,'ma',1)
chips=["Respirante","Découpable 35-46","Légère"]
x=60
for t in chips:
    w=int(F(I6,40).getlength(t))+70
    im=pill(im,(x,1150,x+w,1236),BLUSH,t,F(I6,40),PLUM,alpha=240); x+=w+20
im=pill(im,(60,1254,W-60,1330),ROSE,"dès 14,90 € · Livraison offerte dès 29 €",F(I6,40))
im.convert('RGB').save('prop/E_matiere.png')
