#!/usr/bin/env python3
"""Copy of the reference subtitle style: one white editorial-serif word at a time, mid-screen, hard cut, faint soft shadow. In FRONT of the person."""
import os, json, shutil
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE=os.path.dirname(os.path.abspath(__file__)); O=HERE+'/out5'; SUBS=O+'/subs6'
FPS=30; W,H=2160,3840; BAND_H=700
CENTER_Y=0.49
BAND_Y=int(H*CENTER_Y)-BAND_H//2
FONT=HERE+'/fonts/Newsreader.ttf'
TRACK=-0.035   # tight tracking (em)
def size_for_ref():
    # reference: "produit" ~ 27-28% of frame width
    f=ImageFont.truetype(FONT,200); w=f.getlength('produit')+6*TRACK*200
    return int(200*0.28*W/w)
FS=size_for_ref()
F=ImageFont.truetype(FONT,FS)
def word_img(txt):
    txt=txt.replace("'",'\u2019')
    adv=[F.getlength(txt[:i])+i*TRACK*FS for i in range(len(txt)+1)]
    tw=int(adv[-1]); pad=int(FS*0.6)
    w,h=tw+2*pad,int(FS*1.9)
    m=Image.new('L',(w,h),0); d=ImageDraw.Draw(m)
    for i,ch in enumerate(txt): d.text((pad+adv[i],int(FS*0.35)),ch,font=F,fill=255,stroke_width=max(1,FS//150),stroke_fill=255)
    m=np.asarray(m,np.float32)/255
    sh=cv2.GaussianBlur(m,(0,0),FS*0.018); sh=np.roll(sh,int(FS*0.012),0)*0.42
    a=m+sh*(1-m)
    rgb=np.where(a[...,None]>1e-4,(m[...,None]*np.array([255,253,251],np.float32))/np.maximum(a[...,None],1e-4),0)
    out=np.zeros((BAND_H,W,4),np.uint8)
    y0=(BAND_H-h)//2; x0=(W-w)//2
    sx=max(0,-x0); 
    sub=np.concatenate([rgb,a[...,None]*255],-1)
    xs=max(0,x0); xe=min(W,x0+w)
    out[y0:y0+h,xs:xe]=np.clip(sub[:,xs-x0:xe-x0]+0.5,0,255).astype(np.uint8) if y0>=0 else 0
    return out
def render(cuts,total):
    shutil.rmtree(SUBS,ignore_errors=True); os.makedirs(SUBS)
    blank=SUBS+'/blank.png'; cv2.imwrite(blank,np.zeros((BAND_H,W,4),np.uint8))
    words=[]
    for c in cuts:
        base=c['off']/FPS; ws=[w for w in c['words'] if w['text']]
        for i,w in enumerate(ws):
            nxt=ws[i+1]['t0'] if i+1<len(ws) else c['dur']
            end=nxt if nxt-w['t1']<0.45 else min(nxt,w['t1']+0.3)
            words.append((w['text'],base+max(0,w['t0']-0.03),base+end))
    cache={}
    for f in range(total):
        t=f/FPS+1e-4; key=None
        for txt,a,b in words:
            if a<=t<b: key=txt; break
        dst=f'{SUBS}/{f+1:05d}.png'
        if key is None: os.link(blank,dst); continue
        p=cache.get(key)
        if p is None:
            p=f'{SUBS}/u{len(cache):04d}.png'; im=word_img(key)
            cv2.imwrite(p,cv2.cvtColor(im,cv2.COLOR_RGBA2BGRA),[cv2.IMWRITE_PNG_COMPRESSION,1]); cache[key]=p
        os.link(p,dst)
if __name__=='__main__':
    cuts=json.load(open(O+'/timeline.json')); total=sum(c['n'] for c in cuts)
    print('font size',FS); render(cuts,total)
