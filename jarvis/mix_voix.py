#!/usr/bin/env python3
"""Mixe les répliques de la petite fille (L1..L6.mp3) avec le son d'origine du plan ; le son d'origine baisse quand elle parle (ducking).
usage : python mix_voix.py clip.mov sortie.wav L:t [L:t ...]   ex : clip1.mov a1.wav L1.mp3:5.0 L2.mp3:15.4 L3.mp3:31.2"""
import subprocess, sys
clip, out, items = sys.argv[1], sys.argv[2], sys.argv[3:]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip], capture_output=True, text=True).stdout)
inputs = ["-i", clip]; parts = []; labels = []
for k, it in enumerate(items):
    f, t = it.rsplit(":", 1); inputs += ["-i", f]; ms = int(float(t) * 1000)
    parts.append(f"[{k + 1}:a]adelay={ms}|{ms},apad=whole_dur={dur}[v{k}]"); labels.append(f"[v{k}]")
fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(items)}:normalize=0,atrim=0:{dur},asplit[voice][vsc];[0:a]aresample=44100[o];[o][vsc]sidechaincompress=threshold=0.02:ratio=5:attack=20:release=300[duck];[duck][voice]amix=inputs=2:normalize=0,alimiter=limit=0.95[m]"
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", fc, "-map", "[m]", "-t", str(dur), out], check=True)
print("ok", out)
