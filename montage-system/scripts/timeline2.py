#!/usr/bin/env python3
"""New edit decision list: word-accurate cuts (never inside a word), tight pauses, only clear sentences."""
import json, math, os, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out5')
os.makedirs(OUT, exist_ok=True)
FPS = 30
W = json.load(open(os.path.join(HERE, 'words.json')))

# (clip, first_idx, last_idx, mode)  — word indexes from words.json
KEEP = [
    ('a', 22, 43, 'bw'),     # Combien de temps ... sur ce que tu penses ?
    ('a', 45, 78, 'red'),    # T'as envie de te lancer ... lance-toi ... C'est maintenant.
    ('b', 9, 14, 'bw'),      # Demain ça sera pire que hier.
    ('b', 15, 34, 'red'),    # C'est maintenant qu'il faut agir. Maintenant, tout de suite. C'est pas demain...
    ('b', 36, 43, 'bw'),     # Mais si j'avais investi dans le Bitcoin,
    ('b', 45, 54, 'bw'),     # mais si j'avais commencé à utiliser ChatGPT avant.
    ('b', 66, 74, 'red'),
]
# display overrides: index -> text ('' drops the token, merged-with-next handled below)
TXT = {
    'a': {22: 'Pour combien', 23: 'de', 44: '', 45: "T'as", 46: '', 47: 'envie', 54: '', 65: '', 73: '', 21: '',
          55: 'Lance-toi', 56: '', 57: 'sur', 66: 'Lance-toi', 67: '', 74: 'Lance-toi', 75: '', 71: "l'argent", 72: '',
          76: "C'est", 77: '', 78: 'maintenant.', 35: 'engagements,', 59: 'réseaux.'},
    'b': {15: "C'est", 16: '', 18: "qu'il", 19: '', 26: "C'est", 27: '', 30: "c'est", 31: '', 36: 'Mais',
          38: "j'avais", 39: '', 45: 'Mais', 47: "j'avais", 48: '', 52: 'ChatGPT', 53: '', 57: "C'est", 58: '',
          59: "aujourd'hui", 60: '', 61: "qu'il", 62: '', 67: "aujourd'hui,", 68: '', 43: 'Bitcoin,', 54: 'avant.'},
}
PUNCT_ONLY = {'?', '!'}


def load_wav(p):
    w = wave.open(p)
    return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


class Env:
    def __init__(self, clip):
        x = load_wav(os.path.join(HERE, clip, clip + '.wav'))
        h = 80  # 5 ms
        n = len(x) // h
        e = np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))
        self.e = np.convolve(e, np.ones(3) / 3, 'same')
        self.thr = np.percentile(self.e, 95) * 0.15
        self.h = 0.005

    def quiet(self, t0, t1):
        i0, i1 = max(0, int(t0 / self.h)), min(len(self.e), int(t1 / self.h) + 1)
        return self.e[i0:i1] < self.thr

    def silence_before(self, t, lo):
        """middle of the quiet stretch (>=25 ms) closest before t, searching down to lo; None if none"""
        i = int(t / self.h); lo_i = max(0, int(lo / self.h))
        run_end = None
        for k in range(i, lo_i - 1, -1):
            q = self.e[k] < self.thr
            if q and run_end is None: run_end = k
            if (not q) and run_end is not None:
                if (run_end - k) * self.h >= 0.025:
                    return k + 1, run_end
                run_end = None
        if run_end is not None and (run_end - lo_i) * self.h >= 0.025:
            return lo_i, run_end
        return None

    def silence_after(self, t, hi):
        i = int(t / self.h); hi_i = min(len(self.e) - 1, int(hi / self.h))
        run_start = None
        for k in range(i, hi_i + 1):
            q = self.e[k] < self.thr
            if q and run_start is None: run_start = k
            if (not q) and run_start is not None:
                if (k - run_start) * self.h >= 0.025:
                    return run_start, k - 1
                run_start = None
        if run_start is not None and (hi_i - run_start) * self.h >= 0.025:
            return run_start, hi_i
        return None


ENV = {c: Env(c) for c in 'ab'}


def real_words(clip):
    return [(i, w) for i, w in enumerate(W[clip]) if w['w'] not in PUNCT_ONLY]


def build():
    # 1. kept tokens
    toks = []   # dict(clip, idx, text, s, e, mode)
    for clip, a, b, mode in KEEP:
        for i in range(a, b + 1):
            w = W[clip][i]
            if w['w'] in PUNCT_ONLY: continue
            txt = w['w'].strip()
            toks.append(dict(clip=clip, idx=i, text=txt, s=w['s'], e=w['e'], mode=mode, raw=w['w']))
    # 1b. merge apostrophe/hyphen fragments and ChatGPT
    merged = []
    for t in toks:
        p = merged[-1] if merged else None
        if p and p['clip'] == t['clip'] and t['idx'] == p['last'] + 1 and (t['text'][:1] in "'’-" ):
            p['text'] += t['text']; p['e'] = t['e']; p['last'] = t['idx']; p['raw'] += t['raw']
        elif p and p['clip'] == t['clip'] and t['idx'] == p['last'] + 1 and p['text'].lower() == 'chaque' and t['text'] == 'GPT':
            p['text'] = 'ChatGPT'; p['e'] = t['e']; p['last'] = t['idx']
        else:
            t = dict(t); t['last'] = t['idx']; merged.append(t)
    for t in merged:
        t['text'] = t['text'].replace('’', "'")
        if t['text'].lower().startswith('bitcoin'): t['text'] = 'Bitcoin,'
        if t['text'].lower() in ('mais',) : t['text'] = 'Mais'
        if t['text'][:2].lower() == "c'": t['text'] = 'C' + t['text'][1:]
        if t['text'] == 'Lance-toi.': pass
    toks = merged
    # 2. groups: contiguous words of one clip with natural short gaps
    groups = []
    for t in toks:
        g = groups[-1] if groups else None
        if g and g[-1]['clip'] == t['clip'] and t['idx'] > g[-1]['idx'] and t['s'] - g[-1]['e'] < 0.26 and t['mode'] == g[-1]['mode']:
            g.append(t)
        else:
            groups.append([t])
    cuts, off = [], 0
    for g in groups:
        clip = g[0]['clip']
        env = ENV[clip]
        rw = real_words(clip)
        first, last = g[0], g[-1]
        prev_end = max([w['e'] for i, w in rw if i < first['idx']] or [0.0])
        next_start = min([w['s'] for i, w in rw if i > last['idx']] or [1e9])
        # start boundary
        lo = max(prev_end - 0.02, first['s'] - 0.45, 0)
        sb = env.silence_before(first['s'] + 0.01, lo)
        if sb:
            k0, k1 = sb
            s = k1 * env.h - min(0.05, (k1 - k0) * env.h / 2) + 0.0
        else:
            s = first['s'] - 0.03
        s = max(s, 0.0)
        # end boundary
        hi = min(next_start + 0.02, last['e'] + 0.45)
        sa = env.silence_after(last['e'] - 0.01, hi)
        if sa:
            k0, k1 = sa
            e = k0 * env.h + min(0.05, (k1 - k0) * env.h / 2)
        else:
            e = last['e'] + 0.06
        n = math.ceil((e - s) * FPS - 1e-6)
        e = s + n / FPS
        words = []
        for k, t in enumerate(g):
            if k and t['text'].startswith("C'est") and words[-1]['text'].endswith(','): t = dict(t, text='c' + t['text'][1:])
            words.append(dict(text=t['text'], t0=max(0.0, t['s'] - s), t1=min(n / FPS, t['e'] - s), raw=t['raw'], idx=t['idx']))
        cuts.append(dict(clip=clip, s=round(s, 4), e=round(e, 4), n=n, off=off, dur=n / FPS, mode=g[0]['mode'], words=words))
        off += n
    return cuts, off


if __name__ == '__main__':
    cuts, total = build()
    json.dump(cuts, open(os.path.join(OUT, 'timeline.json'), 'w'), ensure_ascii=False, indent=1)
    print('cuts', len(cuts), 'total', total, 'dur', round(total / FPS, 2))
    for c in cuts:
        print(c['clip'], f"{c['s']:.2f}-{c['e']:.2f}", f"off={c['off'] / FPS:.2f}", c['mode'], ' '.join(w['raw'] for w in c['words']))
