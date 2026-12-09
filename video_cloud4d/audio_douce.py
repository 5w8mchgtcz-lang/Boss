"""Cloud 4D – étape 3 : bande-son (d'après video_v9/audio.py).
Voix resserrée nettoyée + funk Artlist avec ducking + bruitages réalistes calés sur les mots clés et les coupes,
loudnorm -14 LUFS / -1,5 dBTP.
usage: python3 -I audio.py <work_dir (voice.wav + timing.json)> <dossier sons> <out.wav>"""
import sys, json, subprocess, wave, numpy as np
from scipy import signal
SR = 44100
WD, ART, OUT = sys.argv[1:4]
T = json.load(open(f"{WD}/timing.json")); TOTAL = T["total"]; NS = int(TOTAL * SR)
def dec(path, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t else []) + ["-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "lp", fs=SR, output="sos"), x)
# ---------- voix
v = dec(f"{WD}/voice.wav"); voice = np.zeros(NS); voice[:min(NS, len(v))] = v[:NS]
voice = signal.sosfilt(signal.butter(2, 90, "hp", fs=SR, output="sos"), voice)
env = np.sqrt(lp(voice ** 2, 12, 1) + 1e-9); gain = np.clip((0.12 / (env + 1e-6)) ** 0.45, 0.6, 3.0)
voice = np.tanh(voice * gain * 1.1) * 0.9
voice = voice + 0.10 * signal.sosfilt(signal.butter(2, [2500, 5000], "bp", fs=SR, output="sos"), voice)
# ---------- sons
def load(name, maxd=None):
    x = dec(f"{ART}/{name}.aac")
    if maxd: x = x[: int(maxd * SR)]; k = int(.1 * SR); x[-k:] *= np.linspace(1, 0, k)
    return x / (np.abs(x).max() + 1e-9)
SFX = dict(whoosh=load("whoosh_84208"), soft=load("whoosh_29878", 1.2), impact=load("impact_28160", 1.8), pop=load("pop_64991"),
           snip=load("scissors_110874", 1.4), paper=load("paper_63455"), glitch=load("glitch_131294", .6), d1=load("goutte1"), d2=load("goutte2"), d3=load("goutte3"))
def pitch(x, r): return np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x)
music = np.zeros(NS); m = dec(f"{ART}/douce.aac", 136.0, TOTAL + 1); m = m[:NS]; music[:len(m)] = m
music /= (np.abs(music).max() + 1e-9)
venv = np.sqrt(np.convolve(voice ** 2, np.ones(int(.06 * SR)) / int(.06 * SR), "same"))
duck = lp(1 - 0.6 * np.clip(venv / 0.08, 0, 1), 6, 1)
fade = np.minimum(1, np.arange(NS) / (.15 * SR)) * np.minimum(1, (NS - np.arange(NS)) / (.8 * SR))
mix = voice + music * duck * fade * float(__import__('os').environ.get('MUSIC', '0.42'))   # MUSIC=0 : sans musique
def put(x, t, g, align="peak"):
    sm = np.convolve(np.abs(x), np.ones(int(.02 * SR)) / int(.02 * SR), "same")
    off = int(np.argmax(sm)) if align == "peak" else 0
    i = int(t * SR) - off
    if i < 0: x = x[-i:]; i = 0
    j = min(NS, i + len(x))
    if j > i: mix[i:j] += x[:j - i] * g
full_t = [e["t"] for e in T["events"] if e["kind"] == "full"]
for e in T["events"]:
    t, k = e["t"], e["kind"]
    if k == "full": put(pitch(SFX["d1"], .9), t - .02, .42, "start")
    elif k == "check": put(pitch(SFX["d3"], 1.0 + .1 * e["n"]), t, .38, "start")
    elif k == "cta": put(SFX["d2"], t, .45, "start")
    elif k == "snip": put(SFX["snip"], t + .1, .12, "start")
    elif k == "paper": pass
drops = [SFX["d1"], SFX["d2"], SFX["d3"]]; rates = [1.0, .88, 1.12, .95]
for i, c in enumerate(T["cuts"]):                                  # une goutte d'eau douce à chaque changement de plan
    if all(abs(c - f) > .6 for f in full_t): put(pitch(drops[i % 3], rates[i % 4]), c + .05, .26, "start")
def wavout(x, path):
    st = np.stack([np.clip(x, -1, 1)] * 2, 1); pcm = (st * 32767).astype("<i2")
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
wavout(mix * 0.7, f"{WD}/pre.wav")
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{WD}/pre.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
      f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=44100")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", f"{WD}/pre.wav", "-af", af, "-ar", "44100", OUT], check=True)
print("audio ok", OUT, "pre-norm I =", j["input_i"])
