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
    return {'01a': [(('2026', 'light', 40, 1010, 16, 90), (1.0, 1.8, 3.6, 4.4))], '08a': [(('TEN YEARS LATER', 'light', 58, 250, 22), (1.6, 2.5, 4.9, 5.7))], '08b': [(('AN ORDINARY TUESDAY', 'title', 88, 965, 26), (.7, 1.7, d - 1.1, d - .4))],
            '33b': [(('See you in ten years.', 'serif', 70, 690, 2, 150), (d - 3.7, d - 2.9, d - .5, d + 1)), (('Human characters adapted from "Snow" and "Rain"', 'light', 21, 1000, 1, 150), (d - 3.2, d - 2.6, d - .5, d + 1)), (('by Blender Studio (studio.blender.org), CC BY 4.0', 'light', 21, 1032, 1, 150), (d - 3.2, d - 2.6, d - .5, d + 1))]}.get(id, [])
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
# ---- two short inserts, drawn: the letter that says no (04a) and the finish of the race (22c)
def ease_(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def soft_screen(im, k, cx=.5, cy=.5):
    """a flat screen seen close: slow push in, slight tilt, dark edge, faint pixel rows"""
    h, w = im.shape[:2]; s = w / W / k; M = np.array([[s, .010 * s, cx * w - s * W / 2 - .010 * s * H / 2], [-.010 * s, s, cy * h - s * H / 2 + .010 * s * W / 2]], F32); C = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(F32) / 255
    y, x = np.mgrid[0:H, 0:W].astype(F32); r2 = (x / W - .5) ** 2 * 1.5 + (y / H - .5) ** 2 * 1.3; C = C * (.965 + .035 * np.cos(y * math.pi * .667))[..., None]; b = cv2.GaussianBlur(C, (0, 0), 14); C = C * .92 + b * .14; e = np.clip((r2 - .20) / .35, 0, 1)[..., None]; return (C * (1 - e) + cv2.GaussianBlur(C, (0, 0), 5) * e) * (1 - 1.15 * np.clip(r2 - .05, 0, 1))[..., None]
def mail(t):
    from PIL import ImageDraw; im = Image.new('RGB', (2560, 1440), (14, 20, 34)); d = ImageDraw.Draw(im); F = lambda n, s: post.font(n, s)
    d.rounded_rectangle((330, 170, 2230, 1500), 34, fill=(232, 237, 244)); d.rounded_rectangle((330, 170, 2230, 290), 34, fill=(206, 215, 228)); d.rectangle((330, 250, 2230, 290), fill=(206, 215, 228)); [d.ellipse((380 + i * 56, 212, 414 + i * 56, 246), fill=c) for i, c in enumerate(((226, 106, 92), (232, 186, 88), (112, 190, 120)))]
    d.text((420, 350), 'Your application: robotics grant', font=F(FN, 76), fill=(24, 32, 48)); d.text((420, 462), 'From: Selection Committee', font=F(FN, 44), fill=(104, 116, 136)); d.line((420, 545, 2140, 545), fill=(186, 196, 210), width=3)
    d.text((420, 610), 'Dear inventor,', font=F(FN, 58), fill=(44, 54, 72)); d.text((420, 730), 'unfortunately, the answer is no.', font=F(FN, 88), fill=(20, 26, 40)); d.text((420, 880), 'We do not believe that a robot like this', font=F(FN, 58), fill=(44, 54, 72)); d.text((420, 965), 'can become a real friend.', font=F(FN, 58), fill=(44, 54, 72))
    return soft_screen(np.asarray(im), 1.10 + .06 * t, .47, .50) * np.array([.92, .97, 1.0], F32) * .90
def race(t):
    from PIL import ImageDraw; n = 262 + int(t * 24); im = Image.open(f"{os.environ['FILM_ASSETS']}/screens/game/{min(n, 300):04d}.png").convert('RGB').resize((1920, 1080), Image.LANCZOS); d = ImageDraw.Draw(im, 'RGBA'); q = ease_(t / .55); y = int(330 + 260 * q * q); s = .55 + .9 * q; c = int(30 * s)
    d.rectangle((int(960 - 560 * s), y - 3 * c, int(960 - 545 * s), y + int(260 * s)), fill=(240, 240, 240, 255)); d.rectangle((int(960 + 545 * s), y - 3 * c, int(960 + 560 * s), y + int(260 * s)), fill=(240, 240, 240, 255))
    for r in range(3):
        for k, x in enumerate(range(int(960 - 560 * s), int(960 + 560 * s), max(c, 1))): d.rectangle((x, y - 3 * c + r * c, min(x + c, int(960 + 560 * s)), y - 2 * c + r * c), fill=(246, 246, 246, 255) if (k + r) % 2 else (18, 18, 24, 255))
    if t > .45:
        z = ease_((t - .45) / .22); f = post.font(FN, int(150 * (.7 + .3 * z))); T = 'HAMUDI WINS!'; w = d.textlength(T, font=f); d.rounded_rectangle((960 - w / 2 - 60, 170, 960 + w / 2 + 60, 390), 40, fill=(20, 16, 40, int(240 * z))); d.text((960 - w / 2, 188), T, font=f, fill=(255, 150, 40, int(255 * z)))
    return soft_screen(np.asarray(im), 1.02 + .05 * t)
FN = 'light'; INS = {'04a': (1.75, 3.85, mail), '22c': (-1.25, 99, race)}; fin3 = finish2
def finish2(id, f):
    if id in INS:
        a, b, fn = INS[id]; a = a + DUR[id] if a < 0 else a; t = (f - 1) / 24
        if a <= t < b: C = fn(t - a); n = np.random.default_rng(f); return (np.clip(C + (n.random((H, W, 1), F32) - .5) * .008, 0, 1) * 255 + .5).astype(np.uint8)
    return fin3(id, f)
post.finish = finish2; post.DUR = DUR; post.START = START
def work2(a): return finish2(*a)
post.work = work2
if __name__ == '__main__':
    id = sys.argv[1]
    if sys.argv[2:3] == ['fast']: print('FAST', *post.fast(id, 11)); sys.exit()
    if sys.argv[2:3] == ['still']:
        for f in sys.argv[3].split(','): Image.fromarray(finish2(id, int(f))).save(f'{SCR}/t/q_{id}_{f}.png')
    else: post.encode(id, int(os.environ.get('PROCS', 4)), 15)
