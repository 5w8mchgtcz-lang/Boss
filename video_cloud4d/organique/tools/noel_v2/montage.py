import subprocess, sys, json
def build(chaos, segs, calm, calm_start, W, H, fps, out, speed=1.5):
    zs=[1.0,1.28,1.1,1.35,1.0,1.22]
    inputs=['-i',chaos,'-i',calm]; fc=[]; labels=[]
    for i,(a,b) in enumerate(segs):
        z=zs[i%len(zs)]; ox=(-0.03 if i%2 else 0.03)
        fc.append(f"[0:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{speed},fps={fps},scale={int(W*z)}:{int(H*z)}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-{W})/2+{ox}*iw:(ih-{H})/2,fade=t=in:st=0:d=0.1:color=white,setsar=1[s{i}]")
        labels.append(f"[s{i}]")
    fc.append(f"[1:v]trim=start={calm_start},setpts=PTS-STARTPTS,fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fade=t=in:st=0:d=0.1:color=white,setsar=1[calm]")
    labels.append("[calm]")
    fc.append(''.join(labels)+f"concat=n={len(labels)}:v=1:a=0[o]")
    subprocess.run(['ffmpeg','-v','error','-y']+inputs+['-filter_complex',';'.join(fc),'-map','[o]','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-an',out],check=True)
if __name__=='__main__':
    N='/tmp/claude-0/-home-user-Boss/8fc21346-7ea0-599c-8af3-38065edd5dfa/scratchpad/noel/'
    O='/home/user/Boss/video_cloud4d/organique/clips/noel/'
    segs01=[(0.9,1.5),(1.5,2.1),(2.1,2.7),(2.7,3.3),(3.3,3.9),(3.9,4.5)]
    segs12=[(0.1,0.7),(0.7,1.3),(1.3,1.9),(1.9,2.5),(2.5,3.1)]
    segs07=[(0.3,0.9),(0.9,1.5),(1.5,2.1),(2.1,2.7),(2.7,3.3),(3.3,3.9)]
    build(N+'c01.mp4',segs01,N+'v01.mp4',3.0,1080,1920,30,N+'m01_hd.mp4')
    build(N+'c12.mp4',segs12,N+'v12.mp4',2.0,720,1280,24,O+'12.mp4')
    build(N+'c07.mp4',segs07,N+'v07.mp4',1.5,720,1280,24,O+'07.mp4')
