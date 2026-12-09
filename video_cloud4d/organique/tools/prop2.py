exec(open('prop.py').read().split("# 1 —")[0])
import os
OUT=os.environ.get('OUT','posts/')
def bgblush(top=(255,232,240),bot=(250,214,226)):
    t=np.linspace(0,1,H)[:,None,None]
    a=(np.array(top)*(1-t)+np.array(bot)*t)*np.ones((H,W,3))
    return Image.fromarray(a.astype(np.uint8)).convert('RGBA')
def wrap(d,t,font,maxw):
    out=[];cur=''
    for w in t.split():
        if d.textlength((cur+' '+w).strip(),font=font)<=maxw: cur=(cur+' '+w).strip()
        else: out.append(cur);cur=w
    out.append(cur);return out

# 1 — NOTES
im=bgblush(); im=panel(im,(70,120,W-70,1130),alpha=250,r=46,fill=(255,251,246))
d=ImageDraw.Draw(im)
text(d,(130,180),"‹ Notes",F(I6,40),ROSE,'la'); 
text(d,(130,270),"Ma journée debout",F(SERIF,104),PLUM,'la',1)
items=["8 h debout","2 h de transport","Les escaliers du métro","Courses du soir","Ce soir : semelle nuage"]
y=450
for i,t in enumerate(items):
    last=i==len(items)-1
    d.ellipse((130,y+8,182,y+60),outline=ROSE,width=5,fill=ROSE if last else None)
    if last: d.line((142,y+34,153,y+46,171,y+22),fill=WHITE,width=6)
    text(d,(215,y+34),t,F(I6,50),ROSE if last else PLUM,'lm')
    y+=118
text(d,(130,1040),"Dès 14,90 € · lien en bio",F(I6,38),(150,110,130),'la')
im=pill(im,(160,1190,W-160,1290),ROSE,"Cocoon & Cie · Semelles Cloud 4D",F(I6,40))
im.convert('RGB').save(OUT+'J01_notes.png')

# 2 — GROS TITRE
im=Image.new('RGBA',(W,H),(255,250,246,255)); d=ImageDraw.Draw(im)
d.rectangle((0,0,W,150),fill=PLUM)
text(d,(60,75),"LE JOURNAL DES PIEDS",F(I6,46),WHITE,'lm')
text(d,(W-60,75),"À LA UNE",F(I6,34),(255,170,208),'rm')
src=Image.open(glob.glob('prod/6c7c24ea*')[0]).convert('RGB').resize((W-120,620))
im.paste(src,(60,190))
heads=wrap(d,"Les semelles d'origine : fines, plates, oubliées",F(SERIF,104),W-120)
for i,t in enumerate(heads): text(d,(60,845+i*108),t,F(SERIF,104),PLUM,'la',1)
text(d,(60,1195),"Une mousse nuage, ça se ressent dès le premier pas.",F(I6,36),(110,80,100),'la')
im=pill(im,(60,1262,W-60,1330),ROSE,"Semelles Cloud 4D · dès 14,90 €",F(I6,36))
im.convert('RGB').save(OUT+'J02_titre.png')

# 3 — FIL DE MESSAGES (mise en scène)
im=bgblush((250,244,248),(252,232,240)); d=ImageDraw.Draw(im)
text(d,(W//2,120),"Conversation imaginée",F(I6,34),(150,110,130),'mm')
msgs=[("l","Tu as mal aux pieds le soir ?"),("r","Après 8 h debout, oui…"),("l","Change juste ta semelle."),("r","Tu parles de la mousse nuage ?"),("l","Oui. 30 secondes, tu la coupes à ta pointure."),("r","Je commande ça ce soir")]
y=200
for side,t in msgs:
    f=F(I6,46); lines=wrap(d,t,f,640)
    w=max(int(d.textlength(l,font=f)) for l in lines)+80; h=len(lines)*62+44
    x0=60 if side=='l' else W-60-w
    col=(255,255,255) if side=='l' else ROSE; tc=PLUM if side=='l' else WHITE
    im=panel(im,(x0,y,x0+w,y+h),alpha=255,r=44,fill=col); d=ImageDraw.Draw(im)
    for i,l in enumerate(lines): text(d,(x0+40,y+22+i*62),l,f,tc,'la')
    y+=h+34
im=pill(im,(60,1230,W-60,1318),PLUM,"Semelles Cloud 4D · lien en bio",F(I6,40))
im.convert('RGB').save(OUT+'J03_messages.png')
