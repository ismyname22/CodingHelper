"""score + sound design + dialogue mix of the animation-film version. everything hangs on timeline.json (shot starts, lines, cues). -> mix2_raw.wav, subs2.json"""
import sys, json, os, numpy as np, soundfile as sf; os.environ.setdefault('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/toon')
from make_audio import *; import make_audio as A; from lines import L
SCR = A.SCR; TL = json.load(open(SCR + '/timeline.json')); S0 = {k: v['start'] for k, v in TL.items()}; DU = {k: v['dur'] for k, v in TL.items()}; TT = sum(DU.values()); N = int(round(TT * SR)); A.N = N; bus = {k: np.zeros((N + SR * 12, 2), np.float32) for k in ('mus', 'wet', 'fx', 'fxw', 'vo', 'vow')}; A.bus = bus; add = A.add
at = lambda id, t=0.: S0[id] + t; end = lambda id: S0[id] + DU[id]
def cue(id, n, i=0): c = [t for a, t, k in TL[id]['cues'] if a == n]; return S0[id] + c[i]
def ln(id, k): return S0[id] + dict((a, t) for a, t in TL[id]['lines'])[k]
def le(id, k): return ln(id, k) + TL[id]['len'][k]
mid = lambda n: 12 * (int(n[-1]) + 1) + NOTE[n[0]] + (1 if '#' in n else -1 if 'b' in n[1:] else 0)
D_, G_, Bm, A_, Em, F_ = ['D3', 'A3', 'F#4'], ['G2', 'D3', 'B3'], ['B2', 'F#3', 'D4'], ['A2', 'E3', 'C#4'], ['E3', 'B3', 'G4'], ['F#2', 'C#3', 'A3']
def bedp(t0, t1, ch, bar=5.0, g=.42, pn=.30, st=0., cut=1500, step=.45, rnd=0):
    """slow harmony: pad, a few piano notes, optionally strings"""
    i = 0; t = t0
    while t < t1 - .8:
        d = min(bar, t1 - t); ns = ch[i % len(ch)]; chord(pad, ns, t, d - .3, g, .9, .7, v=.5, att=min(1.6, d / 3))
        if pn:
            for q, n in enumerate(ns): add('mus', piano(n, 4.2, pn), t + .15 + q * step, .85, -.2 + .2 * q, .9)
            if d > 3.8 and (i % 2 or rnd): add('mus', piano(mid(ns[2]) + (7 if i % 4 == 1 else 5), 4, pn * .9), t + 2.6, .8, .15, .9)
        if st: chord(strings, ns[1:], t, d - .2, st, .9, .7, v=.5, att=1.5, cut=cut)
        t += bar; i += 1
def groove(t0, t1, lvl=1., bpm=100, arp=True):
    b = 60 / bpm; prog = [['D2', 'D3', 'F#3', 'A3', 'E4'], ['B1', 'B2', 'D3', 'F#3', 'C#4'], ['G1', 'G2', 'B2', 'D3', 'A3'], ['A1', 'A2', 'C#3', 'E3', 'B3']]; k = 0
    while t0 + k * b / 2 < t1 - .05:
        t = t0 + k * b / 2; c = prog[(k // 8) % 4]
        if k % 8 == 0: chord(pad, c[1:4], t, 4 * b - .3, .34 * lvl, .5, .6, v=.45, att=.2, rel=.8, cut=1300)
        if k % 8 in (0, 3, 6): add('mus', bass(c[0], b * .55, .46), t, lvl)
        if k % 4 == 0: add('mus', kick(.42), t, lvl, 0, .05)
        if k % 8 == 4: add('mus', clap(.15), t, lvl, .1, .4)
        add('mus', hat(.10 if k % 2 else .05), t, lvl, .35)
        if arp:
            for q in (0, 1): n = c[[1, 2, 3, 4, 3, 2, 4, 3][(k * 2 + q) % 8]]; add('mus', pluck(mid(n) + 12, .18, 1500 + 1300 * np.sin(t * .5) ** 2), t + q * b / 4, lvl, .6 * (-1) ** (k + q), .35)
        k += 1
def plinky(t0, t1, bpm=96, g=1.):
    b = 60 / bpm; bars = [['D3', 'A3', 'D4', 'F#4'], ['G2', 'D3', 'G3', 'B3'], ['E3', 'B3', 'E4', 'G4'], ['A2', 'E3', 'A3', 'C#4']]; k = 0
    while t0 + k * b / 2 < t1 - .05:
        t = t0 + k * b / 2; c = bars[(k // 8) % 4]; q = k % 8
        if q in (0, 5): add('mus', bass(c[0], b * (1.2 if q == 0 else .6), .30), t, g)
        add('mus', marimba(c[[1, 2, 3, 2, 1, 3, 2, 3][q]], .24 + .06 * (q == 0)), t, g, .35 * (-1) ** k, .3)
        if q in (2, 6): add('mus', pizz(c[2], .24), t, g, -.4, .3)
        k += 1
def big(t0, t1, q=60 / 80, full=1.):
    pg = [(['D2', 'A2', 'F#3', 'A3', 'D4'], ['D5']), (['B1', 'B2', 'F#3', 'D4'], ['F#5']), (['G1', 'G2', 'D3', 'B3', 'D4'], ['G5']), (['A1', 'A2', 'E3', 'C#4', 'E4'], ['E5'])]; i = 0; t = t0
    while t < t1 - 1:
        ns, top = pg[i % 4]; last = t + 4 * q >= t1 - 1; d = 4 * q - .1 if not last else t1 - t; g = (.66 + .03 * min(i, 6)) * full
        if last: ns, top = ['D2', 'A2', 'D3', 'F#3', 'A3', 'D4'], ['F#5']
        chord(strings, ns, t, d, g, .7, .8, v=.55, att=.35, rel=1.4, cut=2600); chord(strings, top, t, d, g * .5, .8, .2, v=.5, att=.6, cut=4000); chord(choir, ns[1:], t, d, .5 * full, .9, .8, att=.7); chord(pad, ns[:2], t, d, .7, .3, .2, v=.6, att=.3)
        for f, o, v in ((41, 0, 1.), (41, 2.5, .6), (62, 3, .5), (78, 3.5, .45)): add('mus', tom(f, v), t + o * q, .85 * full, (o - 2) * .15, .5)
        if not last:
            c = [mid(n) for n in ns[1:]]
            for k in range(16): add('mus', pluck(c[[0, 1, 2, 1, 2, 0, 2, 1][k % 8] % len(c)] + 12, .15, 2800), t + k * q / 4, 1, .6 * (-1) ** k, .5)
        t += 4 * q; i += 1
    for t in np.arange(t0, t1 - 8 * q, 8 * q): wave(lambda n: strings(n, .95, .8, .10, .8, 5000), t, q, 12, .55, .7); wave(piano, t, q, 0, .7, .6, 0, d=2, v=.85); wave(box, t, q, 24, .18, .9)
def chipt(t0, t1, g=1., m=True):
    b = 60 / 138; pr = [['D3', 'F#4', 'A4', 'D5'], ['B2', 'D4', 'F#4', 'B4'], ['G2', 'B3', 'D4', 'G4'], ['A2', 'C#4', 'E4', 'A4']]; mel = [('A5', 0, 1), ('F#5', 1, 1), ('A5', 2, 1), ('F#5', 3, 1), ('B5', 4, 2), ('A5', 6, 1), ('D6', 7, 1), ('E6', 8, 1), ('D6', 9, 1), ('B5', 10, 1), ('A5', 11, 1), ('F#5', 12, 2), ('E5', 14, 1), ('D5', 15, 1)]; k = 0
    while t0 + k * b / 2 < t1 - .02:
        t = t0 + k * b / 2; c = pr[(k // 8) % 4]
        if k % 2 == 0: add('mus', tri(c[0], b * .45, .40), t, g)
        for q in range(2): add('mus', chip(c[1 + (k * 2 + q) % 3], b * .22, .11, .125), t + q * b / 4, g, .45)
        if k % 4 == 0: add('mus', kick(.4), t, g)
        if k % 4 == 2: add('mus', hat(.3, .06), t, g)
        if m and k % 32 == 0: [add('mus', chip(n, d * b * .9, .20, .5), t + o * b, g, -.25, .12) for n, o, d in mel if t + o * b < t1]
        k += 1
def score2():
    # ---- 2026
    bedp(1.0, end('01b'), [Bm, G_, D_, A_], 5.2, .30, .26); wave(box, cue('01b', 'boot') + 1.5, .5, 12, .22, .7)
    bedp(at('02a', .6), at('02b', 1.5), [G_, D_], 4.6, .28, .28); t = cue('02b', 'servo'); wave(box, t + .9, .40, 12, .34, .6, .15)            # it waves ... it falls. silence
    for id, k in (('02c', ('G3', 'D4')), ('03c', ('A3', 'E4'))): add('mus', piano(k[0], 4, .32), cue(id, 'set'), .8, -.1, .8); add('mus', piano(k[1], 4, .30), cue(id, 'set') + .35, .8, .1, .8)
    chord(pad, G_, at('02c', 1), 4, .26, .8, v=.5); chord(pad, A_, at('03c', .2), 3.4, .26, .8, v=.5); wave(box, at('03a', .1), .30, 12, .22, .5); wave(box, at('03b', .05), .28, 14, .20, .5)
    for n, t in (('D4', .8), ('F#4', 1.4), ('A4', 2.0)): add('mus', piano(n, 3.5, .32), at('04a', t), .8, 0, .8)                                    # hope
    chord(pad, Bm, at('04a', 3.4), DU['04a'] - 3.2, .34, .9, v=.5, att=2); add('mus', piano('B2', 5, .34), at('04a', 3.7), .8, 0, .9); add('mus', piano('F#3', 5, .28), at('04a', 6.6), .8, 0, .9)
    bedp(at('04b', .4), at('05b', 1.0), [G_, D_, Em, A_], 4.4, .34, .30, .10); chord(pad, ['B1', 'F#2'], cue('05b', 'click') + .2, 5.5, .30, .8, v=.5, att=2)
    t = cue('06a', 'magic'); wave(box, t + 1.0, .62, 12, .42, .9, .1); wave(box, t + 1.0 + 8 * .62, .62, 12, .26, .9, .1); chord(strings, ['D3', 'A3'], t + 1.2, end('06a') - t + 1, .24, .9, v=.5, att=3, cut=1300); chord(strings, ['F#4', 'D4'], at('06b', .6), 4.4, .26, .9, v=.5, att=1.6, cut=1700)
    bedp(at('06b', 1.6), end('07') - 1.2, [D_, G_, Bm, A_], 4.2, .36, .34, .16); add('mus', swell(2.2, .42), end('07') - 2.4, 1, 0, .5)
    # ---- ten years later
    q = at('08a')
    for ns, t, d in ((['D2', 'A2', 'D3', 'F#3', 'A3'], q + .2, 4), (['G2', 'D3', 'G3', 'B3'], q + 4.2, 2.6), (['D2', 'A2', 'F#3', 'A3', 'D4'], q + 6.8, 3.4), (['A2', 'E3', 'A3', 'C#4'], q + 10.2, 2.6)): chord(strings, ns, t, d, .52, .7, .7, v=.5, att=.9); chord(pad, ns[:3], t, d, .5, .6, v=.45, att=.6)
    wave(piano, q + .9, .72, 0, .9, .7, 0, d=3, v=.55); wave(piano, q + 6.9, .62, 12, .65, .8, .2, d=3, v=.45); add('mus', tom(55, .5), q + .2, 1, 0, .6); add('mus', tom(55, .55), q + 6.8, 1, 0, .6)
    plinky(at('09a', .8), at('10a', .7)); wave(box, at('09a', 1.4), 60 / 96, 12, .16, .5, .3); add('mus', pizz('D3', .5), at('10a', 1.0), 1, 0, .5)               # the sip: everything stops
    for n, t in (('A2', 2.55), ('Bb2', 2.85)): add('mus', pizz(n, .5), at('10a', t), 1, 0, .4)
    plinky(at('10b', .3), ln('10c', 'm3') - .2, 96, .8); [add('mus', pizz(n, .34), le('10c', 'm3') + .1 + i * .16, 1, 0, .5) for i, n in enumerate(('A3', 'G#3', 'G3'))]; [add('mus', pizz(n, .40), le('10c', 'h4') + .2 + i * .15, 1, -.3 + .2 * i, .4) for i, n in enumerate(('D3', 'F#3', 'A3', 'D4'))]
    wave(box, at('10d', 1.3), .38, 12, .24, .9); chord(pad, D_, at('10d', 1.0), 3, .36, .9, v=.5)
    q = at('11'); chord(pad, ['D2', 'A2'], q, 3.2, .6, .6, v=.5, att=1.4); add('mus', swell(2.2, .35), q + .3, 1, 0, .4)
    for i in range(8): t = q + 2.3 + i * .42; add('mus', tom(48 + 2 * i, .38 - .015 * i), t, 1, .5 * (-1) ** i, .7); chord(strings, [['D3', 'F#3', 'A3', 'D4', 'E4', 'F#4', 'A4', 'D5'][i]], t, 6.4 - i * .42, .46, .7, 0, v=.5, att=.3); add('mus', box(['D5', 'F#5', 'A5', 'D6', 'E6', 'F#6', 'A6', 'D7'][i], 2, .20), t, 1, -.5 * (-1) ** i, .8)
    groove(at('11', DU['11'] - 1.9), at('13b', .4), .74, 96); wave(piano, at('12a', 1.0), .625, 0, .5, .5, -.2, d=2, v=.55); wave(piano, at('13a', .5), .625, 12, .42, .6, .2, d=2, v=.45); [add('mus', pizz(n, .34), le('13b', 'm4') + .15 + i * .2, 1, 0, .4) for i, n in enumerate(('A3', 'F#3', 'D3'))]
    # the hologram
    t0, t1 = at('14a', .2), end('14c')
    for i, t in enumerate(np.arange(t0, t1 - 1, 5.2)): ns = (['D3', 'A3', 'E4'], ['B2', 'F#3', 'D4'], ['G2', 'D3', 'A3'], ['A2', 'E3', 'B3'])[i % 4]; d = min(5.0, t1 - t); chord(pad, ns, t, d, .50, .8, .8, v=.5, att=1.4, cut=1600); chord(choir, ns[1:], t, d, .16, .8, .8)
    for t in np.arange(t0, t1, .55): add('mus', box(rng.choice(['D5', 'E5', 'F#5', 'A5', 'B5', 'D6', 'E6', 'F#6']), 2.2, .07 + .05 * rng.random()), t + rng.normal() * .03, 1, rng.uniform(-.8, .8), 1)
    add('mus', swell(1.4, .28), cue('14c', 'holo') - 1.2, 1, 0, .6); add('mus', tom(60, .4), cue('14c', 'holo') + .2, 1, 0, .8)
    groove(at('15a'), at('15d'), .85, 104); add('mus', tom(50, .7), at('15d'), 1, 0, .6); add('mus', swell(1.6, .32), at('15d', .2), 1, 0, .5)
    # first flight
    q = cue('16a', 'magic'); chord(pad, ['D3', 'A3'], at('16a', .3), q - at('16a') + .3, .34, .9, v=.5, att=1.5); chord(strings, ['D3', 'A3', 'D4', 'F#4'], q, end('16a') - q, .36, .9, .7, v=.5, att=1.3); wave(box, q + .4, .5, 12, .30, .9, .2)
    q = at('16b'); r = q + DU['16b']
    for i, t in enumerate(np.arange(q, r - 1, 3.0)): ns = (['D2', 'A2', 'F#3', 'A3', 'D4'], ['G2', 'D3', 'B3', 'D4', 'G4'], ['B2', 'F#3', 'D4', 'F#4'], ['A2', 'E3', 'C#4', 'E4'])[i % 4]; chord(strings, ns, t, 2.95, .54, .8, .8, v=.55, att=.5, cut=2600); chord(pad, ns[:2], t, 2.95, .5, .6, v=.5, att=.4); add('mus', tom(50, .6), t, 1, 0, .6)
    wave(piano, q + .6, .62, 12, .8, .8, .1, d=3, v=.6); wave(lambda n: strings(n, .9, .8, .1, .8, 4600), q + 5.6, .55, 12, .4, .7)
    # it falls: the music simply breaks off
    q = cue('17a', 'sputter'); chord(strings, ['D3', 'A3', 'F#4'], at('17a'), q - at('17a') - .15, .44, .7, .7, v=.5, att=.1, rel=.18); wave(piano, at('17a', .1), .45, 12, .5, .6, 0, d=.8, v=.45) if q - at('17a') > 3 else None
    for i in range(12): t = q + i * .11; add('mus', pizz(62 + [0, 1, 3, 1][i % 4] + i // 3, .16 + .01 * i), t, 1, .4 * (-1) ** i, .3)
    chord(pad, ['B1', 'F#2'], at('17b', 1.4), 4.6, .34, .9, v=.5, att=2.4)
    # on the floor: single notes, much air. it warms up sentence by sentence
    for n, t, v in (('B3', 1.0, .30), ('F#3', 2.6, .24), ('D4', le('18a', 'm10') - at('18a') + .4, .30), ('C#4', le('18a', 'm10') - at('18a') + 1.4, .26)): add('mus', piano(n, 5, v), at('18a', t), .85, 0, 1)
    chord(pad, ['B2', 'F#3'], at('18a', .6), DU['18a'], .24, .9, v=.5, att=3); bedp(at('18b', .4), at('19a', .3), [G_], 6.0, .30, .28)
    add('mus', pizz('D3', .42), cue('19a', 'plop'), 1, .2, .4); chord(pad, Em, at('19a', 1.5), 6, .22, .9, v=.5, att=2)
    bedp(at('19b', .2), at('19c', 0), [D_, G_, Bm], 5.0, .32, .28, .0); bedp(at('19c', .1), ln('19c', 'm12') - .5, [Em, G_], 4.8, .32, .28, .12)
    q = ln('19c', 'm12') + .25; chord(strings, ['D3', 'A3', 'D4', 'F#4'], q, end('19c') - q + .3, .34, .9, .7, v=.5, att=1.8, cut=1700); add('mus', piano('D3', 5, .42), q, .9, 0, .9); add('mus', piano('A3', 5, .36), q + .5, .9, 0, .9); add('mus', piano('F#4', 5, .40), q + 1.0, .9, 0, .9)
    chord(strings, ['G2', 'D3', 'B3', 'D4', 'G4'], at('19d', .2), 2.3, .46, .8, .7, v=.5, att=.4); chord(strings, ['A2', 'E3', 'C#4', 'E4', 'A4'], at('19d', 2.5), DU['19d'] - 2.5, .50, .8, .7, v=.5, att=.4); add('mus', tom(50, .6), at('19d', .4), 1, 0, .6); wave(piano, at('19d', .5), .42, 12, .55, .7, 0, d=2, v=.55)
    plinky(at('20', .1), ln('20', 'm14') - .3, 92, .85); [add('mus', pizz(n, .4), le('20', 'm14') + .15 + i * .18, 1, 0, .4) for i, n in enumerate(('D3', 'C#3', 'C3'))]; plinky(le('20', 'h17') + .1, end('20'), 92, .8)
    q = cue('21a', 'magic'); chord(pad, ['A2', 'E3'], at('21a', .2), q - at('21a'), .3, .9, v=.5, att=1); chord(strings, ['D3', 'A3', 'D4', 'F#4'], q, 3.4, .44, .8, .8, v=.55, att=1.1); chord(strings, ['G2', 'D3', 'B3', 'D4'], q + 3.4, end('21a') - q - 3.4, .46, .8, .8, v=.55, att=.7); wave(piano, q + 1.6, .6, 12, .7, .8, .1, d=3, v=.5)
    q = at('21b')
    for ns, t, d in ((['D2', 'A2', 'F#3', 'A3', 'D4'], 0, 2.9), (['B2', 'F#3', 'D4', 'F#4'], 2.9, 2.7), (['D2', 'A2', 'F#3', 'D4', 'A4'], 5.6, 3.4)): chord(strings, ns, q + t, d, .54, .8, .8, v=.55, att=.7, cut=2600); chord(pad, ns[:2], q + t, d, .5, .6, v=.5)
    wave(piano, q + .3, .56, 0, .75, .8, -.1, d=3, v=.55); add('mus', box('D6', 3, .4), q + 5.62, 1, .2, .9); add('mus', box('A6', 3, .3), q + 5.95, 1, .2, .9)
    # ---- the evening
    chipt(at('22a', .1), ln('22c', 'm17') - .1, .85); chipt(ln('22c', 'm17'), at('23'), .30, False); [add('mus', chip(n, .10, .26, .5), at('23', -.35) + i * .06, 1, 0, .2) for i, n in enumerate(('D5', 'F#5', 'A5', 'D6', 'F#6', 'A6'))]; chipt(at('23', .05), end('23'), .95); [add('mus', chip(n, .13, .2, .5), at('24', .02) + i * .13, 1, 0, .3) for i, n in enumerate(('A5', 'F#5', 'D5'))]
    bedp(at('24', 1.0), end('24') - .6, [D_, G_, Bm, A_], 4.4, .34, .26); [add('mus', pizz(n, .34), le('24', 'h19') + .2 + i * .15, 1, -.3 + .2 * i, .4) for i, n in enumerate(('D3', 'F#3', 'A3', 'D4'))]
    bedp(at('25a', .5), at('25d', 1.6), [Bm, G_, D_, A_, Em, G_], 5.6, .36, .30, .08); q = at('25d', 1.7); chord(pad, ['G2', 'D3', 'B3'], q, le('25d', 'm20') - q + .5, .34, .9, v=.5, att=1.4)
    q = le('25d', 'm20') + .3; chord(strings, ['D3', 'A3', 'D4', 'F#4'], q, end('25d') - q + 1.4, .36, .9, .7, v=.5, att=1.6, cut=1700); add('mus', piano('A4', 5, .42), q + .2, .85, .1, .9); add('mus', piano('B4', 5, .40), q + 1.0, .85, .1, .9); add('mus', piano('D5', 5, .42), q + 1.7, .85, .1, .9)
    wave(box, cue('26a', 'boot') + .9, .32, 12, .36, 1); chord(pad, D_, at('26a', 1.4), 5.4, .34, .9, v=.5)
    q, r = at('26b', .3), ln('26b', 'h23'); bedp(q, r - .2, [G_, D_, Em], 4.8, .32, .26); chord(strings, ['B2', 'F#3', 'D4'], r + .6, 3.0, .30, .9, .7, v=.5, att=1.2, cut=1600); add('mus', piano('F#4', 5, .40), r + .8, .85, 0, .9); add('mus', piano('E4', 5, .36), r + 1.7, .85, 0, .9); q = ln('26b', 'm22'); chord(strings, ['G2', 'D3', 'B3', 'F#4'], q - .2, end('26b') - q + .3, .36, .9, .7, v=.5, att=1.2, cut=1900)
    chord(strings, ['A2', 'E3', 'A3', 'C#4'], at('26c'), DU['26c'] - .4, .36, .9, .7, v=.5, att=.8); [add('mus', pizz(['A3', 'C#4', 'E4', 'A4'][i % 4], .24 + .01 * i), at('26c', .4) + i * .30, 1, .3 * (-1) ** i, .4) for i in range(int((DU['26c'] - .8) / .30))]
    # ---- the gift
    q, r = at('27a', .4), cue('28b', 'press')
    for i, t in enumerate(np.arange(q, r - 1.2, 5.0)): ns = (['D3', 'A3', 'E4'], ['G2', 'D3', 'A3', 'B3'], ['B2', 'F#3', 'D4'], ['A2', 'E3', 'A3', 'D4'])[i % 4]; d = min(4.8, r - .8 - t); chord(strings, ns, t, d, .30, .9, .7, v=.5, att=1.8, cut=1500); chord(pad, ns[:2], t, d, .4, .6, v=.5, att=1.8); add('mus', piano(ns[-1], 4, .30), t + 1.0, .8, .1, .9); add('mus', piano(ns[1], 4, .26), t + 2.3, .8, -.1, .9)
    add('mus', tom(44, .85), r, 1, 0, .9); add('mus', box('A5', 3, .3), r + .06, 1, 0, 1); q = at('29a'); b = at('29b'); chord(pad, ['A1', 'A2'], r + .5, b - r - .5, .5, .5, v=.6, att=2.5); n = int((b - q - .4) / .25)
    for i in range(n): add('mus', pluck(['A3', 'D4', 'E4', 'F#4', 'A4', 'B4'][i % 6], .08 + .16 * i / n, 900 + 2400 * i / n), q + .4 + i * .25, 1, .6 * (-1) ** i, .7)
    for i, nn in enumerate(('A3', 'D4', 'E4', 'A4')): chord(strings, [nn], q + .8 + i * 1.5, b - q - .8 - i * 1.5, .38, .8, 0, v=.45, att=1.8, cut=1800)
    add('mus', swell(3.4, .7), b - 3.4, 1, 0, .5); big(b, end('29c') + .6)
    q = at('30a'); bedp(q + 1.4, ln('30a', 'h29') - .3, [D_, Bm], 4.6, .36, .30, .10); t = ln('30a', 'h29'); chord(strings, ['G2', 'D3', 'B3', 'D4'], t, end('30a') - t, .32, .9, .7, v=.5, att=1.6, cut=1700); bedp(at('30b', .2), end('30b') - .8, [Em, G_, D_], 3.4, .30, .32, .20); wave(piano, le('30b', 'm25') + .3, .5, 0, .5, .9, .1, d=3, v=.4)
    bedp(at('31a', .5), ln('31b', 'm27') - .8, [G_, D_, Bm, A_], 5.2, .32, .28); q = le('31b', 'm27') + .1; chord(strings, ['D3', 'A3', 'D4', 'F#4'], q, end('31b') - q, .40, .9, .7, v=.5, att=1.4, cut=2000); [add('mus', piano(n_, 5, .42), q + t, .9, .1, .9) for n_, t in (('F#4', .1), ('A4', .8), ('D5', 1.5), ('B4', 2.4), ('A4', 3.1))]
    bedp(at('32', .5), end('32') - 1.4, [G_, A_, Bm, D_], 4.0, .34, .32, .18); add('mus', swell(1.8, .3), end('32') - 2.0, 1, 0, .5)
    # ---- 2026. this time it does not fall
    q = at('33a'); bedp(q + .8, end('33a'), [D_], 5, .34, .32); wave(box, cue('33b', 'servo') + 1.0, .42, 12, .34, .8, .1); q = cue('33b', 'wobble'); [add('mus', pizz(n, .22), q + .1 + i * .3, 1, 0, .4) for i, n in enumerate(('A3', 'G#3', 'A3', 'G#3'))]
    q = cue('33b', 'magic'); r = end('33b')
    for ns, t, d in ((['D2', 'A2', 'F#3', 'A3', 'D4'], q, 3.0), (['G2', 'D3', 'B3', 'D4'], q + 3.0, max(1.5, r - q - 3.0))): chord(strings, ns, t, d, .44, .9, .8, v=.5, att=1.0, cut=2200); [add('mus', piano(n, 5, .45), t + i * .07, .85, -.2 + .1 * i, .9) for i, n in enumerate(ns)]
    wave(box, q + .3, .5, 12, .40, .9, .1); wave(piano, q + .3, .5, 0, .6, .9, 0, d=3, v=.45); add('mus', box('D6', 4, .35), min(r - 2.2, q + 5.2), 1, 0, 1)
def voicefx():
    f = lambda x, t, g=1., pan=0., wet=.25: add('fx', x, t, g, pan, wet); fx = lambda x, id, t, g=1., pan=0., wet=.25: f(x, at(id, t), g, pan, wet); C = [(id, n, S0[id] + t) for id in TL for n, t, k in TL[id]['cues']]
    walk = lambda id, a, b, n, v=.6, pan=0., hard=False: [fx(step(v * (.85 + .3 * rng.random()), hard), id, a + (b - a) * (i + .5) / n, 1, pan) for i in range(n)]
    def bedr(a, b, *q): t = at(a); add('fx', bed(end(b) - t + .3, *q), t)
    for a, b in (('01a', '07'), ('33a', '33b')): bedr(a, b, 60, 400, .026); bedr(a, b, 2000, 6000, .002)
    for i in range(16): add('fx', flt(noise(1.6, 150, 900), 500) * env(1.6, .7, .8) * .04, 1 + i * end('07') / 16 + rng.random(), 1, rng.uniform(-.8, .8), .3)
    for a, b, v in (('08a', '08b', .18), ('09a', '10d', .04), ('27a', '28b', .11), ('29a', '29c', .14), ('30a', '31b', .085)): add('fx', waves(end(b) - at(a), v), at(a))
    for a, b in (('11', '21b'), ('25a', '26c')): bedr(a, b, 50, 220, .036); bedr(a, b, 1500, 5200, .0028)
    bedr('22a', '24', 60, 260, .026); bedr('32', '32', 60, 260, .024)
    for i in range(6): t = tt(.5); add('fx', np.sin(2 * np.pi * np.cumsum(1500 + 500 * np.sin(2 * np.pi * 2.3 * t + i)) / SR) * env(.5, .08, .2) * .014 * (1 + np.sin(2 * np.pi * 11 * t)), at('08a', 1.4 + i * 1.7 + rng.random() * .6), 1, rng.uniform(-.8, .8), .9)
    for id, n, t in C:
        if n == 'boot': f(beep(['D5', 'A5'], .09, .07), t); f(clack(.10, 2600), t - .04)
        if n == 'servo': f(servo(.8, 210, 330, .17), t); [f(servo(.17, 260 + 60 * (i % 2), 380, .10), t + 1.0 + i * .27) for i in range(5)]
        if n == 'screw': f(noise(.16, 900, 3800) * env(.16, .02, .08) * .085, t, 1, .15, .15); f(clack(.05, 2400), t + .15, 1, .15, .15)
        if n == 'servo2': f(servo(.30, 240, 390, .10), t)
        if n == 'wobble' and id == '02b': [f(clack(.13 + .03 * i, 520 + 60 * (i % 2)), t + i * .19, 1, .1) for i in range(5)]; f(servo(.9, 300, 520, .09), t)
        if n == 'whimper': f(servo(.55, 430, 230, .09), t); f(beep(['E5', 'C5'], .16, .035), t + .5)
        if n == 'thud': f(thud(.62), t, 1, .1); f(clack(.28, 700), t + .13, 1, .1); f(clack(.15, 900), t + .3, 1, .1); f(beep(['A5', 'F5', 'D5'], .11, .05), t + .15)
        if n == 'pickup': f(noise(.35, 300, 1800) * env(.35, .1, .15) * .07, t)
        if n == 'set': f(clack(.22, 600), t)
        if n == 'mail': f(beep(['E6', 'B6'], .12, .06), t)
        if n == 'paper': f(noise(.16, 900, 6000) * np.exp(-tt(.16) * 22) * .22, t)
        if n == 'click': f(clack(.42, 1500), t); f(clack(.2, 900), t + .05)
        if n == 'shutter': f(clack(.42, 1900), t); f(clack(.34, 2600), t + .07); f(noise(.5, 3000, 9000) * np.exp(-tt(.5) * 12) * .08, t + .05, 1, 0, .5)
        if n == 'door': f(noise(1.9, 60, 700) * env(1.9, .1, .3) * .30, t, 1, 0, .6); f(servo(1.8, 90, 150, .28), t, 1, 0, .6); f(thud(.6), t + 1.8, 1, 0, .8)
        if n == 'power': [f(clack(.30, 420), t + i * .42, 1, 0, 1.1) for i in range(8)]; [f(np.sin(2 * np.pi * 100 * tt(.8)) * env(.8, .01, .6) * .045, t + i * .42, 1, 0, .8) for i in range(8)]
        if n == 'weld': [f(noise(.10, 2500, 11000) * np.exp(-tt(.10) * 40) * .24 * rng.random(), t + i * .15 + .05 * rng.random(), 1, -.2, .5) for i in range(18)]
        if n == 'hum': f(clack(.4, 1700), t - .1); f(np.sin(2 * np.pi * np.cumsum(np.linspace(120, 520, int(1.2 * SR))) / SR) * env(1.2, .5, .5) * .09, t, 1, 0, .8)
        if n == 'spin': d = min(5., end(id) - t); f(drone(d, 185, .11, lambda q: np.clip(.15 + (q / 1.7) ** 1.3 * .85, 0, 1)), t, 1, 0, .3)
        if n == 'magic': f(beep(['D6', 'A6'], .10, .035), t, 1, 0, .9)
        if n == 'holo': q = tt(1.6); f(np.sin(2 * np.pi * np.cumsum(220 + 700 * (q / 1.6) ** 2) / SR) * env(1.6, .4, .5) * .05, t, 1, 0, 1.); [f(beep([m], .05, .035), t + .5 + i * .13, 1, rng.uniform(-.7, .7), .8) for i, m in enumerate(('A5', 'D6', 'E6', 'A6', 'B6', 'D7'))]
        if n == 'fly': d = end(id) - t if id != '21b' else cue('21b', 'set') - t; f(drone(d, 195, .11, lambda q: 1 + .05 * np.sin(q * 1.3)), t, 1, 0, .5)
        if n == 'sputter': d = cue(id, 'crash') - t; f(drone(t - at(id) + .1, 200, .12), at(id), 1, 0, .4); f(drone(d, 200, .17, lambda q: np.clip(1 + .30 * np.sin(2 * np.pi * 7 * q) - .5 * np.clip((q - .8) / 1.2, 0, 1), .2, 2)) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 9 * tt(d))[:int(d * SR)])), t, 1, 0, .3); [f(noise(.07, 2000, 9000) * np.exp(-tt(.07) * 50) * .3, t + i * .17) for i in range(7)]
        if n == 'crash': f(thud(.95), t, 1, 0, .8); f(clack(.8, 620), t, 1, 0, .8); f(clack(.5, 1900), t + .03, 1, 0, .8); f(clack(.4, 900), t + .36, 1, .1, .8); f(clack(.24, 1100), t + .62, 1, .1, .8); [f(clack(.10, 2500 + 400 * i), t + .8 + i * .11, 1, .2, .8) for i in range(4)]
        if n == 'dying': f(drone(2.6, 150, .07, lambda q: np.clip(1 - q / 2.7, .08, 1)), t, 1, 0, .4); f(beep(['D5', 'C5', 'A4'], .3, .04), t + 1.6, 1, 0, .8)
        if n == 'plop': f(thud(.45), t, 1, .2, .5); f(clack(.3, 500), t + .02, 1, .2, .5); f(servo(.5, 420, 240, .06), t - .35, 1, .2)
        if n == 'win': [f(step(.55, True), t + .25 + i * .5, 1, .2) for i in range(9)]; [f(servo(.22, 300 + 80 * (i % 2), 480, .04), t + .1 + i * .25, 1, .2) for i in range(19)]
        if n == 'press': f(clack(.35, 1300), t); f(np.sin(2 * np.pi * 55 * tt(2.2)) * np.exp(-tt(2.2) * 2) * .45, t, 1, 0, .8); f(beep(['D6', 'A6'], .07, .05), t + .12, 1, 0, .8)
        if n == 'wobble': [f(clack(.10, 620), t + .1 + i * .26, 1, .1) for i in range(5)]; f(servo(.6, 330, 230, .10), t)
        if n == 'swarm':
            d = end('29b') + 3 - t; q = tt(d); g = np.clip(q / 6, 0, 1) * np.clip((d - q) / 6, 0, 1); x = sum(np.stack([drone(d, 180 * 2 ** (rng.normal() * .12), 1), drone(d, 180 * 2 ** (rng.normal() * .12), 1)], 1) for _ in range(5)); m_ = min(len(x), len(g)); add('fx', flt(x[:m_], 1500) * g[:m_, None] * .030, t, 1, 0, .7); [add('fx', box(rng.choice(['A6', 'B6', 'D7', 'E7', 'F#7']), .8, .028 * rng.random()), t + 2 + (d - 3) * rng.random() ** .8, 1, rng.uniform(-1, 1), 1) for _ in range(130)]
    walk('05b', 1.8, 5.1, 6, .5, -.3); walk('09a', .1, 3.6, 7, .4, .2); [fx(servo(.18, 300, 420, .03), '09a', .3 + i * .55) for i in range(6)]; fx(noise(.45, 700, 3500) * env(.45, .1, .2) * .09, '10a', 1.1); walk('11', 2, DU['11'], 14, .42, -.1, True); walk('12a', 0, 5, 8, .4, .1, True); walk('12b', 0, 5, 8, .55, .1, True); walk('13a', 0, 5.8, 9, .5, -.3, True)
    for i in range(9): fx(servo(.55, 150 + 90 * rng.random(), 330 + 200 * rng.random(), .085), '12a', i * .56, 1, -.5, .6)
    for i in range(12): fx(servo(.26, 240 + 100 * rng.random(), 520, .09), '15a', i * .32, 1, rng.uniform(-.6, .6), .4); fx(servo(.27, 440 + 130 * (i % 4), 640, .07), '15b', i * .29)
    fx(servo(1.6, 240, 190, .11), '15c', .1); walk('18b', .9, 5.5, 9, .5, .2, True)
    for i in range(int((at('23') - at('22a')) / .15)): add('fx', clack(.04, 2600), at('22a') + i * .15 + rng.random() * .1, 1, rng.choice([-.35, .35]), .2)
    [fx(clack(.05, 3200 + 300 * (i % 3)), '20', .1 + i * .31) for i in range(12)]; fx(servo(.7, 260, 380, .06), '20', 1.6, 1, .3); walk('25a', 3.5, 7, 6, .5, -.2, True); walk('26c', 3.6, DU['26c'], 4, .4, .2, True); walk('32', .3, 2.8, 6, .45, .4)
    for id in ('10b', '14b', '19b', '24', '25c', '26a', '27b', '28b', '30a'): fx(servo(.5, 280, 380, .035), id, .4, 1, .15)
def dialogue2():
    subs = []; act = np.zeros(N + SR * 12, np.float32); rooms = {'out': .09, 'lab': .22, 'home': .12}
    for id in TL:
        n = int(id[:2]); w_ = 'home' if n <= 10 or 22 <= n <= 24 or n >= 32 else 'out' if 27 <= n <= 31 else 'lab'
        for k, t in TL[id]['lines']:
            x, sr = sf.read(f'{SCR}/vo2/final/{k}.wav'); x = resample_poly(x, 2, 1) if sr == 24000 else resample_poly(x, SR, sr); x = flt(x, 80, 'hp'); x = x + .22 * flt(x, [2500, 6000], 'bp'); t = at(id, t); who = L[k][0]; q = {'h16': 1.3, 'h11': 1.3, 'm9': 1.25, 'h28': 1.1, 'm12': 1.0, 'h13': .92, 'h15': .92, 'h23': .92, 'h29': .92, 'm27': .92}.get(k, 1); add('vo', (x * q).astype(np.float32), t, 1, {'H': .10, 'M': -.06}.get(who, 0), .02 if who == 'N' else rooms[w_]); i = int(t * SR); act[max(0, i - 2400): i + len(x) + 4800] = 1; subs.append((round(t, 3), round(t + len(x) / SR, 3), k, who, L[k][1]))
    subs.sort(); json.dump(subs, open(SCR + '/subs2.json', 'w'), indent=1); return act
if __name__ == '__main__':
    score2(); print('score', flush=True); voicefx(); print('sfx', flush=True); act = dialogue2(); duck = 1 - .70 * smooth(act, .16, .7)[:, None]; dfx = 1 - .60 * smooth(act, .08, .3)[:, None]
    mus = bus['mus'] + reverb(bus['wet'], 2.8, .02, 180, 6500) * .58; fx = bus['fx'] + reverb(bus['fxw'], 1.7, .012, 150, 7000) * .5; vo = bus['vo'] + reverb(bus['vow'], .8, .008, 220, 6000)
    k_ = [(0, .95), (at('08a') - .2, .95), (at('08a'), 1.1), (at('11'), .95), (at('16b'), .95), (at('18a'), 1.15), (end('19c'), 1.15), (at('20'), .95), (at('22a'), .72), (at('24'), .8), (at('25a'), 1.1), (end('28b'), 1.1), (at('29b') - .1, 1.0), (at('29b') + .1, .95), (end('29c'), .95), (end('29c') + 2, 1.05), (TT, 1.05)]; lv = np.interp(np.arange(len(mus)) / SR, *zip(*k_)).astype(np.float32)[:, None]
    mix = mus * .50 * lv * duck + fx * .80 * dfx + vo * 1.30; mix = mix[:N]; fade = np.ones(N, np.float32); f = int(.6 * SR); fade[-f:] = np.linspace(1, 0, f) ** 1.5; mix *= fade[:, None]
    pk = np.abs(mix).max(1); g = np.minimum(1, .84 / np.maximum(pk, 1e-6)); k = 240; gm = np.minimum.reduceat(g, np.arange(0, N, k)); gm = np.minimum(np.minimum(gm, np.r_[gm[1:], 1]), np.r_[1, gm[:-1]]); y = np.ones_like(gm); s = 1.
    for i, v in enumerate(gm): s = v if v < s else s + (v - s) * .05; y[i] = s
    mix *= np.interp(np.arange(N), np.arange(len(y)) * k, y).astype(np.float32)[:, None]; sf.write(SCR + '/mix2_raw.wav', mix, SR, subtype='FLOAT'); [sf.write(f'{SCR}/stem2_{n}.wav', q[:N], SR, subtype='FLOAT') for n, q in (('mus', mus * .5 * lv), ('fx', fx * .8), ('vo', vo * 1.3))]; print('peak', np.abs(mix).max(), 'len', N / SR)
