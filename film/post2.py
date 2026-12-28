"""finishing of the animation-film version: same reconstruction as post.py (clean-up, in-betweens, motion blur, swarm), brighter and more colourful grade, own titles.
usage: post2.py <shot> [still n,n,n | fast]"""
import os, sys, json, subprocess; os.environ.setdefault('FILM_ASSETS', os.environ.get('FILM_SCR', '/tmp/claude-0/s/888709046656/scratchpad') + '/toon')
import post; from post import *
SCR = post.SCR; post.FR = SCR + '/' + os.environ.get('FRDIR', 'fr2'); post.OUT = SCR + '/' + os.environ.get('SEGDIR', 'seg2')
T2 = SCR + '/timeline.json'; TL = json.load(open(T2)) if os.path.exists(T2) else {}
DUR = {k: v['dur'] for k, v in TL.items()}; START = {k: v['start'] for k, v in TL.items()}
post.EXT = {'08a': 1.0, '08b': 1.0, '27a': .8, '29a': .8, '29b': 1.0, '29c': .8, '31a': .7}
post.SWARM = {'29a': dict(t0=0, press=0), '29b': dict(t0=7), '29c': dict(t0=16, form=(-.5, 4.3)), '31a': dict(t0=40, stars=1)}
W, H = post.W, post.H
def titles(id):
    d = DUR[id]
    return {'01a': [(('2026', 'light', 40, 1010, 16, 90), (1.0, 1.8, 3.6, 4.4))], '08a': [(('TEN YEARS LATER', 'light', 34, 930, 14), (1.6, 2.5, 4.9, 5.7))], '08b': [(('AN ORDINARY TUESDAY', 'title', 86, 300, 26), (.7, 1.7, d - 1.1, d - .4))],
            '33b': [(('See you in ten years.', 'serif', 62, 930, 2), (d - 3.7, d - 2.9, d - .5, d + 1)), (('Human characters adapted from "Snow" and "Rain" by Blender Studio (studio.blender.org), CC BY 4.0', 'light', 20, 1030, 1), (d - 3.2, d - 2.6, d - .5, d + 1))]}.get(id, [])
def gain2(id, t):
    """brightness factor and white flash"""
    d = DUR[id]; g, w = 1., 0.
    if id == '01a': g = float(ss(.1, 1.6, t))
    if id in ('18a', '25a', '27a', '31a'): g = float(ss(0, .8, t))
    if id in ('17b', '24', '26c', '30b', '31b'): g = 1 - float(ss(d - .9, d - .05, t))
    if id == '32': g = float(ss(0, .6, t))
    if id in ('07', '32'): f = d - (.75 if id == '07' else .7); w = float(np.exp(-((t - f) / .05) ** 2)) * .9 if t < f else max(.9 * math.exp(-(t - f) / .16), float(ss(f + .25, d - .04, t)))
    if id in ('08a', '33a'): w = float(1 - ss(0, 1.0, t)) ** 1.6
    if id == '33b': g = (1 - .55 * float(ss(d - 4.0, d - 3.2, t))) * (1 - float(ss(d - .6, d - .1, t)))
    return g, w
K3 = np.ones((3, 3), np.uint8)
def disc(n): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
def tidy(C, z, between):
    """grains in the out-of-focus background next to a silhouette, and dotted outlines in calculated in-between frames"""
    L = np.log1p(np.clip(C, 0, 200) * 4).astype(F32); zz = np.minimum(z, 60).astype(F32); med = lambda q, k: np.stack([cv2.medianBlur(q[..., c], k) for c in range(3)], -1); near = cv2.erode(zz, disc(25)); far = cv2.GaussianBlur((zz > near * 1.35 + .1).astype(F32), (0, 0), .7)
    m5 = med(L, 5); d = np.abs(L - m5).max(-1); w = far * np.clip((d - .015) / .03, 0, 1) * np.clip((.55 - d) / .2, 0, 1); L = L + (m5 - L) * w[..., None]
    if between:
        e = ((cv2.dilate(zz, K3) - cv2.erode(zz, K3)) > .05 * zz + .015).astype(np.uint8); e = cv2.GaussianBlur(cv2.dilate(e, K3).astype(F32), (0, 0), .8); q = med(med(L, 5), 3); L = L + (q - L) * e[..., None]
    return np.maximum(np.expm1(L) / 4, 0)
def punch(C):
    """film contrast with soft shoulder, richer colours in the middle tones, skin protected"""
    C = np.clip(C, 0, 1); L = (C @ np.array([.2126, .7152, .0722], F32))[..., None]; S = L * L * (3 - 2 * L); N = L + (S - L) * .42; C = C * (N / np.maximum(L, 1e-4)) ** .9; s = C.max(-1, keepdims=True) - C.min(-1, keepdims=True); return N + (C - N) * (1 + .26 * np.clip(1 - s * 1.3, 0, 1))
def finish2(id, f):
    C, v, z = post.frame(id, f); C = tidy(C, z, f not in post.frames(id)); expo = post.cam(id)[1]; C = post.mblur(C, np.clip(v, -90, 90).astype(F32), z.astype(F32), .42); t = (f - 1) / 24
    if id in post.EXT: C = post.haze(id, f, C, z)
    if id in post.SWARM: C = post.lights(id, f, C, z, expo)
    C = post.bloom(C * 2 ** expo, .06); g, wh = gain2(id, t); C = C * (g ** 2.2); C = np.ascontiguousarray(np.clip(C, 0, 500), F32); post.tone().applyRGB(C); C = cv2.resize(C, (W, H), interpolation=cv2.INTER_LANCZOS4); b = cv2.GaussianBlur(C, (0, 0), 1.7); C = C + np.clip((C - b) * .85, -.07, .07)
    L3 = (C @ np.array([.2126, .7152, .0722], F32))[..., None]; m = 1.16 - .16 * np.clip(L3 * 1.2 - .5, 0, 1); C = L3 + (C - L3) * m          # clear, friendly colours
    C = punch(C)
    if id[:2] <= '07' or id[:2] == '33': C = C * np.array([1.015, 1.0, .975], F32)
    else: C = C + np.clip(1 - L3 * 2.6, 0, 1) * np.array([-.004, .001, .010], F32) * g
    C = C + .10 * C * (1 - np.clip(C, 0, 1)) ** 2; x, y = post.grid(H, W); r2 = ((x / W - .5) ** 2 * 1.1 + (y / H - .5) ** 2 * .9); C = C * (1 - .30 * np.clip(r2 - .06, 0, 1))[..., None]; C = C * (1 - wh) + wh
    for a, k in titles(id):
        q = post.fio(t, *k)
        if q > 0: T = post.layer(*a); sd = post.shadow(*a); C = C * (1 - .35 * q * sd[..., None]); C = C * (1 - q * T[..., None]) + q * T[..., None] * np.array([1, .985, .95], F32)
    n = np.random.default_rng(int(START.get(id, 0) * 24) + f); C = C + (n.random((H, W, 1), F32) + n.random((H, W, 1), F32) - 1) * .0055
    return (np.clip(C, 0, 1) * 255 + .5).astype(np.uint8)
post.finish = finish2; post.DUR = DUR; post.START = START
def work2(a): return finish2(*a)
post.work = work2
if __name__ == '__main__':
    id = sys.argv[1]
    if sys.argv[2:3] == ['fast']: print('FAST', *post.fast(id, 11)); sys.exit()
    if sys.argv[2:3] == ['still']:
        for f in sys.argv[3].split(','): Image.fromarray(finish2(id, int(f))).save(f'{SCR}/t/q_{id}_{f}.png')
    else: post.encode(id, int(os.environ.get('PROCS', 4)), 15)
