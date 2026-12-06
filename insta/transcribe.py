"""Transcription mot à mot d'un rush (faster-whisper, français) pour reel4k.py.

usage : python3 transcribe.py RUSH.mp4 DOSSIER_SORTIE [--model medium|large-v3] [--prompt "frère, meuf, ..."]
  -> DOSSIER/words.json : [[mot, début, fin], ...] (temps du rush), lu par reel4k.py
  -> DOSSIER/words.txt  : lecture humaine pour écrire le plan : indice, temps, mot ; les silences ≥ 0,25 s
                          sont marqués « ---- » : ce sont les points de coupe possibles (a/b des plans).
"""
import argparse, json, os, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--model", default="medium")
ap.add_argument("--prompt", default=None, help="vocabulaire attendu (argot, noms) : aide whisper sur la parole rapide")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
wav = os.path.join(args.out, "voix16k.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.src, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)

import numpy as np, soundfile as sf
from faster_whisper import WhisperModel
m = WhisperModel(args.model, device="cpu", compute_type="int8")
aud, _ = sf.read(wav, dtype="float32")
segs, _ = m.transcribe(aud, language="fr", word_timestamps=True, vad_filter=False, beam_size=5, initial_prompt=args.prompt)
W = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in s.words]
json.dump(W, open(os.path.join(args.out, "words.json"), "w"), ensure_ascii=False)

with open(os.path.join(args.out, "words.txt"), "w") as f:
    for i, (w, a, b) in enumerate(W):
        if i and a - W[i - 1][2] >= 0.25: f.write(f"      ---- silence {a - W[i - 1][2]:.2f} s ({W[i - 1][2]:.2f} -> {a:.2f})\n")
        f.write(f"{i:4d}  {a:7.2f} {b:7.2f}  {w}\n")
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", args.src], capture_output=True, text=True).stdout)
print(f"{len(W)} mots, rush {dur:.1f} s -> {args.out}/words.json, words.txt")
