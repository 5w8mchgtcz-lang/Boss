import json, subprocess, numpy as np, cv2, onnxruntime as ort
from scipy.ndimage import gaussian_filter1d
O='out5'; W,H=720,1280; FPS=30
cuts=json.load(open(O+'/timeline.json')); N=sum(c['n'] for c in cuts)
starts=[c['off'] for c in cuts]+[N]
M=ort.InferenceSession('models/matte/modnet.onnx',providers=['CPUExecutionProvider']); iname=M.get_inputs()[0].name
RW,RH=384,672
def predict(rgb):
    x=(cv2.resize(rgb,(RW,RH),interpolation=cv2.INTER_AREA).astype(np.float32)/255-0.5)/0.5
    y=M.run(None,{iname:x.transpose(2,0,1)[None]})[0][0,0]
    return cv2.resize(y,(W,H),interpolation=cv2.INTER_LINEAR)
def clean(a):
    a=np.clip((a-0.30)/0.45,0,1); a=a*a*(3-2*a)
    b=(a>0.5).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(b)
    if n>2:
        keep=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); k=(lab==keep).astype(np.uint8)
        k=cv2.dilate(k,np.ones((25,25),np.uint8))
        a=a*k
    return a.astype(np.float32)
# pass 1: matte + stats
cap=cv2.VideoCapture(O+'/src5.mp4'); frames=[]; mattes=[]; L=[]; cen=[]
prev=None; ci=0
for i in range(N):
    ok,f=cap.read(); assert ok
    if ci+1<len(starts) and i>=starts[ci+1]: ci+=1
    a=clean(predict(cv2.cvtColor(f,cv2.COLOR_BGR2RGB)))
    if prev is not None and i!=starts[ci]: a=0.55*a+0.45*prev
    prev=a; mattes.append((a*255).astype(np.uint8)); frames.append(f)
    y=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY).astype(np.float32)
    m=(a>0.9)&(y>55)
    L.append(float(np.median(y[m])) if m.sum()>3000 else float(np.median(y[a>0.9])) if (a>0.9).sum()>1000 else 110.0)
    ys,xs=np.where(a>0.5)
    if len(ys): 
        top=ys.min(); sel=ys<top+int(0.25*(ys.max()-top+1)); cen.append((float(xs[sel].mean()),float(top+0.14*H)))
    else: cen.append((W/2,0.3*H))
    if i%100==0: print('pass1',i,flush=True)
L=np.array(L); cen=np.array(cen)
# smooth within cuts
Ls=L.copy(); cs=cen.copy()
for c in range(len(cuts)):
    s,e=starts[c],starts[c+1]
    Ls[s:e]=gaussian_filter1d(L[s:e],5,mode='nearest')
    cs[s:e]=gaussian_filter1d(cen[s:e],8,axis=0,mode='nearest')
TARGET=140.0
G=np.clip(TARGET/np.maximum(Ls,1),0.75,2.2)
np.save(O+'/face_luma_raw.npy',L); np.save(O+'/gain.npy',G)
# pass 2: light + write
def pipe(path,pix,extra=[]):
    return subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt',pix,'-s',f'{W}x{H}','-r','30','-i','-']+extra+[path],stdin=subprocess.PIPE)
pl=pipe(O+'/src5_lit.mp4','bgr24',['-c:v','libx264','-crf','8','-preset','fast','-pix_fmt','yuv420p'])
pm=pipe(O+'/matte5.mkv','gray',['-c:v','ffv1'])
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
Lout=[]
for i in range(N):
    f=frames[i].astype(np.float32)/255; a=mattes[i].astype(np.float32)/255
    x=np.power(f,1/np.float32(1.0))  # sRGB-ish treat as display; apply gain in display domain via gamma-aware exposure
    lin=np.power(f,2.2)*(G[i]**2.2)
    lin=lin/(1+0.25*lin)*1.25          # soft shoulder
    out=np.power(np.clip(lin,0,4),1/2.2)
    out=np.clip(out,0,1)
    cx,cy=cs[i]
    k=np.exp(-(((xx-cx)/(0.55*W))**2+((yy-cy)/(0.60*W))**2)).astype(np.float32)
    kk=(0.10+0.16*a)*k
    key=np.stack([kk*1.0,kk*0.97,kk*0.90],-1)      # B,G,R warm
    out=1-(1-out)*(1-key)
    out=out+0.05*np.power(1-out,3)                   # shadow fill
    out=np.clip(out,0,1)
    pl.stdin.write((out*255+0.5).astype(np.uint8).tobytes()); pm.stdin.write(mattes[i].tobytes())
    Lout.append(float(np.median(cv2.cvtColor((out*255).astype(np.uint8),cv2.COLOR_BGR2GRAY)[(a>0.9)&(cv2.cvtColor((out*255).astype(np.uint8),cv2.COLOR_BGR2GRAY)>55)])) if (a>0.9).sum()>3000 else -1)
    if i%100==0: print('pass2',i,flush=True)
pl.stdin.close(); pm.stdin.close(); pl.wait(); pm.wait()
np.save(O+'/face_luma_out.npy',np.array(Lout)); np.save(O+'/face_center.npy',cs)
print('raw luma min/max',L.min(),L.max(),'out',min(Lout),max(Lout))
