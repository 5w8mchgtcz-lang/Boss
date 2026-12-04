#!/usr/bin/env python3
"""« Effet studio » sur la voix de Lucas (son d'origine du plan) : débruitage RNNoise (on garde un peu d'ambiance),
coupe des graves de la rue, voix plus chaude et plus présente, compression, de-esser, puis voix remontée.
usage : python voix_studio.py clip.mov sortie.wav MODELE.rnnn [son_en_plus.wav]"""
import json, os, subprocess, sys

clip, out, model = sys.argv[1:4]; extra = sys.argv[4] if len(sys.argv) > 4 else None
STUDIO = (f"aresample=48000,highpass=f=85,arnndn=m={model}:mix=0.88,"
          "equalizer=f=220:width_type=o:width=1.2:g=-3,equalizer=f=140:width_type=o:width=1:g=1.5,"
          "equalizer=f=3200:width_type=o:width=1.3:g=3.5,highshelf=f=9000:g=3,"
          "acompressor=threshold=-24dB:ratio=3.5:attack=6:release=140:makeup=5dB:knee=4,deesser=i=0.35,"
          "aecho=0.8:0.25:22|37:0.10|0.06,aresample=44100")
VOICE_LUFS = -16.0                                   # sa voix ressort 2 dB au-dessus des répliques de Claude (-18 LUFS)
tmp = out + ".tmp.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-af", STUDIO, "-ac", "2", tmp], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
g = VOICE_LUFS - float(json.loads(r[r.rindex("{"):r.rindex("}") + 1])["input_i"])
v = f"[0:a]volume={g:.2f}dB,alimiter=limit=0.89:attack=3:release=80:level=0[v]"
if extra: fc = f"{v};[1:a]aresample=44100[s];[v][s]amix=inputs=2:normalize=0:duration=first[o]"; ins = ["-i", tmp, "-i", extra]
else: fc = v.replace("[v]", "[o]"); ins = ["-i", tmp]
subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[o]", "-ac", "2", out], check=True); os.remove(tmp)
print("gain", round(g, 1))
print("ok", out)
