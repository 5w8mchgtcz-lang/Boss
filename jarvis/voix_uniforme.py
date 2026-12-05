#!/usr/bin/env python3
"""Toutes les répliques de Claude avec EXACTEMENT la même voix : même chaîne « V3 » (hauteur, robot, écho) et même volume.
Silences de début/fin coupés, puis chaque réplique ramenée à la même sonie (-18 LUFS, mesurée en deux passes).
usage : python voix_uniforme.py DOSSIER   (lit r1.mp3 .. rN.mp3, écrit L1.wav .. LN.wav)"""
import glob, json, os, re, subprocess, sys

V3 = ("asetrate=44100*1.335,aresample=44100,atempo=0.749,atempo=1.10,highpass=f=200[a];[a]asplit[x][y];[y]tremolo=f=48:d=0.5[m];"
      "[x][m]amix=inputs=2:weights=1 0.5:normalize=0,aecho=0.9:0.5:8:0.22,volume=1.2")
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse"
TARGET = -18.0
TEMPO = {}                                                       # accélération en plus pour une réplique : python voix_uniforme.py DOSSIER 2=1.2


def run(args, **kw): return subprocess.run(["ffmpeg", "-hide_banner", "-y"] + args, capture_output=True, text=True, **kw)


def main():
    d = sys.argv[1]
    for a in sys.argv[2:]: k, v = a.split("="); TEMPO[k] = float(v)
    for src in sorted(glob.glob(f"{d}/r*.mp3")):
        n = re.search(r"r(\d+)\.mp3$", src).group(1); tmp, out = f"{d}/_L{n}.wav", f"{d}/L{n}.wav"
        run(["-i", src, "-filter_complex", f"[0:a]{TRIM},{V3}" + (f",atempo={TEMPO[n]}" if n in TEMPO else "") + "[o]", "-map", "[o]", "-ar", "44100", "-ac", "1", tmp], check=True)
        r = run(["-i", tmp, "-af", "loudnorm=I=-18:TP=-2:LRA=11:print_format=json", "-f", "null", "-"]).stderr
        m = json.loads(r[r.rindex("{"):r.rindex("}") + 1]); g = TARGET - float(m["input_i"])
        run(["-i", tmp, "-af", f"volume={g:.2f}dB,alimiter=limit=0.89:level=0", "-ar", "44100", "-ac", "2", out], check=True); os.remove(tmp)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout)
        print(f"L{n}  {dur:.2f} s  gain {g:+.1f} dB")


if __name__ == "__main__":
    main()
