#!/usr/bin/env python3
"""Voix de Lucas plus forte mais NATURELLE (pas robotique) : aucun RNNoise, aucun écho, aucun filtre en peigne.
Débruitage très léger (afftdn), coupe des graves de la rue, un peu moins de rondeur dans le bas-médium, un peu de présence,
compression douce (2:1, attaque lente pour garder les attaques des mots), puis remontée à -16 LUFS.
usage : python voix_naturelle.py brut.wav sortie.wav [son_en_plus.wav]"""
import json, os, subprocess, sys

src, out = sys.argv[1:3]; extra = sys.argv[3] if len(sys.argv) > 3 else None
CHAIN = ("aresample=48000,highpass=f=75,afftdn=nr=7:nf=-48:nt=w:om=o,"
         "equalizer=f=250:width_type=o:width=1.4:g=-1.8,equalizer=f=3500:width_type=o:width=1.5:g=2.0,highshelf=f=8500:g=1.2,"
         "acompressor=threshold=-26dB:ratio=2:attack=18:release=220:makeup=3dB:knee=6,aresample=44100")
VOICE_LUFS = -16.0
tmp = out + ".tmp.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", CHAIN, "-ac", "2", tmp], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
g = VOICE_LUFS - float(json.loads(r[r.rindex("{"):r.rindex("}") + 1])["input_i"])
v = f"[0:a]volume={g:.2f}dB,alimiter=limit=0.89:attack=5:release=100:level=0[v]"
if extra: fc = f"{v};[1:a]aresample=44100[s];[v][s]amix=inputs=2:normalize=0:duration=first[o]"; ins = ["-i", tmp, "-i", extra]
else: fc = v.replace("[v]", "[o]"); ins = ["-i", tmp]
subprocess.run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc, "-map", "[o]", "-ac", "2", out], check=True); os.remove(tmp)
print("gain", round(g, 1), "ok", out)
