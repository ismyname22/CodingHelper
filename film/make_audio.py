"""Original score + sound design + dialogue mix, everything synthesised from code. -> mix.wav (48 kHz stereo)"""
import numpy as np, soundfile as sf, json, os, re
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
SCR = '/tmp/claude-0/s/888709046656/scratchpad'; A = os.environ.get('FILM_ASSETS', SCR + '/assets'); SR = 48000; T = 300; N = SR * T; rng = np.random.default_rng(7)
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = open(HERE + '/shots.py').read(); START = {}; t_ = 0
for m in re.finditer(r"@shot\('(\w+)', ([\d.]+), (\d)", SRC):
    if m[1] != '29p': START[m[1]] = t_; t_ += float(m[2])
bus = {k: np.zeros((N + SR * 12, 2), np.float32) for k in ('mus', 'wet', 'fx', 'fxw', 'vo', 'vow')}
def add(b, x, t, g=1., pan=0., wet=0.):
    i = int(t * SR)
    if i < 0: x = x[-i:]; i = 0
    if x.ndim == 1: a = (pan + 1) * np.pi / 4; x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    n = min(len(x), len(bus[b]) - i)
    if n <= 0: return
    bus[b][i:i + n] += x[:n] * g
    if wet: bus[{'mus': 'wet', 'fx': 'fxw', 'vo': 'vow'}[b]][i:i + n] += x[:n] * g * wet
tt = lambda d: np.arange(int(d * SR)) / SR
def flt(x, f, k='lp', o=2): return sosfilt(butter(o, f, k, fs=SR, output='sos'), x, axis=0)
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def hz(n):
    if not isinstance(n, str): return 440 * 2 ** ((n - 69) / 12)
    a = 1 if '#' in n else -1 if 'b' in n[1:] else 0; return 440 * 2 ** ((NOTE[n[0]] + a + 12 * (int(n[-1]) + 1) - 69) / 12)
# ------------------------------------------------------------- instruments
def piano(n, d=3.5, v=.6):
    f = hz(n); t = tt(d + .5); x = np.zeros_like(t); B = 2.5e-4
    for k in range(1, 15):
        fk = f * k * np.sqrt(1 + B * k * k)
        if fk > 9000: break
        a = (1 / k ** (1.35 + .9 * (1 - v))) * (1 if k != 7 else .3); dec = (1.1 + .0035 * f) * (1 + .33 * k) / 2.1; ph = rng.random() * 6.28
        x += a * (np.sin(2 * np.pi * fk * t + ph) + .6 * np.sin(2 * np.pi * fk * 1.0007 * t + ph + 1)) * (.7 * np.exp(-t * dec) + .3 * np.exp(-t * dec * .28))
    h = flt(rng.normal(size=len(t)), [120, 900], 'bp') * np.exp(-t * 60) * .5; e = np.minimum(1, t / .006) * np.clip((d + .5 - t) / .5, 0, 1); return (x * .30 + h * .25) * e * v
def box(n, d=2.6, v=.6):
    f = hz(n); t = tt(d); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 1.9) + .38 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 6) + .16 * np.sin(2 * np.pi * f * 9.1 * t) * np.exp(-t * 16) + .15 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3)) * np.minimum(1, t / .002) * v * .5
def saws(f, t, n=5, det=.006, rnd=True):
    x = 0
    for k in range(n): q = f * (1 + det * (k - (n - 1) / 2) / n * 2); ph = rng.random(); p = (q * t + ph + .0015 * np.sin(2 * np.pi * (4.6 + .3 * k) * t)) % 1; dt = q / SR; s = 2 * p - 1; m = p < dt; s = np.where(m, s - (2 * (p / dt) - (p / dt) ** 2 - 1), s); m = p > 1 - dt; u = (p - 1) / dt; s = np.where(m, s - (u * u + 2 * u + 1), s); x = x + s
    return x / n
def strings(n, d, v=.5, att=.9, rel=1.4, cut=2200):
    t = tt(d + rel); f = hz(n); e = np.clip(t / att, 0, 1) ** 1.3 * np.clip((d + rel - t) / rel, 0, 1) ** 1.5; L = flt(saws(f, t, 5, .007), min(cut, 9000)); R = flt(saws(f, t, 5, .007), min(cut, 9000)); return np.stack([L, R], 1) * (e * v * .55)[:, None]
def pad(n, d, v=.4, att=1.6, rel=2.4, cut=900):
    t = tt(d + rel); f = hz(n); e = np.clip(t / att, 0, 1) * np.clip((d + rel - t) / rel, 0, 1); return np.stack([flt(saws(f, t, 4, .010), cut) + .5 * np.sin(2 * np.pi * f * t) for _ in (0, 1)], 1) * (e * v * .5)[:, None]
def choir(n, d, v=.4, att=1.2, rel=2.):
    t = tt(d + rel); f = hz(n); s = saws(f, t, 6, .012); x = sum(g * flt(s, [c * .88, c * 1.12], 'bp') for c, g in ((600, 1.), (1040, .6), (2400, .22))); y = sum(g * flt(saws(f, t, 6, .012), [c * .88, c * 1.12], 'bp') for c, g in ((600, 1.), (1040, .6), (2400, .22))); e = np.clip(t / att, 0, 1) * np.clip((d + rel - t) / rel, 0, 1); return np.stack([x, y], 1) * (e * v)[:, None]
def pizz(n, v=.5): f = hz(n); t = tt(.7); x = saws(f, t, 2, .003); return (flt(x, min(9000, f * 5)) * np.exp(-t * 11) + np.sin(2 * np.pi * f * t) * np.exp(-t * 7) * .8) * np.minimum(1, t / .003) * v * .6
def marimba(n, v=.5): f = hz(n); t = tt(1.0); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 5.5) + .35 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 18) + .1 * rng.normal(size=len(t)) * np.exp(-t * 160)) * np.minimum(1, t / .0015) * v * .7
def pluck(n, v=.4, cut=2400, d=.6): f = hz(n); t = tt(d); s = saws(f, t, 3, .006); return (flt(s, cut) * np.exp(-t * 7)) * np.minimum(1, t / .003) * v
def bass(n, d, v=.5): f = hz(n); t = tt(d + .15); return np.tanh((np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)) * 1.2) * np.minimum(1, t / .008) * np.clip((d + .15 - t) / .15, 0, 1) * np.exp(-t * .8) * v * .7
def kick(v=.6): t = tt(.45); return np.sin(2 * np.pi * (46 * t + 9 * (1 - np.exp(-t * 32)) / 3.2)) * np.exp(-t * 9) * v
def hat(v=.2, d=.05): t = tt(.25); return flt(rng.normal(size=len(t)), 7500, 'hp') * np.exp(-t / d) * v * .4
def clap(v=.3): t = tt(.3); return flt(rng.normal(size=len(t)), [900, 3800], 'bp') * (np.exp(-t * 24) + .6 * np.exp(-((t - .012) / .004) ** 2)) * v
def tom(f, v=.7): t = tt(1.6); return (np.sin(2 * np.pi * (f * t + f * .10 * (1 - np.exp(-t * 18)))) * np.exp(-t * 3.6) + .12 * flt(rng.normal(size=len(t)), 700) * np.exp(-t * 18)) * v
def chip(n, d, v=.2, duty=.25): f = hz(n); t = tt(d); return np.where((f * t) % 1 < duty, 1., -1.) * np.clip((d - t) / .02, 0, 1) * np.minimum(1, t / .002) * (0.55 + .45 * np.exp(-t * 9)) * v * .4
def tri(n, d, v=.3): f = hz(n); t = tt(d); return (2 * np.abs(2 * ((f * t) % 1) - 1) - 1) * np.clip((d - t) / .02, 0, 1) * v * .5
def swell(d, v=.4, lo=300, hi=6000): t = tt(d); x = rng.normal(size=(len(t), 2)); y = flt(x, lo * 2) ; z = flt(x, [lo, hi], 'bp'); k = (t / d)[:, None]; return (y * (1 - k) * .5 + z * k) * (k ** 2.6) * v
def chord(ins, ns, t, d, g=1., wet=.5, spread=.5, strum=0., **k):
    for i, n in enumerate(ns): add('mus', ins(n, d, **k), t + strum * i, g, (i / (max(1, len(ns) - 1)) - .5) * 2 * spread, wet)
# ------------------------------------------------------------- score. key: D major. "the wave": A . F# . A . F# . | B . A . D' (rocking sixth, then a step up)
WAVE = [('A4', 0), ('F#4', .5), ('A4', 1), ('F#4', 1.5), ('B4', 2), ('A4', 3), ('D5', 3.5)]
def wave(ins, t, beat, tr=0, g=1., wet=.6, pan=0., **k):
    for n, b in WAVE: q = 12 * (int(n[-1]) + 1) + NOTE[n[0]] + ('#' in n) + tr; add('mus', ins(q, **k), t + b * beat, g, pan, wet)
def score():
    # 01-02: 2026. a room, a piano that is almost not there
    chord(pad, ['B2', 'F#3', 'D4'], .6, 7, .28, .8, att=3); chord(pad, ['G2', 'D3', 'B3'], 8.4, 5, .26, .8, att=2.4)
    for n, t, v in (('F#4', 2.0, .3), ('D4', 3.4, .26), ('B3', 4.8, .28), ('A4', 6.1, .30), ('F#4', 7.4, .26), ('G4', 8.7, .28), ('D4', 9.6, .22)): add('mus', piano(n, 4, v), t, .8, -.15, .8)
    wave(box, 12.55, .36, 12, .36, .6, .15)                         # v0.1 wakes and waves ... and falls: silence
    for ns, t in ((['G3', 'D4'], 16.9), (['A3', 'E4'], 18.2)): chord(piano, ns, t, 4, .8, .8, .3, .06, v=.32)
    add('mus', swell(2.6, .5), 17.4, 1, 0, .4)
    # 03: ten years later. the theme opens
    for ns, t, d in ((['D2', 'A2', 'D3', 'F#3', 'A3'], 20, 3.6), (['G2', 'D3', 'G3', 'B3'], 23.6, 1.8), (['D2', 'A2', 'F#3', 'A3', 'D4'], 25.2, 3), (['A2', 'E3', 'A3', 'C#4'], 28.2, 1.8)): chord(strings, ns, t, d, .60, .7, .7, v=.5, att=.7); chord(pad, ns[:3], t, d, .5, .6, v=.45, att=.5)
    wave(piano, 20.4, .62, 0, .95, .7, 0, d=3, v=.6); wave(piano, 25.2, .55, 12, .7, .8, .2, d=3, v=.5); add('mus', tom(55, .6), 20, 1, 0, .6); add('mus', tom(55, .7), 25.2, 1, 0, .6)
    # 04-05: Tuesday morning: marimba and pizzicato
    b = 60 / 104; bars = [(['D3', 'A3', 'D4', 'F#4']), (['G2', 'D3', 'G3', 'B3']), (['E3', 'B3', 'E4', 'G4']), (['A2', 'E3', 'A3', 'C#4'])]; t0 = 30.2
    for bar in range(5):
        c = bars[bar % 4]; t = t0 + bar * 4 * b
        if t > 40.6: break
        add('mus', bass(c[0], b * 1.4, .34), t); add('mus', bass(c[0], b * .7, .28), t + 2.5 * b)
        for i, (k, o) in enumerate(((1, 0), (2, .5), (3, 1), (2, 1.5), (1, 2), (3, 2.5), (2, 3), (3, 3.5))): add('mus', marimba(c[k], .26 + .06 * (i % 4 == 0)), t + o * b, 1, .35 * (-1) ** i, .3)
        for o in (1, 3): add('mus', pizz(c[2], .26), t + o * b, 1, -.4, .3); add('mus', hat(.10), t + o * b, 1, .3)
    wave(box, 31.35, b, 12, .20, .5, .3)
    add('mus', pizz('D3', .55), 40.9 + .35, 1, 0, .5)                # the sip: everything stops
    for n, t in (('A2', 43.0), ('Bb2', 43.28)): add('mus', pizz(n, .5), t, 1, 0, .4)
    for i, n in enumerate(('D3', 'F#3', 'A3', 'D4')): add('mus', pizz(n, .42), 49.0 + i * .14, 1, -.3 + .2 * i, .4)
    # 06: the doors
    chord(pad, ['D2', 'A2'], 50.0, 3, .6, .6, v=.5, att=1.4); add('mus', swell(2.0, .4), 50.3, 1, 0, .4)
    for i in range(8): t = 52.1 + i * .42; add('mus', tom(48 + 2 * i, .42 - .015 * i), t, 1, .5 * (-1) ** i, .7); chord(strings, [['D3', 'F#3', 'A3', 'D4', 'E4', 'F#4', 'A4', 'D5'][i]], t, 5.6 - i * .42, .52, .7, 0, v=.5, att=.25); add('mus', box(['D5', 'F#5', 'A5', 'D6', 'E6', 'F#6', 'A6', 'D7'][i], 2, .22), t, 1, -.5 * (-1) ** i, .8)
    chord(strings, ['G2', 'D3', 'B3'], 57.6, 2.2, .5, .7, v=.5, att=.6)
    # 07-08: the lab groove
    b = 60 / 112; prog = [['D2', 'D3', 'F#3', 'A3', 'E4'], ['B1', 'B2', 'D3', 'F#3', 'C#4'], ['G1', 'G2', 'B2', 'D3', 'A3'], ['A1', 'A2', 'C#3', 'E3', 'B3']]
    def groove(t0, t1, lvl=1., arp=True, stop=None):
        k = 0
        while t0 + k * b / 2 < t1 - .05:
            t = t0 + k * b / 2; c = prog[(k // 8) % 4]
            if k % 8 == 0: chord(pad, c[1:4], t, 4 * b - .3, .34 * lvl, .5, .6, v=.45, att=.2, rel=.8, cut=1300)
            if k % 8 in (0, 3, 6): add('mus', bass(c[0], b * .55, .46), t, lvl)
            if k % 4 == 0: add('mus', kick(.55), t, lvl, 0, .05)
            if k % 8 == 4: add('mus', clap(.22), t, lvl, .1, .4)
            add('mus', hat(.13 if k % 2 else .07), t, lvl, .35)
            if arp:
                for q in (0, 1): n = [1, 2, 3, 4, 3, 2, 4, 3][(k * 2 + q) % 8]; f = 12 * (int(c[n][-1]) + 1) + NOTE[c[n][0]] + ('#' in c[n]) + 12; add('mus', pluck(f, .20, 1500 + 1300 * np.sin(t * .5) ** 2), t + q * b / 4, lvl, .6 * (-1) ** (k + q), .35)
            k += 1
    groove(60, 79.4, .85); wave(piano, 64.29, b, 0, .55, .5, -.2, d=2, v=.6); wave(piano, 72.86, b, 12, .45, .6, .2, d=2, v=.5)
    # 09: the wave, taught wrongly
    for i in range(12): add('mus', pizz(['D3', 'A3', 'F#3', 'A3'][i % 4], .32), 80 + i * .30, 1, .3 * (-1) ** i, .3)
    wave(marimba, 81.3, .30, 0, .6, .4); add('mus', pizz('F#3', .4), 83.9, 1, 0, .4); add('mus', pizz('F3', .45), 84.1, 1, 0, .4)
    for i, n in enumerate(('A3', 'F#3', 'D3')): add('mus', pizz(n, .36), 88.7 + i * .2, 1, 0, .4)
    # 10-11: the hologram
    for ns, t, d in ((['D3', 'A3', 'E4'], 90, 4.6), (['B2', 'F#3', 'D4'], 94.6, 4.4), (['G2', 'D3', 'A3'], 99, 5.4), (['A2', 'E3', 'B3'], 104.6, 4.6)): chord(pad, ns, t, d, .52, .8, .8, v=.5, att=1.4, cut=1600); chord(choir, ns[1:], t, d, .20, .8, .8)
    for i in range(46):
        t = 90.4 + i * .42 + rng.normal() * .02
        if 98.7 < t < 99.6: continue
        add('mus', box(rng.choice(['D5', 'E5', 'F#5', 'A5', 'B5', 'D6', 'E6', 'F#6']), 2.2, .10 + .06 * rng.random()), t, 1, rng.uniform(-.8, .8), 1)
    add('mus', swell(1.4, .3), 100.2, 1, 0, .6); add('mus', tom(60, .4), 101.6, 1, 0, .8)
    # 12: build it
    groove(110, 114, .95); add('mus', tom(50, .8), 114.0, 1, 0, .6); add('mus', swell(1.6, .35), 114.2, 1, 0, .5); chord(strings, ['D3', 'A3', 'D4', 'F#4'], 115.9, 3.6, .50, .8, .7, v=.5, att=.5); wave(box, 116.6, .42, 12, .30, .9, .2)
    # 13: first flight, tiptoe -> scramble -> bonk
    for i in range(6): add('mus', pizz(['D3', 'E3', 'F3', 'E3', 'F#3', 'A3'][i], .34), 120.1 + i * .27, 1, .2 * (-1) ** i, .4)
    for i in range(26): t = 122.0 + i * .12; add('mus', pizz(60 + [0, 3, 6, 9, 12, 9, 6, 3][i % 8] + i // 4, .26 + .006 * i), t, 1, .5 * (-1) ** i, .35)
    add('mus', tom(70, .5), 125.16, 1, 0, .3); add('mus', pizz('D2', .8), 127.8, 1, 0, .5)
    for n in ('F3', 'E3', 'Eb3'): pass
    for i, n in enumerate(('D3', 'C#3', 'C3', 'B2')): add('mus', pizz(n, .30), 128.1 + i * .42, 1, 0, .4)
    # 14: concentration
    b = 60 / 92
    for k in range(14):
        t = 130 + k * b
        if 134.3 < t < 138.6: continue
        add('mus', marimba(['D3', 'A3', 'F#3', 'A3'][k % 4], .26), t, 1, .2 * (-1) ** k, .3); add('mus', hat(.06), t + b / 2, 1, .3)
    for i, n in enumerate(('D4', 'F#4', 'A4', 'B4')): add('mus', piano(n, 2.5, .4), 138.5 + i * .33, .7, 0, .6)
    # 15: it flies
    for ns, t, d in ((['D3', 'A3', 'D4', 'F#4'], 140.3, 3), (['G2', 'D3', 'B3', 'D4'], 143.3, 3), (['D2', 'A2', 'F#3', 'A3', 'D4'], 146.2, 3.0)): chord(strings, ns, t, d, .52, .8, .8, v=.55, att=1.0); chord(pad, ns[:2], t, d, .5, .6, v=.5)
    wave(piano, 141.3, .60, 12, .8, .8, .1, d=3, v=.55); wave(piano, 146.2, .46, 0, .8, .8, -.1, d=3, v=.55)
    # 16-18: game night: the same theme on an 8-bit chip
    b = 60 / 150; pr = [['D3', 'F#4', 'A4', 'D5'], ['B2', 'D4', 'F#4', 'B4'], ['G2', 'B3', 'D4', 'G4'], ['A2', 'C#4', 'E4', 'A4']]; mel = [('A5', 0, 1), ('F#5', 1, 1), ('A5', 2, 1), ('F#5', 3, 1), ('B5', 4, 2), ('A5', 6, 1), ('D6', 7, 1), ('E6', 8, 1), ('D6', 9, 1), ('B5', 10, 1), ('A5', 11, 1), ('F#5', 12, 2), ('E5', 14, 1), ('D5', 15, 1)]
    def chipt(t0, t1, g=1., m=True):
        k = 0
        while t0 + k * b / 2 < t1 - .02:
            t = t0 + k * b / 2; c = pr[(k // 8) % 4]; add('mus', tri(c[0], b * .45, .42), t, g) if k % 2 == 0 else None
            for q in range(2): add('mus', chip(c[1 + (k * 2 + q) % 3], b * .22, .13, .125), t + q * b / 4, g, .45)
            if k % 4 == 0: add('mus', kick(.45), t, g)
            if k % 4 == 2: add('mus', hat(.35, .06), t, g)
            if m and k % 32 == 0:
                for n, o, d in mel:
                    if t + o * b < t1: add('mus', chip(n, d * b * .9, .24, .5), t + o * b, g, -.25, .12)
            k += 1
    chipt(150.3, 160.0, .95); chipt(160.0, 164.0, .38, False); chipt(164.0, 169.1, .7); [add('mus', chip(n, .10, .3, .5), 169.35 + i * .09, 1, 0, .2) for i, n in enumerate(('D5', 'F#5', 'A5', 'D6', 'F#6', 'A6'))]
    chipt(170.0, 175.0, 1.0); [add('mus', chip(n, .13, .22, .5), 175.05 + i * .13, 1, 0, .3) for i, n in enumerate(('A5', 'F#5', 'D5'))]
    chord(pad, ['D3', 'A3', 'F#4'], 177.6, 3, .45, .8, v=.5, att=1.2)
    # 19-22: the glass case
    for ns, t, d in ((['B2', 'F#3', 'D4'], 180.6, 5), (['G2', 'D3', 'B3'], 185.6, 4.6), (['D3', 'A3', 'F#4'], 190.4, 4.6), (['A2', 'E3', 'C#4'], 195.0, 4.6), (['B2', 'F#3', 'D4'], 199.8, 4.4), (['G2', 'D3', 'B3', 'F#4'], 204.4, 5.8), (['D3', 'A3', 'F#4'], 210.6, 4.6)): chord(pad, ns, t, d, .42, .9, .7, v=.5, att=1.8); [add('mus', piano(n, 4.2, .33), t + .3 + i * .42, .85, -.2 + .2 * i, .9) for i, n in enumerate(ns)]
    for n, t in (('F#4', 183.6), ('A4', 184.8), ('B4', 187.0), ('A4', 188.4), ('E5', 199.0), ('D5', 201.2), ('A4', 205.8), ('B4', 207.6), ('D5', 208.9)): add('mus', piano(n, 4, .42), t, .8, .15, .9)
    chord(strings, ['G3', 'D4', 'B4'], 204.6, 5.4, .30, .9, .7, v=.5, att=2.2, cut=1500)
    for n, o in WAVE: q = 12 * (int(n[-1]) + 1) + NOTE[n[0]] + ('#' in n) + 12; add('mus', box(q, 3, .34), 213.75 + o * .36, 1, .1, 1)      # v0.1 smiles back
    # 23-24: the button
    for ns, t, d in ((['D3', 'A3', 'E4'], 220.4, 4.8), (['G2', 'D3', 'A3', 'B3'], 225.2, 4.6), (['A2', 'E3', 'A3', 'D4'], 229.8, 2.2)): chord(strings, ns, t, d, .34, .9, .7, v=.5, att=2, cut=1400); chord(pad, ns[:2], t, d, .4, .6, v=.5, att=2)
    add('mus', tom(44, .85), 232.1, 1, 0, .9); chord(pad, ['A1', 'A2'], 234, 5.6, .55, .5, v=.6, att=2.5)
    for i in range(24): t = 234.2 + i * .25; add('mus', pluck(['A3', 'D4', 'E4', 'F#4', 'A4', 'B4'][i % 6], .10 + .008 * i, 900 + 110 * i), t, 1, .6 * (-1) ** i, .7)
    for i, n in enumerate(('A3', 'D4', 'E4')): chord(strings, [n], 235 + i * 1.5, 5 - i * 1.5, .40, .8, 0, v=.45, att=2, cut=1700)
    add('mus', swell(3.4, .75), 236.6, 1, 0, .5)
    # 25-26: four thousand lights
    q = 60 / 84; pg = [(['D2', 'A2', 'F#3', 'A3', 'D4'], ['D5']), (['B1', 'B2', 'F#3', 'D4'], ['F#5']), (['G1', 'G2', 'D3', 'B3', 'D4'], ['G5']), (['A1', 'A2', 'E3', 'C#4', 'E4'], ['E5'])]
    for i in range(7):
        ns, top = pg[i % 4]; t = 240 + i * 4 * q
        if i == 6: ns, top = ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4'], ['F#5']
        d = 4 * q - .1 if i < 6 else 3.0; g = .74 + .035 * i; chord(strings, ns, t, d, g, .7, .8, v=.55, att=.28, rel=1.1, cut=2600); chord(strings, top, t, d, g * .55, .8, .2, v=.5, att=.5, cut=4200); chord(choir, ns[1:], t, d, .55, .9, .8, att=.5); chord(pad, ns[:2], t, d, .7, .3, .2, v=.6, att=.2)
        add('mus', tom(41, 1.), t, .95, 0, .5); add('mus', tom(41, .7), t + 2.5 * q, .8, 0, .5); add('mus', tom(62, .6), t + 3 * q, .8, -.4, .5); add('mus', tom(78, .55), t + 3.5 * q, .8, .4, .5)
        if i < 6:
            for k in range(16): c = [12 * (int(n[-1]) + 1) + NOTE[n[0]] + ('#' in n) for n in ns[1:]]; add('mus', pluck(c[[0, 1, 2, 1, 2, 0, 2, 1][k % 8] % len(c)] + 12, .17, 3000), t + k * q / 4, 1, .6 * (-1) ** k, .5)
    for t, s in ((240, q), (240 + 8 * q, q), (240 + 16 * q, q)): wave(lambda n: strings(n, .95, .8, .10, .8, 5200), t, s, 12, .60, .7); wave(piano, t, s, 0, .75, .6, 0, d=2, v=.9); wave(box, t, s, 24, .20, .9)
    # 27-28: quiet again
    chord(pad, ['D3', 'A3', 'F#4'], 260.2, 4.6, .45, .9, v=.5, att=1.2); chord(pad, ['G2', 'D3', 'B3'], 265, 5, .45, .9, v=.5, att=1.4)
    for n, t in (('F#5', 262.9), ('E5', 263.7), ('D5', 264.3), ('B4', 267.6), ('A4', 268.6)): add('mus', piano(n, 4, .42), t, .85, .1, .9)
    for ns, t, d in ((['D3', 'A3', 'E4'], 270.2, 4.4), (['B2', 'F#3', 'D4'], 274.6, 3.2), (['G2', 'D3', 'A3', 'B3'], 277.6, 3)): chord(pad, ns, t, d, .4, .9, v=.5, att=1.4); [add('mus', piano(n, 4, .32), t + .2 + i * .36, .85, -.2 + .2 * i, .9) for i, n in enumerate(ns)]
    for n, t in (('D5', 278.7), ('F#5', 279.3)): add('mus', piano(n, 4, .4), t, .8, .1, .9)
    # 29: the picture
    for ns, t, d in ((['G2', 'D3', 'B3'], 281, 4), (['A2', 'E3', 'C#4'], 285, 2.6), (['B2', 'F#3', 'D4'], 287.6, 2.0)): chord(pad, ns, t, d, .42, .9, v=.5, att=1.2); chord(strings, ns[1:], t, d, .22, .9, .6, v=.5, att=1.6, cut=1500); add('mus', piano(ns[0], 4, .4), t, .8, 0, .8); add('mus', piano(ns[2], 4, .36), t + .9, .8, 0, .8)
    # 30: 2026 again. this time it does not fall
    chord(pad, ['D3', 'A3', 'F#4'], 290.3, 6.5, .42, .9, v=.5, att=1.2)
    for n, o in WAVE: Q = 12 * (int(n[-1]) + 1) + NOTE[n[0]] + ('#' in n) + 12; add('mus', box(Q, 3, .40), 295.0 + o * .40 - .9, 1, .1, .9)
    for i, n in enumerate(('D2', 'A2', 'F#3', 'A3', 'D4')): add('mus', piano(n, 5, .5), 296.3 + i * .05, .85, -.2 + .1 * i, .8)
# ------------------------------------------------------------- sound design
def noise(d, lo, hi): return flt(rng.normal(size=int(d * SR)), [lo, hi], 'bp')
def env(d, a=.01, r=.1): t = tt(d); return np.minimum(1, t / a) * np.clip((d - t) / r, 0, 1)
def step(v=1., hard=False): t = tt(.22); return (np.sin(2 * np.pi * (68 if not hard else 110) * t) * np.exp(-t * 32) + .55 * flt(rng.normal(size=len(t)), [300, 1800 if not hard else 4200], 'bp') * np.exp(-t * 48)) * .34 * v
def servo(d=.35, f0=320, f1=520, v=.10): t = tt(d); f = f0 + (f1 - f0) * np.sin(np.pi * t / d); p = np.cumsum(f) / SR; return (np.sin(2 * np.pi * p) + .5 * np.sin(4.02 * np.pi * p) + .25 * np.sin(2 * np.pi * p * 7.1) + .3 * flt(rng.normal(size=len(t)), 2500, 'hp')) * env(d, .03, .07) * v * .5
def thud(v=.7): t = tt(.5); return (np.sin(2 * np.pi * (75 * t + 3 * (1 - np.exp(-t * 40)))) * np.exp(-t * 13) + .8 * noise(.5, 200, 2200) * np.exp(-t * 38)) * v
def clack(v=.4, f=1400): t = tt(.12); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 90) + noise(.12, 1200, 7000) * np.exp(-t * 110)) * v
def beep(ns, d=.07, v=.10): return np.concatenate([np.sin(2 * np.pi * hz(n) * tt(d)) * env(d, .004, .02) for n in ns]) * v
def drone(d, f=190, v=.10, bend=None):
    t = tt(d); fr = f * (1 + .03 * np.sin(2 * np.pi * 5.3 * t) + .02 * np.sin(2 * np.pi * 1.7 * t)) * (bend(t) if bend else 1); p = np.cumsum(fr) / SR; return (flt(saws_(p) + saws_(p * 1.013) + saws_(p * .991), 1900) * .5 + .30 * flt(rng.normal(size=len(t)), [500, 5000], 'bp')) * env(d, .15, .25) * v
def saws_(p): return 2 * (p % 1) - 1
def bed(d, lo, hi, v, mod=.0, mf=.1): t = tt(d); x = np.stack([noise(d, lo, hi) for _ in (0, 1)], 1); return x * (env(d, .5, .5) * (1 + mod * np.sin(2 * np.pi * mf * t + 1)))[:, None] * v
def waves(d, v=.12): t = tt(d); return bed(d, 90, 700, v, .55, .11) + bed(d, 700, 4500, v * .35, .8, .13)
def sfx():
    S = START; fx = lambda x, id, t, g=1., pan=0., wet=.25: add('fx', x, S[id] + t, g, pan, wet)
    walk = lambda id, a, b, n, v=.8, pan=0., hard=False: [fx(step(v * (.85 + .3 * rng.random()), hard), id, a + (b - a) * (i + .5) / n, 1, pan) for i in range(n)]
    # rooms
    for a, b in ((0, 19.6), (290.2, 299.6)): add('fx', bed(b - a, 60, 400, .030) + bed(b - a, 2000, 6000, .0025), a); 
    for i in range(9): add('fx', flt(noise(1.6, 150, 900), 500) * env(1.6, .7, .8) * .05, 1 + i * 2.2 + rng.random(), 1, rng.uniform(-.8, .8), .3)       # cars, far away
    add('fx', waves(10.4, .20), 19.8); add('fx', waves(20.5, .045), 29.8); add('fx', waves(20.4, .11), 219.8); add('fx', waves(20.6, .16), 239.6); add('fx', waves(20, .085), 259.8); add('fx', bed(100, 50, 220, .045), 50); add('fx', bed(100, 1500, 5200, .0035), 50); add('fx', bed(30, 60, 260, .028), 150); add('fx', bed(40, 45, 180, .040), 180); add('fx', bed(10, 60, 260, .024), 280)
    for i in range(6): t = tt(.5); add('fx', np.sin(2 * np.pi * np.cumsum(1500 + 500 * np.sin(2 * np.pi * 2.3 * t + i)) / SR) * env(.5, .08, .2) * .016 * (1 + np.sin(2 * np.pi * 11 * t)), 21.2 + i * 1.5 + rng.random() * .6, 1, rng.uniform(-.8, .8), .9)   # gulls
    fx(noise(.5, 400, 3000) * env(.5, .15, .2) * .10, '01', .9); fx(clack(.10, 900), '01', 2.3)
    # v0.1: hobby servos, the fall, the pick up
    for t, d in ((2.6, .8), (8.6, .6)): fx(servo(d, 210, 330, .20), '02', t)
    for i in range(8): fx(servo(.17, 260 + 60 * (i % 2), 380, .16), '02', 3.45 + i * .2)
    fx(noise(.6, 300, 1600) * env(.6, .3, .1) * .06, '02', 4.75); fx(thud(.75), '02', 5.42, 1, .1); fx(clack(.30, 700), '02', 5.55, 1, .1); fx(clack(.18, 900), '02', 5.72, 1, .1); fx(beep(['A5', 'F5', 'D5'], .11, .07), '02', 5.5); fx(clack(.22, 600), '02', 8.05)
    walk('04a', .2, 4.6, 8, .5, -.2); [fx(servo(.18, 300, 420, .035), '04a', .3 + i * .55) for i in range(7)]; fx(clack(.22, 2300), '04b', 1.3); fx(noise(.45, 700, 3500) * env(.45, .1, .2) * .10, '05a', 1.05)      # sip
    fx(servo(.3, 380, 560, .07), '05b', .15); fx(beep(['D6', 'A6'], .06, .05), '05b', 3.0)
    # doors + light cascade
    fx(noise(1.9, 60, 700) * env(1.9, .1, .3) * .34, '06', .5, 1, 0, .6); fx(servo(1.8, 90, 150, .32), '06', .5, 1, 0, .6); fx(thud(.7), '06', 2.3, 1, 0, .8); fx(noise(.5, 1500, 7000) * np.exp(-tt(.5) * 9) * .16, '06', .45, 1, 0, .5)
    for i in range(8): fx(clack(.34, 420) + 0, '06', 1.95 + i * .42, 1, 0, 1.1); fx(np.sin(2 * np.pi * 100 * tt(.8)) * env(.8, .01, .6) * .05, '06', 1.97 + i * .42, 1, 0, .8)
    walk('06', 1.8, 9.8, 13, .55, -.1, True); walk('06', 1.95, 9.9, 14, .45, .1, True)
    # factory
    for i in range(9): fx(servo(.55, 150 + 90 * rng.random(), 330 + 200 * rng.random(), .11), '07a', i * .56, 1, -.5, .6)
    for i in range(26): fx(noise(.10, 2500, 11000) * np.exp(-tt(.10) * 40) * .30 * rng.random(), '07a', .1 + i * .185 + .05 * rng.random(), 1, -.35, .5)
    walk('07a', 0, 5, 8, .5, .1, True); walk('07b', 0, 5, 8, .75, .15, True); walk('07b', .2, 5, 9, .45, .3, True)
    for i in range(16): fx(servo(.24, 500 + 260 * (i % 3), 700 + 200 * (i % 2), .045), '07b', i * .31, 1, .5, .4)
    for i in range(12): fx(servo(.27, 440 + 130 * (i % 4), 640, .085), '08a', i * .29)
    fx(servo(1.6, 240, 190, .13), '08b', .1); fx(clack(.45, 1700), '08b', 1.72); fx(clack(.30, 2400), '08b', 1.82); fx(np.sin(2 * np.pi * np.cumsum(np.linspace(120, 520, int(1.2 * SR))) / SR) * env(1.2, .5, .5) * .10, '08b', 1.85, 1, 0, .8); fx(servo(1.1, 200, 300, .10), '08b', 2.15)
    for i in range(4): fx(beep(['A5', 'D6'], .06, .055), '08c', .75 + .28 * i, 1, -.3 + .3 * i, .5); fx(servo(.4, 260, 380, .06), '08c', .8 + .28 * i, 1, -.3 + .3 * i)
    walk('09a', 0, 5.8, 9, .65, -.3, True)
    for i in range(6): [fx(servo(.22, 300, 460, .05), '09a', 1.2 + i * .42 + .06 * k, 1, .1 + .15 * k) for k in range(3)]
    fx(servo(.5, 240, 520, .10), '09a', 3.35, 1, .3); fx(clack(.62, 800), '09a', 4.02, 1, .4); fx(thud(.28), '09a', 4.02, 1, .4); fx(clack(.45, 760), '09a', 4.60, 1, .4); fx(beep(['E5', 'C5'], .10, .07), '09a', 4.7, 1, .4)
    # hologram
    fx(bed(19.6, 1800, 7000, .006, .6, .4), '10a', .1); fx(beep(['D5', 'A5', 'E6'], .09, .07), '10a', .15, 1, 0, .9)
    t = tt(1.6); fx(np.sin(2 * np.pi * np.cumsum(220 + 700 * (t / 1.6) ** 2) / SR) * env(1.6, .4, .5) * .06, '11a', .7, 1, 0, 1.)
    [fx(beep([n], .05, .045), '11a', 1.6 + i * .13, 1, rng.uniform(-.7, .7), .8) for i, n in enumerate(('A5', 'D6', 'E6', 'A6', 'B6', 'D7', 'E7'))]
    # assembly
    for i in range(13): fx(servo(.26, 240 + 100 * rng.random(), 520, .12), '12a', i * .30, 1, rng.uniform(-.6, .6), .4)
    for i in range(6): fx(clack(.34, 1500 + 200 * i), '12a', .45 + i * .54, 1, rng.uniform(-.5, .5))
    for i in range(22): fx(noise(.09, 2500, 11000) * np.exp(-tt(.09) * 45) * .34 * rng.random(), '12a', 1.2 + i * .108, 1, .1)
    fx(clack(.4, 1200), '12b', .3); fx(drone(2.6, 185, .15, lambda t: np.clip(.15 + (t / 1.7) ** 1.3 * .85, 0, 1)), '12b', .4, 1, 0, .3); fx(np.sin(2 * np.pi * 220 * tt(1.6)) * env(1.6, .02, 1.4) * .10, '12b', .8, 1, 0, .8); fx(drone(3.1, 190, .06), '12c', 0)
    # first flight
    fx(drone(5.15, 190, .17, lambda t: 1 + .16 * np.sin(2 * np.pi * 1.1 * t) * np.clip((t - 1.7) / .5, 0, 1) + .1 * np.clip(t - 1.7, 0, 1)), '13a', 0); [fx(noise(.4, 500, 3500) * env(.4, .2, .15) * .16, '13a', t, 1, p) for t, p in ((3.1, -.5), (3.7, -.3), (4.3, .3), (4.7, .5))]; fx(clack(.8, 620), '13a', 5.17, 1, .25, .4); fx(thud(.45), '13a', 5.17, 1, .25, .4); fx(servo(.4, 420, 200, .10), '13a', 5.25, 1, .25)
    fx(drone(4, 150, .05), '13b', 0, 1, .1); fx(servo(.5, 300, 420, .06), '13b', 2.6, 1, .1)
    [fx(clack(.06, 3200 + 300 * (i % 3)), '14', .1 + i * .29) for i in range(12)]; fx(servo(.7, 260, 380, .07), '14', 1.6, 1, .3); fx(servo(.5, 380, 280, .06), '14', 3.6, 1, .3); fx(noise(.12, 200, 1200) * np.exp(-tt(.12) * 30) * .28, '14', 3.45)
    fx(drone(6.1, 200, .10, lambda t: .9 + .12 * np.clip(t / 2, 0, 1)), '15a', 0, 1, 0, .5); fx(drone(4.0, 205, .08), '15b', 0, 1, 0, .5)
    # game night
    for i in range(70):
        t = 150 + i * .14 + rng.random() * .1; add('fx', clack(.05, 2600), t, 1, rng.choice([-.35, .35]), .2)
    for i in range(20): add('fx', clack(.05, 2600), 166 + rng.random() * 3.2, 1, .3, .2)
    t = tt(1.1); fx(np.sign(np.sin(2 * np.pi * np.cumsum(np.linspace(700, 60, len(t))) / SR)) * env(1.1, .01, .5) * .05, '16b', 1.55); fx(noise(.9, 100, 1800) * np.exp(-tt(.9) * 5) * .16, '16b', 1.6)
    fx(servo(1.0, 260, 340, .08), '17b', 2.6, 1, .2); [fx(step(.7, True), '18', .25 + i * .5, 1, .2) for i in range(10)]; [fx(servo(.22, 300 + 80 * (i % 2), 480, .05), '18', .1 + i * .25, 1, .2) for i in range(20)]; fx(servo(.12, 520, 300, .10), '18', 5.02, 1, .2); fx(servo(1.3, 300, 210, .06), '18', 6.9, 1, .2); [fx(servo(.16, 330 + 90 * (i % 2), 470, .07), '18', 8.6 + i * .21, 1, .2) for i in range(4)]
    # night
    walk('19a', 0, 5.2, 8, .7, .2, True); walk('20', 0, 2.7, 6, .55, .4, True); fx(servo(.7, 260, 340, .05), '20', 2.6, 1, .3); fx(servo(.5, 280, 380, .05), '21a', .7, 1, .1); fx(servo(1.4, 240, 320, .06), '22a', .5, 1, .3); fx(clack(.10, 3000), '22a', 2.0, 1, .3, .6); fx(beep(['A5', 'F#5', 'A5'], .10, .07), '22a', 3.7, 1, 0, .7); fx(np.sin(2 * np.pi * 15700 * tt(.01)) * 0, '22b', 0)
    # the button and the swarm
    fx(servo(.8, 260, 330, .05), '24a', 1.0, 1, .1); fx(clack(.35, 1300), '24a', 2.12); fx(np.sin(2 * np.pi * 55 * tt(2.2)) * np.exp(-tt(2.2) * 2) * .5, '24a', 2.12, 1, 0, .8); fx(beep(['D6', 'A6'], .07, .06), '24a', 2.25, 1, 0, .8)
    d = 17; t = tt(d); g = np.clip(t / 5, 0, 1) * np.clip((d - t) / 6, 0, 1); x = sum(np.stack([drone(d, 180 * 2 ** (rng.normal() * .12), 1), drone(d, 180 * 2 ** (rng.normal() * .12), 1)], 1) for _ in range(5)); add('fx', flt(x, 1500) * g[:, None] * .035, 234.4, 1, 0, .7)
    for i in range(130): add('fx', box(rng.choice(['A6', 'B6', 'D7', 'E7', 'F#7']), .8, .03 * rng.random()), 236 + 14 * rng.random() ** .8, 1, rng.uniform(-1, 1), 1)
    fx(servo(.8, 260, 380, .06), '26', 6.6, 1, .3); fx(servo(.4, 300, 360, .04), '27a', .8); fx(servo(.4, 300, 360, .04), '28', .3, 1, .1)
    walk('29', .3, 2.8, 6, .5, .4, True); fx(noise(.4, 400, 3000) * env(.4, .12, .2) * .07, '29', 1.4); fx(servo(.7, 280, 380, .05), '29', 6.7, 1, .3)
    for id, t in (('29', 9.32),): fx(clack(.50, 1900), id, t); fx(clack(.40, 2600), id, t + .07); fx(noise(.5, 3000, 9000) * np.exp(-tt(.5) * 12) * .10, id, t + .05, 1, 0, .5)
    fx(servo(.9, 210, 330, .18), '30b', 1.45); [fx(servo(.30, 260 + 60 * (i % 2), 380, .13), '30b', 2.4 + i * .35) for i in range(6)]
# ------------------------------------------------------------- dialogue
def dialogue():
    I = json.load(open(A + '/vo/index.json')); EV = [('n1', 2.0), ('n2', 6.0), ('y1', START['02'] + .6), ('y2', START['02'] + 7.2)]
    for blk in re.split(r"(?=@shot\()", SRC)[1:]:
        id = re.match(r"@shot\('(\w+)'", blk)[1]
        for m in re.finditer(r"say\(vo\('(\w+)'\), ([\d.]+)\)", blk): EV.append((m[1], START[id] + float(m[2])))
    space = {'out': .10, 'lab': .34, 'home': .16}; subs = []; act = np.zeros(N + SR * 12, np.float32)
    for k, t in EV:
        x, sr = sf.read(f'{A}/vo/{k}.wav'); x = resample_poly(x, SR, sr); x = flt(x, 85, 'hp'); x = x + .35 * flt(x, [2500, 5200], 'bp'); r = np.sqrt((x[np.abs(x) > .02] ** 2).mean()); x = np.tanh(x / r * .125 * 1.3) / 1.3
        w = .02 if k[0] == 'n' else space['home'] if t < 50 or 150 <= t < 180 or t >= 280 else space['out'] if t >= 220 else space['lab']; g = 1.0; quiet = {'m15': .92, 'h13': .92, 'm19': .92, 'h16': .95}.get(k, 1); add('vo', x.astype(np.float32), t, quiet, {'h': .10, 'm': -.06}.get(k[0], 0), w); i = int(t * SR); act[max(0, i - 2400): i + len(x) + 4800] = 1; subs.append((t, t + len(x) / SR, k, I[k]['who'], I[k]['text']))
    subs.sort(); json.dump(subs, open(SCR + '/subs.json', 'w'), indent=1); return act
def reverb(x, rt, pre, lo, hi):
    n = int(rt * 1.3 * SR); t = np.arange(n) / SR; out = np.zeros_like(x)
    for c in (0, 1): ir = np.random.default_rng(40 + c).normal(size=n) * np.exp(-6.9 * t / rt) * np.minimum(1, t / .012); ir = flt(flt(ir, hi), lo, 'hp'); ir = np.r_[np.zeros(int(pre * SR)), ir]; ir /= np.sqrt((ir ** 2).sum()); out[:, c] = fftconvolve(x[:, c], ir)[:len(x)]
    return out.astype(np.float32)
def smooth(a, up, dn):
    k = int(.02 * SR); b = a[::k].copy(); y = 0
    for i, v in enumerate(b): y += (v - y) * (1 - np.exp(-.02 / (up if v > y else dn))); b[i] = y
    return np.interp(np.arange(len(a)), np.arange(len(b)) * k, b).astype(np.float32)
if __name__ == '__main__':
    score(); print('score'); sfx(); print('sfx'); act = dialogue(); duck = 1 - .46 * smooth(act, .10, .45)[:, None]; dfx = 1 - .30 * smooth(act, .08, .3)[:, None]
    mus = bus['mus'] + reverb(bus['wet'], 2.6, .02, 180, 6500) * .55; fx = bus['fx'] + reverb(bus['fxw'], 1.7, .012, 150, 7000) * .5; vo = bus['vo'] + reverb(bus['vow'], .8, .008, 220, 6000)
    # section levels of the score
    lv = np.interp(np.arange(len(mus)) / SR, [0, 19.5, 20, 30, 31, 60, 140, 150, 180, 181, 219, 230, 239.8, 240.2, 260, 262, 290, 291, 300], [.95, .95, 1.15, 1.1, 1, .95, 1.0, .82, .85, 1.1, 1.1, 1.1, 1.0, .92, .95, 1.05, 1.05, 1.0, 1.0]).astype(np.float32)[:, None]
    mix = mus * .50 * lv * duck + fx * .85 * dfx + vo * 1.25; mix = mix[:N]; fade = np.ones(N, np.float32); f = int(.5 * SR); fade[-f:] = np.linspace(1, 0, f) ** 1.5; mix *= fade[:, None]
    pk = np.abs(mix).max(1); g = np.minimum(1, .84 / np.maximum(pk, 1e-6)); k = 240; gm = np.minimum.reduceat(g, np.arange(0, N, k)); gm = np.minimum(np.minimum(gm, np.r_[gm[1:], 1]), np.r_[1, gm[:-1]]); y = np.ones_like(gm); s = 1.
    for i, v in enumerate(gm): s = v if v < s else s + (v - s) * .05; y[i] = s
    mix *= np.interp(np.arange(N), np.arange(len(y)) * k, y).astype(np.float32)[:, None]; sf.write(SCR + '/mix_raw.wav', mix, SR, subtype='FLOAT'); [sf.write(f'{SCR}/stem_{n}.wav', q[:N], SR, subtype='FLOAT') for n, q in (('mus', mus * .5 * lv), ('fx', fx * .85), ('vo', vo * 1.25))]; print('peak', np.abs(mix).max())
