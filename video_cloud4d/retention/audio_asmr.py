"""Bande-son « ASMR doux » (vidéo B) : enregistrements ASMR Artlist (Premium ASMR, La Burbuja) adoucis (passe-bas, attaque lente) + souffle grave
+ nappe ambient chaude, spatialisation stéréo, loudnorm -16 LUFS. Aucun son aigu / sec.
usage: python3 -I audio_asmr.py <work_dir (timing.json)> <dossier asmr> <out.wav>"""
import sys, json, subprocess, wave, numpy as np
from scipy import signal
SR = 44100; WD, AS, OUT = sys.argv[1:4]
T = json.load(open(f"{WD}/timing.json")); TOTAL = T["total"]; NS = int(TOTAL * SR)
def dec(p, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss else []) + (["-t", str(t)] if t else []) + ["-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
def filt(x, kind, f, o=4): return signal.sosfilt(signal.butter(o, f, kind, fs=SR, output="sos"), x, axis=0)
# ---- textures : fenêtres les plus « soyeuses » (énergie soutenue, peu de crêtes) des enregistrements pro, passe-bande 120 Hz-2,6 kHz
def windows(name, n, L=1.1):
    x = filt(filt(dec(f"{AS}/{name}.aac"), "lp", 2600), "hp", 120, 2); m = np.abs(x).mean(1); w = int(L * SR); hop = int(.25 * SR); c = []
    for i in range(int(.3 * SR), len(m) - w, hop):
        seg = m[i:i + w]; c.append((seg.mean() / (seg.max() + 1e-9) * (seg.mean() > np.percentile(m, 55)), i))
    c.sort(reverse=True); out = []
    for s, i in c:
        if all(abs(i - j) > 1.2 * w for j in out): out.append(i)
        if len(out) == n: break
    return [x[i:i + w] for i in out]
TEX = windows("film_squeeze", 4) + windows("sponge", 2, .9)
def shape(x):
    n = len(x); t = np.arange(n) / SR; env = np.minimum(1, t / .045) ** 2 * np.exp(-t / .5) * np.minimum(1, (n - np.arange(n)) / (.25 * SR))
    x = x * env[:, None]; return x / (np.abs(x).max() + 1e-9)
TEX = [shape(x) for x in TEX]
def thump(f0=88, f1=52, d=.55):
    t = np.arange(int(d * SR)) / SR; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t / .09)) / SR
    return np.sin(ph) * np.minimum(1, t / .02) * np.exp(-t / .16)
TH = thump()
mix = np.zeros((NS, 2))
def put(x, t, g, pan=0.):
    i = int(t * SR); x = x if x.ndim == 2 else np.stack([x, x], 1); j = min(NS, i + len(x))
    if i < 0 or j <= i: return
    L, R = np.sqrt((1 - pan) / 2) * 1.414, np.sqrt((1 + pan) / 2) * 1.414
    mix[i:j, 0] += x[:j - i, 0] * g * L; mix[i:j, 1] += x[:j - i, 1] * g * R
# ---- nappe ambient (grave, chaude), fondu long
mu = dec(f"{AS}/falling.aac", 101.6, TOTAL + 2)[:NS]; mu = np.pad(mu, ((0, NS - len(mu)), (0, 0)))
mu = filt(mu, "lp", 3500, 2); mu /= (np.abs(mu).max() + 1e-9)
fade = np.minimum(1, np.arange(NS) / (1.6 * SR)) * np.minimum(1, (NS - np.arange(NS)) / (1.8 * SR)); mix += mu * fade[:, None] * .75
# ---- pressions sur la mousse : texture douce + souffle grave, panoramique alterné
k = 0
for e in T["events"]:
    if e["kind"] == "sfx" and e["name"] == "squish":
        pan = (-.35, .35, -.15, .2)[k % 4]; put(TEX[k % len(TEX)], e["t"] - .05, .55, pan); put(TH, e["t"] - .02, .34, pan * .5); k += 1
def wavout(x, path):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
mix = filt(mix, "lp", 9000, 2) * 0.7; wavout(mix, f"{WD}/pre.wav")
TG = "I=-16:TP=-2:LRA=7"
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{WD}/pre.wav", "-af", f"loudnorm={TG}:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
af = f"loudnorm={TG}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=44100"
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", f"{WD}/pre.wav", "-af", af, "-ar", "44100", OUT], check=True)
print("audio ok", OUT, k, "pressions")
