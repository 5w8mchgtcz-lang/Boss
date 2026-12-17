import subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='/home/user/Boss/video_cloud4d/organique/fonts/'
W,H=1080,1920
def font(n,s): return ImageFont.truetype(F+n,s)
def txt_png(name, lines, size=118, y=1130, color=(255,255,255,235), subs=None):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    ft=font('Poppins-Bold.ttf',size)
    # ombre douce
    sh=Image.new('RGBA',(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sh)
    for i,l in enumerate(lines): sd.text((74,y+i*int(size*1.08)+6),l,font=ft,fill=(120,0,60,110))
    sh=sh.filter(ImageFilter.GaussianBlur(10)); im.alpha_composite(sh)
    d=ImageDraw.Draw(im)
    for i,l in enumerate(lines): d.text((70,y+i*int(size*1.08)),l,font=ft,fill=color)
    # logo
    d.text((W//2,70),'cocoon & cie',font=font('Poppins-SemiBold.ttf',50),fill=(255,255,255,235),anchor='mt')
    im.save(name)
txt_png('t_a.png',['LE CADEAU','DE NOËL QUE','TOUT LE MONDE','VA ADORER'],size=104,y=1000)
txt_png('t_b.png',['LIVRAISON','OFFERTE','DÈS 24,90 €'],size=124,y=1180)
txt_png('t_c.png',['10,97 €','LA PAIRE','EN PACK DE 3'],size=124,y=1180)
txt_png('t_d.png',['DU 35','AU 42'],size=150,y=1250)
# carte de fin
im=Image.new('RGB',(W,H),(8,8,10)); d=ImageDraw.Draw(im)
d.text((W//2,700),'cocoon & cie',font=font('Poppins-SemiBold.ttf',64),fill='white',anchor='mm')
def grad(text,size,y,c1=(255,120,200),c2=(255,40,150)):
    ft=font('Poppins-Bold.ttf',size); m=Image.new('L',(W,H),0); ImageDraw.Draw(m).text((W//2,y),text,font=ft,fill=255,anchor='mm')
    g=Image.new('RGB',(W,H)); gd=ImageDraw.Draw(g)
    for yy in range(H): t=min(1,max(0,(yy-(y-size))/(2*size))); gd.line([(0,yy),(W,yy)],fill=tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3)))
    glow=m.filter(ImageFilter.GaussianBlur(14)); im.paste(Image.new('RGB',(W,H),(255,60,160)),(0,0),glow.point(lambda p:int(p*0.45)))
    im.paste(g,(0,0),m)
grad('NOËL',210,900); grad('CLOUD 4D',150,1080)
d=ImageDraw.Draw(im)
d.text((W//2,1250),'Livraison offerte dès 24,90 €',font=font('Poppins-SemiBold.ttf',50),fill=(255,150,205),anchor='mm')
d.text((W//2,1420),'COMMANDER MAINTENANT',font=font('Poppins-SemiBold.ttf',46),fill='white',anchor='mm')
im.save('end.png')
