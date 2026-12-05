import numpy as np, cv2, subprocess, json, sys
O='out5'; W,H=720,1280
c=json.load(open(O+'/timeline.json')); N=sum(k['n'] for k in c)
def rd(pr,n): return np.frombuffer(pr.stdout.read(n),np.uint8)
def skin_luma(bgr,a):
    core=a>230
    ys,xs=np.where(core)
    if len(ys)<2000: return np.nan
    top=ys.min(); reg=core.copy(); reg[top+int(0.30*(ys.max()-top)):]=False
    y=cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)
    b,g,r=[bgr[...,k].astype(int) for k in range(3)]
    m=reg&(r>b+15)&(y>60)
    return float(np.median(y[m])) if m.sum()>1500 else np.nan
if __name__=='__main__':
    for p in sys.argv[1:]:
        pv=subprocess.Popen(['ffmpeg','-v','error','-i',O+'/'+p,'-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
        pm=subprocess.Popen(['ffmpeg','-v','error','-i',O+'/matte5.mkv','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
        r=[]
        for i in range(N):
            r.append(skin_luma(rd(pv,W*H*3).reshape(H,W,3),rd(pm,W*H).reshape(H,W)))
        r=np.array(r); np.save(O+'/skin_'+p+'.npy',r)
        print(p,[round(float(np.nanmean(r[k['off']:k['off']+k['n']]))) for k in c],'std',round(float(np.nanstd(r)),1),'nan',int(np.isnan(r).sum()))
