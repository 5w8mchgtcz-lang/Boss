#!/usr/bin/env python3
"""Natural voice chain (the one used in the final videos).
usage: python3 voice.py out5/raw48.wav out5/voice_nat.wav
Why: RNNoise (pyrnnoise) kills everything >6 kHz (-16 dB) -> 'robotic/muffled'. A stationary spectral gate
(noisereduce, noise profile = quietest 1/40 of 50 ms frames) lowers every band evenly -> natural."""
import sys, wave, subprocess, numpy as np, noisereduce as nr
src, dst = sys.argv[1], sys.argv[2]
def ld(p):
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
a = ld(src); h = 2400; n = len(a) // h
fr = a[:n * h].reshape(n, h); e = np.sqrt((fr ** 2).mean(1)); idx = np.argsort(e)[:max(6, n // 40)]
prof = np.concatenate([fr[i] for i in idx])
y = nr.reduce_noise(y=a, sr=48000, y_noise=prof, stationary=True, prop_decrease=0.9, n_fft=2048, win_length=2048,
                    hop_length=512, time_mask_smooth_ms=60, freq_mask_smooth_hz=400)
tmp = dst + '.nr.wav'
w = wave.open(tmp, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-af',
    'highpass=f=70,equalizer=f=200:t=q:w=1:g=1.2,equalizer=f=3200:t=q:w=1:g=1.8,equalizer=f=9000:t=h:w=0.7:g=2,'
    'acompressor=threshold=-24dB:ratio=2:attack=12:release=200:makeup=1,alimiter=limit=0.89', dst], check=True)
# final loudness is applied at mux time: loudnorm=I=-14:TP=-1.5:LRA=7
