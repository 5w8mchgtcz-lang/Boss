"""Reel organique avec la voix de la pub (extraits) ou sans voix, même style que la pub « Nuage Rose » (sous-titres serif italique rose, plans b-roll, cartes ✓, gouttes d'eau).
usage: cd video_cloud4d && python3 -I organique/tools/reel.py organique/specs/jNN.json <dossier_sortie>
Spec JSON : {"name","style":"rose|blush","lines":[{"text","clip","cin","dur","z":[z0,z1],"label?","full?","check?"}],"tail":0.8}
Sortie : <dossier>/<name>.mp4 (1080x1920, 30 fps, son stéréo)."""
import sys, os, json, subprocess, wave, numpy as np
spec_path, out = sys.argv[1:3]
S = json.load(open(spec_path)); os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); ORG = os.path.dirname(HERE); ROOT = os.path.dirname(ORG)   # ROOT = video_cloud4d
VOIX = json.load(open(os.path.join(ORG, "voix", "ad_nuage_mots.json"))); VWAV = os.path.join(ORG, "voix", "ad_nuage.wav")
import re
def dec(p):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", "44100", "-"], capture_output=True).stdout, np.float32).copy()
SRC = dec(VWAV); SR = 44100; GAP = .22
t = 0.0; shots = []; chunks = []; events = []; n_check = 0; vparts = []
for ln in S["lines"]:
    if "voice" in ln:                                                     # extrait de la voix de la pub : mots a..b (indices dans ad_nuage_mots.json)
        a, b = ln["voice"]; s0 = max(0, VOIX[a][1] - .06); s1 = VOIX[b][2] + .08; d = (s1 - s0) + GAP
        vparts.append((t, SRC[int(s0 * SR): int(s1 * SR)]))
        cur = []
        def flush():
            global cur
            if cur: chunks.append(dict(t0=round(t + cur[0][1] - s0 - .03, 3), t1=round(t + cur[-1][2] - s0 + .12, 3), words=[c[0] for c in cur])); cur = []
        for w in VOIX[a:b + 1]:
            word = re.sub(r"[^\wÀ-ÿ'-]", "", w[0]).upper()
            if not word: continue
            cur.append((word, w[1], w[2]))
            if len(cur) >= 3 or re.search(r"[.,…]$", w[0]): flush()
        flush()
    else:
        d = ln["dur"]; words = ln["text"].upper().split(); per = 2 if len(words) > 2 else 1
        groups = [words[i:i + per] for i in range(0, len(words), per)]; w = (d - .25) / len(groups)
        for k, g in enumerate(groups): chunks.append(dict(t0=round(t + .1 + k * w, 3), t1=round(t + .1 + (k + 1) * w, 3), words=g))
    sh = ln["shots"]; each = d / len(sh)
    for k, (clip, cin, z0, z1) in enumerate(sh):
        shots.append(dict(t0=round(t + k * each, 3), t1=round(t + (k + 1) * each, 3), clip=clip, cin=cin, z0=z0, z1=z1, spd=1.0, fit=0))
    if ln.get("check"): events.append(dict(kind="check", t=round(t + ln.get("check_t", .4), 3), label=ln["check"], n=n_check)); n_check += 1
    if ln.get("cta"): events.append(dict(kind="cta", t=round(t + .3, 3)))                 # carte « -10 % BIENVENUE10 » (pubs uniquement, jamais en organique)
    t += d
total = round(t + S.get("tail", .8), 3); shots[-1]["t1"] = total
T = dict(fps=30, total=total, voice_total=total, chunks=chunks, shots=shots, events=events, cuts=[s["t0"] for s in shots[1:]], words=[])
wd = os.path.join(out, "work"); os.makedirs(wd, exist_ok=True)
json.dump(T, open(f"{wd}/timing.json", "w"), ensure_ascii=False)
track = np.zeros(int(total * SR), np.float32)
for t0, x in vparts:
    x = x.copy(); f = int(.008 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f); i = int(t0 * SR); track[i:i + len(x)] += x[: len(track) - i]
with wave.open(f"{wd}/voice.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(track, -1, 1) * 32767).astype("<i2").tobytes())
env = dict(os.environ, FEM=S.get("style", "rose"), MUSIC=str(S.get("music", 0)))
clips = os.path.join(ORG, "clips")
subprocess.run([sys.executable, "-I", os.path.join(ROOT, "render_fem.py"), clips, f"{wd}/timing.json", f"{wd}/video.mp4"], check=True, env=env, cwd=ROOT)
subprocess.run([sys.executable, "-I", os.path.join(ROOT, "audio_douce.py"), wd, os.path.join(ORG, "sons"), f"{wd}/audio.wav"], check=True, cwd=ROOT)
final = os.path.join(out, S["name"] + ".mp4")
sp = float(S.get("speed", 1.0))                                              # ex. 1.08 : un peu plus rapide (voix au même ton)
if sp == 1.0:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{wd}/video.mp4", "-i", f"{wd}/audio.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
else:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{wd}/video.mp4", "-i", f"{wd}/audio.wav", "-filter_complex", f"[0:v]setpts=PTS/{sp},fps=30[v];[1:a]atempo={sp}[a]", "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
print("ok", final)
