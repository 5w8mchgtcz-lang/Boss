"""Reel organique sans voix, même style que la pub « Nuage Rose » (sous-titres serif italique rose, plans b-roll, cartes ✓, gouttes d'eau).
usage: cd video_cloud4d && python3 -I organique/tools/reel.py organique/specs/jNN.json <dossier_sortie>
Spec JSON : {"name","style":"rose|blush","lines":[{"text","clip","cin","dur","z":[z0,z1],"label?","full?","check?"}],"tail":0.8}
Sortie : <dossier>/<name>.mp4 (1080x1920, 30 fps, son stéréo)."""
import sys, os, json, subprocess, wave, numpy as np
spec_path, out = sys.argv[1:3]
S = json.load(open(spec_path)); os.makedirs(out, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); ORG = os.path.dirname(HERE); ROOT = os.path.dirname(ORG)   # ROOT = video_cloud4d
t = 0.0; shots = []; chunks = []; events = []; n_check = 0
for ln in S["lines"]:
    d = ln["dur"]; z0, z1 = ln.get("z", [1.0, 1.07])
    shots.append(dict(t0=round(t, 3), t1=round(t + d, 3), clip=ln["clip"], cin=ln.get("cin", 0.0), z0=z0, z1=z1, spd=1.0, fit=ln.get("fit", 0)))
    words = ln["text"].upper().split(); per = 3 if len(words) > 4 else 2 if len(words) > 2 else 1
    groups = [words[i:i + per] for i in range(0, len(words), per)]; span = d - .25; w = span / len(groups)
    for k, g in enumerate(groups):
        a = t + .1 + k * w; b = t + .1 + (k + 1) * w if k < len(groups) - 1 else t + d
        chunks.append(dict(t0=round(a, 3), t1=round(b, 3), words=g))
    if ln.get("label"): events.append(dict(kind="label", t=round(t, 3), t1=round(t + d, 3), text=ln["label"]))
    if ln.get("full"): events.append(dict(kind="full", t=round(t + .5, 3), dur=min(.9, d - .6), text=ln["full"], sub=""))
    if ln.get("check"): events.append(dict(kind="check", t=round(t + .4, 3), label=ln["check"], n=n_check)); n_check += 1
    t += d
total = round(t + S.get("tail", .8), 3); shots[-1]["t1"] = total
T = dict(fps=30, total=total, voice_total=total, chunks=chunks, shots=shots, events=events, cuts=[s["t0"] for s in shots[1:]], words=[])
wd = os.path.join(out, "work"); os.makedirs(wd, exist_ok=True)
json.dump(T, open(f"{wd}/timing.json", "w"), ensure_ascii=False)
with wave.open(f"{wd}/voice.wav", "wb") as w:                                  # pas de voix : piste silencieuse
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(np.zeros(int(total * 44100), "<i2").tobytes())
env = dict(os.environ, FEM=S.get("style", "rose"))
clips = os.path.join(ORG, "clips")
subprocess.run([sys.executable, "-I", os.path.join(ROOT, "render_fem.py"), clips, f"{wd}/timing.json", f"{wd}/video.mp4"], check=True, env=env, cwd=ROOT)
subprocess.run([sys.executable, "-I", os.path.join(ROOT, "audio_douce.py"), wd, os.path.join(ORG, "sons"), f"{wd}/audio.wav"], check=True, cwd=ROOT)
final = os.path.join(out, S["name"] + ".mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{wd}/video.mp4", "-i", f"{wd}/audio.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
print("ok", final)
