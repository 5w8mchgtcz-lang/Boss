#!/usr/bin/env python3
"""4K picture: lit source + matte, per-shot zoom/shake, B&W/red grade, 3D subs BEHIND the person."""
import os, sys, json
import sub3d

HERE = os.path.dirname(os.path.abspath(__file__))
O = os.path.join(HERE, 'out5')
FPS = 30
W, H = 2160, 3840
cuts = json.load(open(O + '/timeline.json'))
TOTAL = sum(c['n'] for c in cuts)

LIFT = "lutyuv=y='clip(128+(16+219*pow(clip((val-16)/219,0,1),0.86)-128)*1.12+2,16,235)':u=128:v=128"
MODE_FILTER = {
    'bw': "format=yuv444p," + LIFT,
    'red': "format=yuv444p," + LIFT + ",format=gbrp,colorchannelmixer=rr=1.38:gg=0.07:bb=0.11,format=yuv444p",
}


def shots(c):
    starts = sorted({round(w['t0'] * FPS) for w in c['words'] if w['text']})
    cf = [0]
    for s in starts:
        if s - cf[-1] >= 36 and c['n'] - s >= 21:
            cf.append(s)
    cf.append(c['n'])
    return list(zip(cf[:-1], cf[1:]))


def geo(si, D):
    z0 = 1.04 if si % 2 == 0 else 1.14
    z = f"({z0}+0.05*t/{D:.4f})"
    shx = f"(iw-{W})/2+22*sin(t*53)*exp(-t*9)"
    shy = f"(ih-{H})/2+22*cos(t*41)*exp(-t*9)"
    return f"scale=w='{W}*{z}':h='{H}*{z}':eval=frame:flags=lanczos,crop={W}:{H}:x='{shx}':y='{shy}'"


def build():
    fc, pl, ml, flash = [], [], [], []
    si = 0
    for c in cuts:
        for f0, f1 in shots(c):
            g0 = c['off'] + f0; D = (f1 - f0) / FPS
            flash.append(g0 / FPS)
            sel = f"trim=start_frame={g0}:end_frame={c['off'] + f1},setpts=PTS-STARTPTS"
            fc.append(f"[0:v]{sel},hqdn3d=1.6:1.6:4:4,{geo(si, D)},setsar=1,{MODE_FILTER[c['mode']]}[v{si}]")
            fc.append(f"[1:v]{sel},format=gray,{geo(si, D)},setsar=1[m{si}]")
            pl.append(f'[v{si}]'); ml.append(f'[m{si}]'); si += 1
    fc.append(''.join(pl) + f"concat=n={len(pl)}:v=1:a=0,format=yuv444p[vcat]")
    fc.append(''.join(ml) + f"concat=n={len(ml)}:v=1:a=0,gblur=sigma=1.4,format=gray[mcat]")
    pulses = '+'.join(f"if(gte(t,{t:.3f}),exp(-11*(t-{t:.3f})),0)" for t in flash[1:])
    fc.append(f"[vcat]eq=brightness='0.12*({pulses})':eval=frame,format=gbrp,split=2[g0][g1]")
    fc.append(f"[g1]scale={W // 4}:{H // 4}:flags=bilinear,curves=all='0/0 0.5/0 0.8/0.6 1/1',gblur=sigma=9,"
              f"scale={W}:{H}:flags=bicubic,format=gbrp[hal]")
    fc.append("[g0][hal]blend=all_mode=screen:all_opacity=0.26,noise=alls=9:allf=t+u,format=rgba,split=2[pic][pic2]")
    # subtitles over the picture, then the person (picture * matte) back on top
    fc.append(f"[pic][2:v]overlay=0:{sub3d.BAND_Y}:format=auto[ps]")
    fc.append("[pic2][mcat]alphamerge[fg]")
    fc.append("[ps][fg]overlay=0:0:format=auto,format=yuv420p[vout]")
    return ';\n'.join(fc), flash


if __name__ == '__main__':
    g, flash = build()
    open(O + '/graph.txt', 'w').write(g)
    print('frames', TOTAL, 'shots', len(flash))
