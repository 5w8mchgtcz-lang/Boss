import numpy as np, cv2, subprocess, json
from scipy.ndimage import gaussian_filter1d
from skin import rd, skin_luma, O, W, H, N, c as cuts
S=np.load(O+'/skin_src5.mp4.npy'); cs=np.load(O+'/face_center.npy')
idx=np.arange(N); ok=~np.isnan(S); S=np.interp(idx,idx[ok],S[ok])
Ss=S.copy()
for k in cuts:
    s,e=k['off'],k['off']+k['n']; Ss[s:e]=gaussian_filter1d(S[s:e],6,mode='nearest')
T=165.0
G=np.clip(T/Ss,0.85,1.5)
print('gain range',G.min(),G.max())
pv=subprocess.Popen(['ffmpeg','-v','error','-i',O+'/src5.mp4','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
pm=subprocess.Popen(['ffmpeg','-v','error','-i',O+'/matte5.mkv','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
pw=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-crf','8','-preset','fast','-pix_fmt','yuv420p',O+'/src5_lit3.mp4'],stdin=subprocess.PIPE)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
for i in range(N):
    f=rd(pv,W*H*3).reshape(H,W,3).astype(np.float32)/255; a=rd(pm,W*H).reshape(H,W).astype(np.float32)/255
    x=f*G[i]
    x=np.where(x>0.78,0.78+0.22*np.tanh((x-0.78)/0.22),x)
    cx,cy=cs[i]
    k=np.exp(-(((xx-cx)/(0.55*W))**2+((yy-cy)/(0.60*W))**2))
    kk=(0.05+0.07*a)*k
    key=np.stack([kk,kk*0.97,kk*0.91],-1)
    x=1-(1-x)*(1-key)
    x=x+0.05*np.power(1-x,3)          # shadow fill
    pw.stdin.write((np.clip(x,0,1)*255+0.5).astype(np.uint8).tobytes())
pw.stdin.close(); pw.wait()
