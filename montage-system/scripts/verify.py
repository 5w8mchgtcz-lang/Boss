import os, sys, numpy as np, wave, json
from faster_whisper import WhisperModel
p=sys.argv[1]
import subprocess
raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
x=np.frombuffer(raw,np.float32)
m=WhisperModel(os.environ.get('FW_MODEL','models/fw-medium'),device='cpu',compute_type='int8')
seg,_=m.transcribe(x,language='fr',word_timestamps=True,beam_size=5,vad_filter=False)
out=[]
for s in seg:
    for w in s.words: out.append((round(w.start,2),round(w.end,2),w.word.strip(),round(w.probability,2)))
print(' '.join(f"{w[2]}" for w in out))
print([w for w in out if w[3]<0.6])
