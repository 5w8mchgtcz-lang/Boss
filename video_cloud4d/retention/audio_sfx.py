"""Bande-son sans voix : musique + bruitages (squish calés sur le mouvement, tic-tac, battements, whoosh/impact), loudnorm -14 LUFS.
usage: python3 -I audio_sfx.py <work_dir (timing.json)> <dossier sons> <out.wav>"""
import sys, json, subprocess, wave, numpy as np
from scipy import signal
SR = 44100; WD, ART, OUT = sys.argv[1:4]
T = json.load(open(f"{WD}/timing.json")); TOTAL = T["total"]; NS = int(TOTAL * SR); A = T["audio"]
def dec(path, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t else []) + ["-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()
def load(n, maxd=None):
    x = dec(f"{ART}/{n}.aac")
    if maxd: x = x[: int(maxd * SR)]; k = int(.08 * SR); x[-k:] *= np.linspace(1, 0, k)
    return x / (np.abs(x).max() + 1e-9)
SFX = dict(squish=load("squish", 1.3), tick=load("tick"), heart=load("heart"), whoosh=load("whoosh_84208"), soft=load("whoosh_29878", 1.2),
           impact=load("impact_28160", 1.8), pop=load("pop_64991"), glitch=load("glitch_131294", .6))
mix = np.zeros(NS)
m = dec(f"{ART}/{A['music']['file']}.aac", A["music"]["start"], TOTAL + 1)[:NS]; mm = np.zeros(NS); mm[:len(m)] = m; mm /= (np.abs(mm).max() + 1e-9)
fade = np.minimum(1, np.arange(NS) / (.4 * SR)) * np.minimum(1, (NS - np.arange(NS)) / (1.0 * SR)); mix += mm * fade * A["music"]["gain"]
def put(x, t, g, align="peak"):
    sm = np.convolve(np.abs(x), np.ones(int(.02 * SR)) / int(.02 * SR), "same"); off = int(np.argmax(sm)) if align == "peak" else 0
    i = int(t * SR) - off
    if i < 0: x = x[-i:]; i = 0
    j = min(NS, i + len(x))
    if j > i: mix[i:j] += x[:j - i] * g
for e in T["events"]:
    t, k = e["t"], e["kind"]
    if k == "sfx":
        if e.get("loop"):
            n = int(e["loop"] / (len(SFX[e["name"]]) / SR)) + 1; x = np.tile(SFX[e["name"]], n)[: int(e["loop"] * SR)]; put(x, t, e["g"], "start")
        else: put(SFX[e["name"]], t, e["g"], "start" if e["name"] != "squish" else "peak")
    elif k == "full": put(SFX["whoosh"], t - .03, .5); put(SFX["impact"], t, .6); put(SFX["glitch"], t + .02, .15, "start")
    elif k == "cta": put(SFX["whoosh"], t, .35); put(SFX["pop"], t + .05, .5, "start")
full_t = [e["t"] for e in T["events"] if e["kind"] == "full"]
if A.get("cutsfx", True):
    for i, c in enumerate(T["cuts"]):
        if i % 2 == 0 and all(abs(c - f) > .4 for f in full_t): put(SFX["soft"], c, .16)
def wavout(x, path):
    st = np.stack([np.clip(x, -1, 1)] * 2, 1); pcm = (st * 32767).astype("<i2")
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
wavout(mix * 0.7, f"{WD}/pre.wav")
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{WD}/pre.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=44100")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", f"{WD}/pre.wav", "-af", af, "-ar", "44100", OUT], check=True)
print("audio ok", OUT)
