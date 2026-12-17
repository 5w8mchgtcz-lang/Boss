import json, subprocess, sys, time, urllib.request, os
sys.path.insert(0,'/tmp/claude-0/-home-user-Boss/8fc21346-7ea0-599c-8af3-38065edd5dfa/scratchpad/noel/v2')
from spec import P
D='/tmp/claude-0/-home-user-Boss/8fc21346-7ea0-599c-8af3-38065edd5dfa/scratchpad/noel/v2/'
tot=0
for pid,txt,cap,shots in P:
    if os.path.exists(D+pid+'.wav'): continue
    body=json.dumps({"prompt":txt,"language_code":"fr","speed":1.0,"stability":0.45,"similarity_boost":0.75}).encode()
    r=urllib.request.Request("https://api.muapi.ai/api/v1/elevenlabs-tts-turbo-2-5",data=body,headers={"Content-Type":"application/json"})
    res=json.load(urllib.request.urlopen(r,timeout=60)); tot+=res['cost']['amount_usd']; rid=res['request_id']
    for _ in range(40):
        try: p=json.load(urllib.request.urlopen(f"https://api.muapi.ai/api/v1/predictions/{rid}/result",timeout=30))
        except Exception as e: time.sleep(2); continue
        if p.get('status')=='completed': urllib.request.urlretrieve(p['outputs'][0],D+pid+'.mp3'); break
        time.sleep(2)
    subprocess.run(['ffmpeg','-v','error','-y','-i',D+pid+'.mp3','-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse','-ar','44100','-ac','1',D+pid+'.wav'],check=True)
    print(pid, subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',D+pid+'.wav']).decode().strip())
print('cost',round(tot,4))
