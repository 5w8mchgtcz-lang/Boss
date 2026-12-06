"""Contrôle des coupes : chaque plan est découpé comme dans le Reel (voix débruitée, mêmes a/b recalés) puis retranscrit seul.
On compare avec le texte attendu : un mot coupé au début ou à la fin ressort tronqué, absent ou déformé.

usage : python3 qa_cuts.py RUSH.mp4 WORDS.json --plan plans/X.json [--rnn modele.rnnn] [--model medium]
"""
import argparse, difflib, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel4k as R

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("words"); ap.add_argument("--plan", required=True); ap.add_argument("--rnn"); ap.add_argument("--model", default="medium"); ap.add_argument("--raw", action="store_true", help="voix brute (comparer avec le débruitage)")
args = ap.parse_args()
R.probe_size(args.src); R.load_plan(args.plan)
words = R.apply_retime(json.load(open(args.words))); VC = R.voice_clean(args.src); V = R.dec(args.src) if args.raw else VC
if not R.plan_flag("nosnap"): R.snap_cuts(R.voice_detect(args.src, args.rnn), words, len(VC) / R.SR)      # mêmes coupes que le Reel, quelle que soit la voix testée
from faster_whisper import WhisperModel
m = WhisperModel(args.model, device="cpu", compute_type="int8")
norm = lambda t: re.sub(r"[^a-zà-ÿ0-9 ]", "", t.lower().replace("’", "'").replace("'", " ")).split()
bad = 0
for j, s in enumerate(R.SEGS):
    n = int(round((s["b"] - s["a"]) * R.FPS)); i0 = int(round(s["a"] * R.SR)); a = V[i0:i0 + int(n / R.FPS * R.SR)].copy()
    f = int(0.012 * R.SR)
    if not s.get("cont_prev"): a[:f] *= np.linspace(0, 1, f)
    a[-f:] *= np.linspace(1, 0, f)
    pad = np.zeros(int(0.4 * R.SR), np.float32)                      # un peu de silence autour, comme dans le Reel
    y = np.concatenate([pad, a, pad]).astype(np.float32)
    y16 = np.interp(np.arange(0, len(y), 3), np.arange(len(y)), y).astype(np.float32)   # 48 -> 16 kHz
    segs, _ = m.transcribe(y16, language="fr", word_timestamps=False, vad_filter=False, beam_size=5)
    heard = norm(" ".join(x.text for x in segs))
    i_a, i_b = s["w"]; exp = []
    for i in range(i_a, i_b + 1):
        w = R.FIX.get(i, words[i][0])
        if w == "" or (w[:1] in "'-" and exp): exp[-1] = exp[-1] + w if exp else w; continue
        exp.append(w)
    exp = norm(" ".join(exp))
    sm = difflib.SequenceMatcher(None, exp, heard)
    first = bool(heard) and difflib.SequenceMatcher(None, exp[0], heard[0]).ratio() >= 0.75
    last = bool(heard) and difflib.SequenceMatcher(None, exp[-1], heard[-1]).ratio() >= 0.75
    ok = first and last and sm.ratio() >= 0.8; bad += not ok
    print(f"{'OK ' if ok else 'A VOIR'} plan {j:2d} {s['a']:6.2f}-{s['b']:6.2f}  attendu : {' '.join(exp)}\n{'':26s}entendu : {' '.join(heard)}" + ("" if first else "   <- DÉBUT") + ("" if last else "   <- FIN"))
print(f"\n{len(R.SEGS) - bad}/{len(R.SEGS)} plans conformes")
