import json, os, subprocess, sys, math, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
N='/tmp/claude-0/-home-user-Boss/8fc21346-7ea0-599c-8af3-38065edd5dfa/scratchpad/noel/'
D=N+'v4/'; sys.path.insert(0,D)
from spec import P
CL='/home/user/Boss/video_cloud4d/organique/clips/'
FONT='/home/user/Boss/video_cloud4d/organique/fonts/Poppins-Bold.ttf'
W_,H_,FPS=1080,1920,30; PINK=(255,70,165); TEMPO=float(os.environ.get('TEMPO','1.4')); GAP=0.02
VOICE=os.environ.get('VOICE','muapi')   # muapi | celine (fichiers D+id+'_celine.wav')
OUT=D+os.environ.get('OUTNAME','noel_v2.mp4')
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
# 1. audio : phrases accélérées, collées avec un petit silence
files=[D+pid+('_celine' if VOICE=='celine' else '')+'.wav' for pid,_,_,_ in P]
pd=[dur(f)/TEMPO for f in files]
starts=[];t=0
for d in pd: starts.append(t); t+=d+GAP
total_a=t-GAP; total=total_a+1.9
fc=''.join(f'[{i}:a]atempo={TEMPO}[a{i}];' for i in range(len(files)))
fc+=''.join(f'[a{i}]' + (f'apad=pad_dur={GAP}[b{i}];' if i<len(files)-1 else f'anull[b{i}];') for i in range(len(files)))
fc+=''.join(f'[b{i}]' for i in range(len(files)))+f'concat=n={len(files)}:v=0:a=1[o]'
cmd=['ffmpeg','-v','error','-y']
for f in files: cmd+=['-i',f]
subprocess.run(cmd+['-filter_complex',fc,'-map','[o]','-ar','44100',D+'voice.wav'],check=True)
# 2. plans
shots=[]  # dict(start,end,kind,src,idx)
for i,(pid,txt,cap,sh) in enumerate(P):
    s0=starts[i]; s1=starts[i]+pd[i]+GAP if i<len(P)-1 else total
    tw=sum(w for _,_,w in sh); a=s0
    for kind,src,w in sh:
        b=a+(s1-s0)*w/tw
        if shots and kind=='anim' and shots[-1]['kind']=='anim': shots[-1]['end']=b
        else: shots.append(dict(start=a,end=b,kind=kind,src=src))
        a=b
shots[-1]['end']=total
# 3. légendes mot à mot (temps proportionnels à la longueur, dans chaque phrase)
SMALL={"SI","TU","UN","DE","LE","LA","LES","DU","AU","EN","À","ON","PAS","SES","QUI","UNE","POUR","DES","ET","IL","SE","VA","L'ADORER"}
caps=[]
for i,(pid,txt,cap,sh) in enumerate(P):
    words=cap.split(); toks=[];pend=None
    for w in words:
        if w in("€","?"): toks[-1]+=' '+w; continue
        if pend: w=pend+' '+w; pend=None
        elif w in SMALL and w is not words[-1]: pend=w; continue
        toks.append(w)
    if pend: toks.append(pend)
    ls=[max(4,len(t)) for t in toks]; tt=sum(ls); t=starts[i]
    for tok,l in zip(toks,ls):
        d=pd[i]*l/tt; caps.append((tok,t,t+d)); t+=d
cst=[c[1] for c in caps]
fch={}
def font(sz):
    if sz not in fch: fch[sz]=ImageFont.truetype(FONT,sz)
    return fch[sz]
def mk(text):
    sz=150;maxw=W_-90
    while True:
        bb=font(sz).getbbox(text)
        if bb[2]-bb[0]<=maxw or sz<60: break
        sz-=4
    ws=text.split(' '); lines=[text]
    if bb[2]-bb[0]>maxw: h=len(ws)//2; lines=[' '.join(ws[:h]),' '.join(ws[h:])]
    lh=int(sz*1.15); hh=lh*len(lines)+30
    mask=Image.new('L',(W_,hh),0); md=ImageDraw.Draw(mask)
    for k,l in enumerate(lines): md.text((W_//2,lh*k+lh//2+10),l,font=font(sz),fill=255,anchor='mm')
    # transparence : 95 % en haut des lettres -> 35 % en bas
    fade=Image.new('L',(W_,hh),0); fd=ImageDraw.Draw(fade)
    for k in range(len(lines)):
        for y in range(lh):
            fd.line([(0,lh*k+y+10),(W_,lh*k+y+10)],fill=int(255-(255-130)*(y/lh)))
    alpha=ImageChops.multiply(mask,fade)
    fill=Image.new('RGB',(W_,hh),(105,0,58))
    # lueur rose douce sous les lettres (lisibilité sur fond rose, sans blanc)
    glow=mask.filter(ImageFilter.GaussianBlur(14)).point(lambda p:int(p*0.55))
    im=Image.new('RGBA',(W_,hh),(0,0,0,0))
    im.paste(Image.new('RGB',(W_,hh),(255,225,240)),(0,0),glow) if False else None
    sh=Image.new('RGBA',(W_,hh),(60,0,35,0)); sh.putalpha(glow.point(lambda p:int(p*0.6))); im.alpha_composite(sh)
    st=mask.filter(ImageFilter.MaxFilter(9)); stl=ImageChops.subtract(st,mask)
    so=Image.new('RGBA',(W_,hh),(255,185,222,0)); so.putalpha(ImageChops.multiply(stl,fade).point(lambda p:int(p*0.75))); im.alpha_composite(so)
    ly=Image.new('RGBA',(W_,hh),(0,0,0,0)); ly.paste(fill,(0,0),alpha); im.alpha_composite(ly)
    return im
cimgs=[mk(c[0]) for c in caps]
# 4. sources visuelles
FR=D+'fr/'; shutil.rmtree(FR,ignore_errors=True); os.makedirs(FR)
STILL={}
for k,s in enumerate(shots):
    if s['kind']=='still' and s['src'] not in STILL: STILL[s['src']]=Image.open(N+f"img/{s['src']}.png").convert('RGB')
    if s['kind']=='clip':
        d=f'{FR}c{k}/'; os.makedirs(d); L=s['end']-s['start']+0.4
        subprocess.run(['ffmpeg','-v','error','-y','-ss','0.2','-t',f'{L:.2f}','-i',CL+s['src']+'.mp4','-vf',f'fps={FPS},scale={W_}:{H_}:force_original_aspect_ratio=increase,crop={W_}:{H_}','-q:v','3',d+'%04d.jpg'],check=True)
        s['dir']=d; s['n']=len(os.listdir(d))
ANIM=N+'anim01/'; NA=len(os.listdir(ANIM))
def _sf(k,t):
    s=shots[k]; t=min(max(t,s['start']),s['end']); lt=t-s['start']
    if s['kind']=='anim':
        return Image.open(ANIM+f"{min(int(t*FPS)+1,NA):04d}.jpg").convert('RGB')
    if s['kind']=='clip':
        i=min(int(lt*FPS)+1,s['n']); im=Image.open(s['dir']+f'{i:04d}.jpg').convert('RGB')
        z=1.0+0.06*lt/max(0.3,s['end']-s['start']); tw,th=W_/z,H_/z
        return im.resize((W_,H_),Image.BILINEAR,box=((W_-tw)/2,(H_-th)/2,(W_+tw)/2,(H_+th)/2))
    im=STILL[s['src']]; iw,ih=im.size; p=lt/max(0.3,s['end']-s['start']); p=min(1,max(0,p))
    z=1.0+0.14*(p if k%2==0 else 1-p); tw,th=iw/z,ih/z
    cx=iw/2+iw*0.02*(p-0.5)*(1 if k%3 else -1); cy=ih/2
    cx=min(max(cx,tw/2),iw-tw/2); cy=min(max(cy,th/2),ih-th/2)
    return im.resize((W_,H_),Image.BICUBIC,box=(cx-tw/2,cy-th/2,cx+tw/2,cy+th/2))
def shot_frame(k,t):
    im=_sf(k,t); lt=t-shots[k]['start']
    if lt<0.2:
        z=1.0+0.12*(1-lt/0.2)**2; tw,th=W_/z,H_/z
        dx=int(14*math.sin(lt*90)*(1-lt/0.2))
        im=im.resize((W_,H_),Image.BILINEAR,box=((W_-tw)/2+dx,(H_-th)/2,(W_+tw)/2+dx,(H_+th)/2))
    return im
TR=['flash','zoom','whip','glitch','flash','slide','zoom','glitch']
TD=0.14
def ease(x): return 1-(1-x)**3
def frame(fi):
    t=fi/FPS
    k=max(i for i,s in enumerate(shots) if s['start']<=t+1e-9)
    cur=shot_frame(k,t)
    since=t-shots[k]['start']
    if k>0 and since<TD and not(shots[k]['kind']=='anim' and shots[k-1]['kind']=='anim'):
        x=since/TD; typ=TR[k%len(TR)]; prev=shot_frame(k-1,t)
        if typ=='flash':
            cur=Image.blend(cur,Image.new('RGB',(W_,H_),PINK),0.75*(1-x))
        elif typ=='zoom':
            z=1.0+0.35*(1-ease(x)); tw,th=W_/z,H_/z
            cur=cur.resize((W_,H_),Image.BILINEAR,box=((W_-tw)/2,(H_-th)/2,(W_+tw)/2,(H_+th)/2))
            cur=Image.blend(cur,Image.new('RGB',(W_,H_),PINK),0.35*(1-x))
        elif typ=='slide':
            off=int(W_*(1-ease(x))); base=Image.new('RGB',(W_,H_)); base.paste(prev,(-int(W_*0.35*ease(x)),0)); base.paste(cur,(off,0)); cur=base
        elif typ=='whip':
            r=int(60*(1-x))+1; sh=int(W_*0.25*(1-ease(x)))
            c2=cur.filter(ImageFilter.BoxBlur(r)); c2=ImageChops.offset(c2,sh,0); cur=Image.blend(c2,cur,ease(x))
        elif typ=='glitch':
            r,g,b=cur.split(); d=int(28*(1-x)); r=ImageChops.offset(r,d,0); b=ImageChops.offset(b,-d,0); cur=Image.merge('RGB',(r,g,b))
            cur=Image.blend(cur,Image.new('RGB',(W_,H_),PINK),0.25*(1-x))
    fr=cur.convert('RGBA')
    ci=None
    for j,s in enumerate(cst):
        if s<=t+1e-9: ci=j
    if ci is not None and shots[k]['src']!='endcard' and t<cst[ci]+0.8 and (ci+1>=len(cst) or t<cst[ci+1]):
        c=cimgs[ci]; age=t-cst[ci]; sc=1.0 if age>0.08 else 0.8+0.2*age/0.08
        if sc!=1.0: c=c.resize((int(c.width*sc),int(c.height*sc)),Image.BICUBIC)
        fr.alpha_composite(c,((W_-c.width)//2,int(H_*0.62)-c.height//2))
    return fr.convert('RGB').tobytes()
nf=int(total*FPS)
pr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W_}x{H_}','-r',str(FPS),'-i','-','-i',D+'voice.wav','-c:v','libx264','-preset','medium','-crf','24','-maxrate','3000k','-bufsize','6000k','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-t',f'{total:.2f}','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for fi in range(nf): pr.stdin.write(frame(fi))
pr.stdin.close(); pr.wait(); print('ok',OUT,round(total,1),'s',len(shots),'plans')
for s in shots: print(round(s['start'],2),round(s['end'],2),s['kind'],s['src'])
