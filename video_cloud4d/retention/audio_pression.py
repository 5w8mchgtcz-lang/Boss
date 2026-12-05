"""Vidéo B v4 : l'eau n'est (presque) pas audible, le son monte UNIQUEMENT pendant qu'on presse la semelle et redescend au relâchement.
Fenêtres de pression lues dans timing.json (events kind="press": t = début, tp = pic, te = relâché). Gouttes douces au pic.
usage: python3 -I audio_pression.py <work_dir (timing.json)> <dossier asmr> <out.wav>"""
import sys, json, re, subprocess, wave, numpy as np
from scipy import signal
SR = 44100; WD, AS, OUT = sys.argv[1:4]
T = json.load(open(f"{WD}/timing.json")); TOTAL = T["total"]; NS = int(TOTAL * SR); tt = np.arange(NS) / SR
def dec(p, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss else []) + (["-t", str(t)] if t else []) + ["-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
def filt(x, kind, f, o=3): return signal.sosfilt(signal.butter(o, f, kind, fs=SR, output="sos"), x, axis=0)
def smooth(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
P = [e for e in T["events"] if e["kind"] == "press"]
env = np.zeros(NS)
for e in P:                                             # montée douce jusqu'au pic, descente douce au relâchement
    up = smooth((tt - e["t"]) / (e["tp"] - e["t"])); dn = 1 - smooth((tt - e["tp"] - .12) / (e["te"] - e["tp"] - .12)); env = np.maximum(env, np.where(tt < e["tp"], up, dn))
env = .035 + .965 * env                                 # presque silence entre deux pressions (-29 dB)
sp = dec(f"{AS}/spring.aac", 9.0, TOTAL + 3)[:NS]; sp = np.pad(sp, ((0, NS - len(sp)), (0, 0)))
sp = filt(filt(sp, "lp", 5000, 3), "hp", 170, 2); sp /= (np.abs(sp).max() + 1e-9)
mix = sp * env[:, None] * .75
dr = dec(f"{AS}/drip.aac")[: int(.3 * SR)]; dr = filt(dr, "lp", 4200, 2); dr /= (np.abs(dr).max() + 1e-9)
def pitch(x, r): return np.stack([np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
def put(x, t, g, pan=0.):
    i = int(t * SR); j = min(NS, i + len(x))
    if i < 0 or j <= i: return
    L, R = np.sqrt((1 - pan) / 2) * 1.414, np.sqrt((1 + pan) / 2) * 1.414
    mix[i:j, 0] += x[:j - i, 0] * g * L; mix[i:j, 1] += x[:j - i, 1] * g * R
for k, e in enumerate(P):
    pan = (-.3, .3, -.15, .25)[k % 4]
    put(pitch(dr, (1.0, .9, 1.12, .85)[k % 4]), e["tp"] - .05, .5, pan); put(pitch(dr, (.9, 1.1, .8, 1.0)[k % 4]), e["tp"] + .35, .25, -pan)
fade = np.minimum(1, tt / .3) * np.minimum(1, (TOTAL - tt) / .8); mix *= fade[:, None]
pk = np.abs(mix).max(); mix = mix / pk * .6                                     # crête à -4,4 dBFS, la dynamique (calme -> pic) est conservée
def wavout(x, path):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
wavout(mix, f"{WD}/pre_p.wav")
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{WD}/pre_p.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
M = max(float(m) for m in re.findall(r"M:\s*(-?\d+\.\d+)", r)); g = 10 ** ((-15 - M) / 20)       # pic de loudness momentané à -15 LUFS
mix = np.clip(mix * g, -.94, .94); wavout(mix, OUT)
print("audio ok", OUT, "pics:", [(e['t'], e['tp'], e['te']) for e in P], "M max avant gain", M, "gain dB %.1f" % (20 * np.log10(g)))
