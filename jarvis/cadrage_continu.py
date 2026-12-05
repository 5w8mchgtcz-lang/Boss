#!/usr/bin/env python3
"""Zone sûre réseaux sociaux SANS bordure visible : la vidéo est réduite (S) et calée en (OX, OY), puis le cadre est PROLONGÉ avec ses propres bords
(pixels de bord étirés, flou progressif avec la distance) : même couleurs, même lumière que la scène, aucune coupure que l'œil puisse repérer.
usage : python cadrage_continu.py in.mp4 out.mp4 [S=0.93 OX=-30 OY=50]   |   4K : python cadrage_continu.py in.mp4 out.mp4 S OX OY --4k [audio.wav]            |   python cadrage_continu.py in.mp4 planche.jpg --test S OX OY t1 t2 .."""
import subprocess, sys
import cv2, numpy as np

W, H, FPS = 1080, 1920, 30


def setup(S, OX, OY):
    w, h = int(round(W * S)), int(round(H * S))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    din = np.minimum(y - OY, OY + h - 1 - y)
    din = np.minimum(din, OX + w - 1 - x)
    if OX > 0: din = np.minimum(din, x - OX)                              # un bord gauche hors cadre n'est pas un bord
    dx = np.maximum(np.maximum(OX - x, 0) if OX > 0 else 0 * x, x - (OX + w - 1)); dy = np.maximum(np.maximum(OY - y, 0), y - (OY + h - 1))
    dout = np.hypot(dx, dy); D = np.where(din >= 0, -din, dout)
    sm = lambda a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((D - a) / (b - a), 0, 1))[..., None]
    return w, h, sm(-26, 34), sm(10, 220)


def frame(vs, OX, OY, w, h, W1, W2):
    src = vs[:, -OX:] if OX < 0 else vs
    left = max(OX, 0); right = W - (left + src.shape[1]); top = OY; bottom = H - OY - h
    P = cv2.copyMakeBorder(src, top, bottom, left, right, cv2.BORDER_REPLICATE)
    B1 = cv2.GaussianBlur(P, (0, 0), 9)
    sm = cv2.resize(P, (W // 4, H // 4), interpolation=cv2.INTER_AREA); B2 = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 9), (W, H), interpolation=cv2.INTER_CUBIC)
    o = P.astype(np.float32) * (1 - W1) + B1.astype(np.float32) * W1
    o = o * (1 - W2) + B2.astype(np.float32) * W2
    return np.clip(o, 0, 255).astype(np.uint8)


def layers(vs, OX, OY, w, h):
    src = vs[:, -OX:] if OX < 0 else vs
    left = max(OX, 0); right = W - (left + src.shape[1]); top = OY; bottom = H - OY - h
    P = cv2.copyMakeBorder(src, top, bottom, left, right, cv2.BORDER_REPLICATE)
    B1 = cv2.GaussianBlur(P, (0, 0), 5)
    sm = cv2.resize(P, (W // 4, H // 4), interpolation=cv2.INTER_AREA); B2 = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 6), (W, H), interpolation=cv2.INTER_CUBIC)
    return B1, B2


def sharpen(img, a1=0.9, s1=1.7, a2=0.45, s2=0.8):
    """netteté en deux échelles (détails fins + contours) ; les sources font 720p, on leur redonne du mordant avant la recompression d'Instagram."""
    f = img.astype(np.float32)
    g1 = cv2.GaussianBlur(f, (0, 0), s1); g2 = cv2.GaussianBlur(f, (0, 0), s2)
    return np.clip(f + a1 * (f - g1) + a2 * (f - g2), 0, 255).astype(np.uint8)


def main4k():
    """sortie 2160x3840 : l'image reste nette (Lanczos depuis la source) ; seules les bandes prolongées (floues par nature) viennent du calcul en 1080p."""
    i = sys.argv.index("--4k"); src, out = sys.argv[1:3]; S, OX, OY = float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); aud = sys.argv[i + 1] if len(sys.argv) > i + 1 else None
    w, h, W1, W2 = setup(S, OX, OY); K = 2; W4, H4 = W * K, H * K
    W1u = cv2.resize(W1[..., 0], (W4, H4), interpolation=cv2.INTER_LINEAR)[..., None]; W2u = cv2.resize(W2[..., 0], (W4, H4), interpolation=cv2.INTER_LINEAR)[..., None]
    m = 36; T1 = min(H4, K * (OY + m)); B0 = max(0, K * (OY + h - m)); R0 = max(0, K * (OX + w - m))
    ins = ["-i", "-", "-i", aud or src]
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W4}x{H4}", "-r", str(FPS)] + ins +
                           ["-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "13", "-maxrate", "45M", "-bufsize", "90M", "-preset", "medium", "-profile:v", "high", "-level", "5.1",
                            "-pix_fmt", "yuv420p", "-tag:v", "avc1", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = 0
    while True:
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        small = cv2.resize(fr, (w, h), interpolation=cv2.INTER_AREA); B1, B2 = layers(small, OX, OY, w, h)
        big = sharpen(cv2.resize(fr, (w * K, h * K), interpolation=cv2.INTER_LANCZOS4))
        srcb = big[:, -OX * K:] if OX < 0 else big; left = max(OX, 0) * K
        P4 = cv2.copyMakeBorder(srcb, OY * K, H4 - OY * K - h * K, left, W4 - (left + srcb.shape[1]), cv2.BORDER_REPLICATE)
        B1u = cv2.resize(B1, (W4, H4), interpolation=cv2.INTER_CUBIC); B2u = cv2.resize(B2, (W4, H4), interpolation=cv2.INTER_CUBIC)
        for ys, xs in ((slice(0, T1), slice(0, W4)), (slice(B0, H4), slice(0, W4)), (slice(T1, B0), slice(R0, W4))):
            p = P4[ys, xs].astype(np.float32); w1 = W1u[ys, xs]; w2 = W2u[ys, xs]
            o = p * (1 - w1) + B1u[ys, xs].astype(np.float32) * w1; o = o * (1 - w2) + B2u[ys, xs].astype(np.float32) * w2
            P4[ys, xs] = np.clip(o, 0, 255).astype(np.uint8)
        enc.stdin.write(P4.tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print("images", n)


def main():
    if "--4k" in sys.argv: return main4k()
    src, out = sys.argv[1:3]
    if "--test" in sys.argv:
        i = sys.argv.index("--test"); S, OX, OY = float(sys.argv[i + 1]), int(sys.argv[i + 2]), int(sys.argv[i + 3]); ts = [float(v) for v in sys.argv[i + 4:]]
        w, h, W1, W2 = setup(S, OX, OY); tiles = []
        for t in ts:
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
            fr = np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3); tiles.append(frame(cv2.resize(fr, (w, h), interpolation=cv2.INTER_AREA), OX, OY, w, h, W1, W2))
        cv2.imwrite(out, cv2.resize(np.hstack(tiles), None, fx=0.45, fy=0.45, interpolation=cv2.INTER_AREA)); return
    S = float(sys.argv[3]) if len(sys.argv) > 3 else 0.93; OX = int(sys.argv[4]) if len(sys.argv) > 4 else -30; OY = int(sys.argv[5]) if len(sys.argv) > 5 else 50
    w, h, W1, W2 = setup(S, OX, OY)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?",
                            "-c:v", "libx264", "-crf", "20", "-maxrate", "5M", "-bufsize", "10M", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p",
                            "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = 0
    while True:
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        fr = np.frombuffer(b, np.uint8).reshape(H, W, 3); enc.stdin.write(frame(cv2.resize(fr, (w, h), interpolation=cv2.INTER_AREA), OX, OY, w, h, W1, W2).tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print("images", n)


if __name__ == "__main__":
    main()
