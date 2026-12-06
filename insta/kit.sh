#!/usr/bin/env bash
# Prépare une machine (session cloud neuve) pour monter un Reel @nosleepinboy avec reel4k.py.
# usage : bash insta/kit.sh DOSSIER_DE_TRAVAIL
#   -> installe les paquets Python, pose les polices et le modèle d'agrandissement IA dans DOSSIER.
#   Les sons Artlist (DOSSIER/snd) se récupèrent avec l'outil Artlist : voir insta/METHODE.md, « Sons ».
set -euo pipefail
D="${1:?dossier de travail}"; mkdir -p "$D"/{snd,clips,out,sr}
HERE="$(cd "$(dirname "$0")" && pwd)"

python3 -c "import cv2, PIL, numpy, scipy, soundfile, onnxruntime, faster_whisper, noisereduce" 2>/dev/null || \
  pip install -q opencv-python-headless pillow numpy scipy soundfile onnxruntime faster-whisper noisereduce
command -v ffmpeg >/dev/null || { echo "ffmpeg manquant : apt-get install -y ffmpeg"; exit 1; }

rm -rf "$D/fonts"; cp -r "$HERE/fonts/reel" "$D/fonts"                     # Instrument Serif, Big Shoulders, JetBrains Mono (OFL)

M="$D/sr/realesr-general-x4v3.onnx"                                          # Real-ESRGAN general x4v3 (BSD-3), 5 Mo
R="$D/sr/rnnoise.rnnn"                                                        # RNNoise (somnolent-hogwash) : repère les silences de la voix pour recaler les coupes
[ -s "$R" ] || curl -sSL -m 60 -o "$R" "https://raw.githubusercontent.com/GregorR/rnnoise-models/master/somnolent-hogwash-2018-09-01/sh.rnnn"
[ -s "$M" ] || curl -sSL -m 120 -o "$M" "https://huggingface.co/CoderViking/realesr-general-x4v3-onnx/resolve/main/realesr-general-x4v3.onnx"
T="$D/sr/modnet.onnx"                                                         # MODNet (détourage du sujet, look "pro")
[ -s "$T" ] || curl -sSL -m 120 -o "$T" "https://huggingface.co/Xenova/modnet/resolve/main/onnx/model.onnx"

echo "prêt : $D"
missing=""
for s in whoosh1 whoosh2 whoosh3 boom hit ice cash riser typing pop ping shutter music; do [ -s "$D/snd/$s.aac" ] || missing="$missing $s"; done
[ -z "$missing" ] && echo "sons : complets" || echo "sons à récupérer (METHODE.md, « Sons ») :$missing"
