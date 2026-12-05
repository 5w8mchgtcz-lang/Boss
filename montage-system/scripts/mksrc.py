import json, subprocess, os
HERE=os.path.dirname(os.path.abspath(__file__)); O=HERE+'/out5'
U='/root/.claude/uploads/13a03af2-80ab-544b-9229-2cf6c6d35b0b/'
SRC=[U+'a902b7eb-copy_68C29BC9-13F6-49CE-8BC1-9F3CB1FAF74F.mov',U+'3e63b968-copy_F4B4CBE0-6325-4A5B-AEA5-32AB8061DE12.mov']
cuts=json.load(open(O+'/timeline.json'))
fc=[];vl=[]
for i,c in enumerate(cuts):
    k=0 if c['clip']=='a' else 1
    fc.append(f"[{k}:v]trim=start={c['s']:.4f}:duration={c['n']/30:.4f},setpts=PTS-STARTPTS,fps=30,trim=end_frame={c['n']},setsar=1[v{i}]")
    vl.append(f'[v{i}]')
fc.append(''.join(vl)+f"concat=n={len(vl)}:v=1:a=0[o]")
open(O+'/src_graph.txt','w').write(';\n'.join(fc))
subprocess.run(['ffmpeg','-y','-v','error','-i',SRC[0],'-i',SRC[1],'-filter_complex_script',O+'/src_graph.txt','-map','[o]','-c:v','libx264','-crf','10','-preset','fast','-pix_fmt','yuv420p','-r','30',O+'/src5.mp4'],check=True)
