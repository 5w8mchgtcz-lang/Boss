"""Cloud 4D – étape 1 : voix resserrée (silences coupés) + timing des mots, sous-titres, plans et événements.
usage: python3 -I timing.py <voix.mp3> <words.json (faster-whisper)> <out_dir>
Sortie : <out_dir>/voice.wav (voix resserrée, 44,1 kHz mono) et <out_dir>/timing.json"""
import sys, json, re, difflib, unicodedata, subprocess, numpy as np
SR = 44100
VO, WJ, OUT = sys.argv[1:4]
SCRIPT = ("Toi, après dix heures debout… et moi. On passe nos journées debout sur un bout de carton. "
          "Zéro amorti au talon, zéro soutien de la voûte. Normal qu'on ait les pieds en feu le soir. "
          "J'en ai testé plein. Celle-là, c'est littéralement marcher sur un nuage. "
          "Mousse à mémoire de forme, des alvéoles qui amortissent chaque pas. "
          "Et le dessus respire : fini le pied qui chauffe. Tu les découpes à ta pointure, du 35 au 46. "
          "Je les glisse dans mes baskets, et je marche toute la journée sans y penser. "
          "J'en ai repris trois paires. 10 euros 97 la paire, livraison offerte. Le lien est juste en dessous.")
ST = SCRIPT.split()
# ---------- 1. voix : couper les silences > 0,22 s (on garde 0,10 s)
v = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", VO, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                                 capture_output=True).stdout, np.float32).copy()
hop = int(.01 * SR); rms = np.sqrt(np.convolve(v ** 2, np.ones(hop * 3) / (hop * 3), "same"))[::hop]
thr = max(.012, np.percentile(rms, 30) * 1.6); quiet = rms < thr
keep = []; i = 0; n = len(quiet); MAXS, KEEPS = .22, .10
while i < n:
    if quiet[i]:
        j = i
        while j < n and quiet[j]: j += 1
        dur = (j - i) * .01
        if dur > MAXS and i > 0 and j < n:            # silence interne trop long : on garde 0,05 s de chaque côté
            keep.append(("cut", i * .01 + KEEPS / 2, j * .01 - KEEPS / 2))
        i = j
    else: i += 1
segs = []; t = 0.0                                     # segments gardés (src0, src1, dst0)
for _, a, b in keep:
    if a > t: segs.append((t, a))
    t = b
segs.append((t, len(v) / SR))
pre = 0.25                                             # on retire aussi le blanc du tout début
segs[0] = (max(segs[0][0], np.argmax(rms > thr) * .01 - .05), segs[0][1])
mapping = []; d = 0.0
for a, b in segs: mapping.append((a, b, d)); d += b - a
TOTAL_V = d
def M(ts):
    for a, b, d0 in mapping:
        if ts < a: return d0
        if ts <= b: return d0 + ts - a
    return TOTAL_V
out = []; f = int(.006 * SR)
for a, b in segs:
    x = v[int(a * SR): int(b * SR)].copy()
    if len(x) > 2 * f: x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    out.append(x)
voice = np.concatenate(out)
import wave
with wave.open(f"{OUT}/voice.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(voice, -1, 1) * 32767).astype("<i2").tobytes())
# ---------- 2. alignement texte corrigé <-> mots whisper
def norm(s):
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)
W = json.load(open(WJ)); wt = []
for w in W:
    for p in w["w"].split(): wt.append((norm(p), M(w["s"]), M(w["e"])))
sm = difflib.SequenceMatcher(None, [norm(x) for x in ST], [x[0] for x in wt], autojunk=False)
T = [None] * len(ST)
for a, b, k in sm.get_matching_blocks():
    for q in range(k): T[a + q] = [wt[b + q][1], wt[b + q][2]]
known = [i for i, x in enumerate(T) if x]
for i in range(len(T)):
    if T[i] is None:
        p = max([k for k in known if k < i], default=None); q = min([k for k in known if k > i], default=None)
        s0 = T[p][1] if p is not None else 0; e0 = T[q][0] if q is not None else s0 + .35
        T[i] = [s0, max(e0, s0 + .1)]
def idx(word, occ=1):
    c = 0
    for i, w in enumerate(ST):
        if w == word:
            c += 1
            if c == occ: return i
    raise KeyError(word)
def at(word, occ=1): return T[idx(word, occ)][0]
TOTAL = TOTAL_V + 1.2                                   # petite queue pour le CTA
# ---------- 3. sous-titres : 1 à 4 mots, une ligne, majuscules
chunks = []; cur = []
for i, w in enumerate(ST):
    L = sum(len(ST[j]) + 1 for j in cur)
    if cur and (L + len(w) > 19 or len(cur) == 4): chunks.append(cur); cur = []
    cur.append(i)
    if re.search(r"[.,:…]$", w): chunks.append(cur); cur = []
if cur: chunks.append(cur)
CH = []
for k, c in enumerate(chunks):
    words = [ST[i].rstrip(".,:…").upper() for i in c if ST[i] != "…"]
    words = [w for w in words if w]
    if not words: continue
    t0 = max(0, T[c[0]][0] - .04); t1 = T[chunks[k + 1][0]][0] - .04 if k + 1 < len(chunks) else T[c[-1]][1] + .5
    CH.append(dict(t0=round(t0, 3), t1=round(t1, 3), words=words))
# ---------- 4. plans (clip, point d'entrée) calés sur les mots ; aucun plan > ~2 s
H = "hf/"; MU = "mu/"
P = [  # (début = mot, clip, entrée en s, zoom de départ, zoom de fin)
    (0.0, MU + "S1_debout", 0.2, 1.00, 1.12),
    (("moi.",), H + "s_hook", 0.3, 1.15, 1.00),
    (("journées",), MU + "S1_debout", 1.8, 1.20, 1.08),
    (("sur",), MU + "G1_plie", 0.0, 1.00, 1.10),
    (("Zéro",), MU + "G2_talon", 0.0, 1.00, 1.12),
    (("zéro",), MU + "G2_talon", 2.0, 1.25, 1.15),
    (("Normal",), MU + "S2_massage", 0.0, 1.00, 1.10),
    (("pieds",), MU + "S2_massage", 2.0, 1.20, 1.10),
    (("J'en",), H + "g_pair", 0.0, 1.00, 1.10),
    (("littéralement",), MU + "S3_nuage", 0.0, 1.00, 1.08),
    (("Mousse",), MU + "G3_mousse", 0.0, 1.00, 1.12),
    (("des",), H + "s_hook", 1.6, 1.10, 1.00),
    (("chaque",), MU + "G3_mousse", 2.2, 1.25, 1.10),
    (("Et",), MU + "G4_maille", 0.0, 1.00, 1.12),
    (("fini",), MU + "G4_maille", 2.0, 1.20, 1.10),
    (("Tu",), MU + "S4_ciseaux", 0.0, 1.00, 1.10),
    (("du",), MU + "S4_ciseaux", 2.0, 1.15, 1.05),
    (("Je",), H + "s_insert", 0.0, 1.00, 1.10),
    (("et", 2), MU + "S6_marche_travail", 0.0, 1.00, 1.06),
    (("sans",), MU + "S5_marche_ville", 0.0, 1.00, 1.06),
    (("J'en", 2), MU + "G5_lot3", 1.5, 1.10, 1.00),
    (("10",), MU + "S5_marche_ville", 2.0, 1.10, 1.00),
    (("livraison",), H + "g_shoe", 0.8, 1.00, 1.10),
    (("Le",), MU + "S3_nuage", 2.0, 1.10, 1.00),
]
starts = [0.0 if isinstance(p[0], float) else max(0.0, at(*p[0]) - .06) for p in P]
SH = []
for k, p in enumerate(P):
    a = starts[k]; b = starts[k + 1] if k + 1 < len(P) else TOTAL
    SH.append(dict(t0=round(a, 3), t1=round(b, 3), clip=p[1], cin=p[2], z0=p[3], z1=p[4]))
# ---------- 5. événements sur mots clés
EV = []
def add(kind, t, **kw): EV.append(dict(kind=kind, t=round(t, 3), **kw))
add("full", at("carton."), dur=min(1.0, at("Zéro") - at("carton.") - .02), text="UN BOUT|DE CARTON", sub="")
add("full", at("nuage."), dur=min(1.0, at("Mousse") - at("nuage.") - .02), text="UN NUAGE", sub="")
add("check", at("Mousse"), label="MÉMOIRE DE FORME", n=0)
add("check", at("respire"), label="RESPIRANT", n=1)
add("check", at("35"), label="DU 35 AU 46", n=2)
add("check", at("livraison"), label="LIVRAISON OFFERTE", n=3)
add("cta", at("Le", 1) - .1)
add("zoompunch", at("Zéro")); add("zoompunch", at("feu"))
add("snip", at("découpes")); add("paper", at("bout") + .05)
cuts = sorted(set(s["t0"] for s in SH[1:]))
json.dump(dict(fps=30, total=round(TOTAL, 3), voice_total=round(TOTAL_V, 3), chunks=CH, shots=SH, events=EV, cuts=cuts,
               words=[[ST[i], T[i][0], T[i][1]] for i in range(len(ST))]), open(f"{OUT}/timing.json", "w"), ensure_ascii=False, indent=1)
print("voix", round(len(v) / SR, 2), "->", round(TOTAL_V, 2), "s ;", len(SH), "plans ; plan max",
      round(max(s["t1"] - s["t0"] for s in SH), 2), "s")
