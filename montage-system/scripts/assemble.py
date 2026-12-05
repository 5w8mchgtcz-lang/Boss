import json, subprocess, os
HERE=os.path.dirname(os.path.abspath(__file__)); O=HERE+'/out5'
U='/root/.claude/uploads/13a03af2-80ab-544b-9229-2cf6c6d35b0b/'
SRC={'a':U+'a902b7eb-copy_68C29BC9-13F6-49CE-8BC1-9F3CB1FAF74F.mov','b':U+'3e63b968-copy_F4B4CBE0-6325-4A5B-AEA5-32AB8061DE12.mov'}
cuts=json.load(open(O+'/timeline.json'))
os.makedirs(O+'/seg',exist_ok=True)
fl=[]
for i,c in enumerate(cuts):
    p=f"{O}/seg/{i:02d}.wav"
    d=c['dur']
    subprocess.run(['ffmpeg','-y','-v','error','-ss',f"{c['s']:.4f}",'-t',f"{d:.4f}",'-i',SRC[c['clip']],'-vn','-ac','1','-ar','48000',
      '-af',f"afade=t=in:d=0.008,afade=t=out:st={d-0.008:.4f}:d=0.008",p],check=True)
    fl.append(p)
open(O+'/list.txt','w').write(''.join(f"file '{p}'\n" for p in fl))
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',O+'/list.txt','-c','copy',O+'/raw48.wav'],check=True)
print(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',O+'/raw48.wav'],capture_output=True,text=True).stdout)
