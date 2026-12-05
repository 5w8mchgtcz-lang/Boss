from faster_whisper import WhisperModel
import json, wave, numpy as np
m=WhisperModel('models/fw-medium',device='cpu',compute_type='int8',cpu_threads=4)
out={}
for clip in ['a','b']:
    w_=wave.open(f'{clip}/{clip}.wav'); x=np.frombuffer(w_.readframes(w_.getnframes()),dtype=np.int16).astype(np.float32)/32768
    segs,info=m.transcribe(x,language='fr',word_timestamps=True,beam_size=5,vad_filter=False,condition_on_previous_text=False,initial_prompt="Discours de motivation en français, oral, langage familier.")
    ws=[]
    for s in segs:
        for w in s.words: ws.append(dict(w=w.word.strip(),s=round(w.start,2),e=round(w.end,2),p=round(w.probability,2)))
    out[clip]=ws
    print(clip,' '.join(f"{w['w']}[{w['s']}-{w['e']}|{w['p']}]" for w in ws),'\n',flush=True)
json.dump(out,open('words.json','w'),ensure_ascii=False,indent=0)
