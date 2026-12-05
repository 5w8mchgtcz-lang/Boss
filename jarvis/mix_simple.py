#!/usr/bin/env python3
"""Ajoute les répliques de Claude SANS jamais baisser la voix de Lucas (aucun ducking) : simple somme à des instants précis.
usage : python mix_simple.py base.wav sortie.wav L.wav:t [L.wav:t ...]"""
import subprocess, sys

base, out, items = sys.argv[1], sys.argv[2], sys.argv[3:]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base], capture_output=True, text=True).stdout)
inputs = ["-i", base]; parts = []; labels = ["[0:a]aresample=44100[b]"][:0]
for k, it in enumerate(items):
    f, t = it.rsplit(":", 1); inputs += ["-i", f]; ms = int(float(t) * 1000)
    parts.append(f"[{k + 1}:a]aresample=44100,adelay={ms}|{ms},apad=whole_dur={dur}[v{k}]")
fc = ";".join(parts) + f";[0:a]aresample=44100[b];[b]" + "".join(f"[v{k}]" for k in range(len(items))) + f"amix=inputs={len(items) + 1}:normalize=0,atrim=0:{dur}[m]"
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", fc, "-map", "[m]", "-t", str(dur), out], check=True)
print("ok", out)
