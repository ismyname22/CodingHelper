"""Finishing: linear EXR (every 2nd/3rd frame) -> temporal clean-up, motion-vector in-betweens, motion blur, haze, light swarm,
bloom, AgX, grade, titles, grain -> 1920x1080/24.  usage: post.py <shot> [still n,n,n]"""
import sys, os, math, glob, functools, subprocess, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/lib')
os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np, cv2, OpenEXR, PyOpenColorIO as ocio
from PIL import Image, ImageDraw, ImageFont
import swarm; cv2.setNumThreads(1)
SCR = os.environ.get('FILM_SCR', '/tmp/claude-0/s/888709046656/scratchpad'); ASSETS = os.environ.get('FILM_ASSETS', SCR + '/assets'); FR = SCR + '/fr'; OUT = SCR + '/seg'; W, H = (1280, 720) if os.environ.get('PROTO') == '1' else (1920, 1080); F32 = np.float32
SRC = open(os.path.dirname(os.path.abspath(__file__)) + '/shots.py').read()
SHOTS = [(m[1], float(m[2]), int(m[3])) for m in re.finditer(r"@shot\('(\w+)', ([\d.]+), (\d)", SRC) if m[1] != '29p']; DUR = {a: b for a, b, c in SHOTS}; STEP = {a: c for a, b, c in SHOTS}
START = {}; _t = 0
for a, b, c in SHOTS: START[a] = _t; _t += b
EXT = {'03a': 1.0, '03b': 1.0, '23a': .8, '24b': .8, '25': 1.0, '26': .8, '28': .7}
SWARM = {'24b': dict(t0=0, press=0), '25': dict(t0=6), '26': dict(t0=16, form=(-.5, 4.3)), '28': dict(t0=40, stars=1)}
OLD = {'01', '02', '30a', '30b'}
ss = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))
# ---------------------------------------------------------------- reading
@functools.lru_cache(8)
def load(id, f):
    with OpenEXR.File(f'{FR}/{id}/{f:04d}.exr', separate_channels=True) as e: ch = {k: np.nan_to_num(v.pixels.astype(F32), posinf=0, neginf=0) for p in e.parts if 'Noisy' not in p.name() for k, v in p.channels.items()}
    g = lambda *s: next(v for k, v in ch.items() if any(k.endswith(q) for q in s)); C = np.stack([g('Combined.' + c) for c in 'RGB'], -1); h, w = C.shape[:2]
    v = np.stack([g('Vector.X'), g('Vector.Y'), g('Vector.Z'), g('Vector.W')], -1); v[np.abs(v).max(-1) > w * .16] = 0; v[..., [1, 3]] *= -1        # image y points down
    z = g('Depth.Z', 'Depth.V'); return np.clip(C, 0, 200), v, np.where((z > 5.9e4) | (z <= 0), 1e10, z).astype(F32)       # sky: packed files clip it at 6e4
@functools.lru_cache(2)
def frames(id): return sorted(int(os.path.basename(p)[:4]) for p in glob.glob(f'{FR}/{id}/[0-9]*.exr') if '.tmp.' not in p)
@functools.lru_cache(4)
def cam(id): z = np.load(f'{FR}/{id}/cam.npz'); return z['cam'], float(z['expo'])
@functools.lru_cache(4)
def grid(h, w): y, x = np.mgrid[0:h, 0:w].astype(F32); return x, y
def warp(im, dx, dy, interp=cv2.INTER_LINEAR): x, y = grid(*im.shape[:2]); return cv2.remap(im, (x + dx).astype(F32), (y + dy).astype(F32), interp, borderMode=cv2.BORDER_REPLICATE)
# vector pass: XY = previous->current offset (as seen from here), ZW = current->next. SG* fixed by test_vectors.py
SGP, SGN = 1., -1.
def vprev(v): return v[..., :2] * SGP       # where this pixel was one frame earlier, minus here
def vnext(v): return v[..., 2:] * SGN       # where it will be one frame later, minus here
# ---------------------------------------------------------------- temporal clean-up of rendered frames
@functools.lru_cache(6)
def clean(id, f):
    fs = frames(id); i = fs.index(f); C, v, z = load(id, f); lg = np.log1p(C * 4); acc = lg * 1.0; ws = np.ones(z.shape, F32); mu = cv2.blur(lg, (5, 5)); sd = np.sqrt(np.maximum(cv2.blur(lg * lg, (5, 5)) - mu * mu, 0)) * 1.1 + .012
    z5 = np.minimum(z, 1e5); k3 = np.ones((3, 3), np.uint8); edge = lambda q: (cv2.dilate(q, k3) - cv2.erode(q, k3)) > .04 * q + .015; inner = 1 - cv2.GaussianBlur(cv2.dilate(edge(z5).astype(F32), k3), (0, 0), .8)       # silhouettes: keep the renderer's own anti-aliasing
    for j, vv in ((i - 1, vprev(v)), (i + 1, vnext(v))):
        if not 0 <= j < len(fs) or abs(fs[j] - f) > 3: continue
        k = abs(fs[j] - f); D, _, zd = load(id, fs[j]); q = warp(np.log1p(D * 4), vv[..., 0] * k, vv[..., 1] * k, cv2.INTER_CUBIC); zq = warp(np.minimum(zd, 1e5), vv[..., 0] * k, vv[..., 1] * k, cv2.INTER_NEAREST); zz = np.minimum(z, 1e5)
        q = np.clip(q, mu - sd, mu + sd); w = (np.abs(zq - zz) < .04 * zz + .02).astype(F32) * .8 * inner; acc += q * w[..., None]; ws += w
    return np.maximum(np.expm1(acc / ws[..., None]) / 4, 0)
# ---------------------------------------------------------------- in-between frames
def splat(flow, z, k):
    """move flow k frames along itself; nearest surface wins, samples from motion edges (mixed vectors) only count where nothing better lands.
    returns flow at the new position, depth, confidence (1 solid, .02 edge sample, 0 hole)"""
    h, w = z.shape; x, y = grid(h, w); kr = np.ones((3, 3), np.uint8); rough = (np.stack([cv2.dilate(flow[..., c], kr) - cv2.erode(flow[..., c], kr) for c in (0, 1)], -1).max(-1) > np.maximum(.8, .06 * np.hypot(flow[..., 0], flow[..., 1]))); lift = np.where(rough, 1e9, 0).astype(np.float64) + z
    tx = x + flow[..., 0] * k; ty = y + flow[..., 1] * k; F = np.zeros((h * w, 2), F32); Z = np.full(h * w, 1e12, F32); C = np.zeros(h * w, F32); x0 = np.floor(tx).astype(np.int32); y0 = np.floor(ty).astype(np.int32); idx, zz, fl, zo, cf = [], [], [], [], []
    for ox in (0, 1):
        for oy in (0, 1):
            wx = np.abs(1 - ox - (tx - x0)); wy = np.abs(1 - oy - (ty - y0)); m = (wx * wy > .12) & (x0 + ox >= 0) & (x0 + ox < w) & (y0 + oy >= 0) & (y0 + oy < h); idx.append(((y0 + oy) * w + x0 + ox)[m]); zz.append(lift[m]); fl.append(flow[m]); zo.append(z[m]); cf.append(np.where(rough, .02, 1)[m])
    idx, zz, fl, zo, cf = (np.concatenate(q) for q in (idx, zz, fl, zo, cf)); o = np.argsort(-zz, kind='stable'); F[idx[o]] = fl[o]; Z[idx[o]] = zo[o]; C[idx[o]] = cf[o]; F = F.reshape(h, w, 2); Z = Z.reshape(h, w); C = C.reshape(h, w)
    for need in (4, 4, 5):          # close pinholes left by resampling, keep real disocclusions open
        ok = (C > .5).astype(F32); c = cv2.boxFilter(ok, -1, (3, 3), normalize=False, borderType=cv2.BORDER_REPLICATE); m = (C == 0) & (c >= need)
        if not m.any(): break
        s = cv2.boxFilter(F * ok[..., None], -1, (3, 3), normalize=False, borderType=cv2.BORDER_REPLICATE); q = cv2.boxFilter(np.where(ok > 0, Z, 0), -1, (3, 3), normalize=False, borderType=cv2.BORDER_REPLICATE); F[m] = (s / np.maximum(c, 1)[..., None])[m]; Z[m] = (q / np.maximum(c, 1))[m]; C[m] = 1
    return F, Z, C
def unspeck(v, z):
    """drop single near samples of clear glass in front of the far view, otherwise the in-between spreads them"""
    z = np.minimum(z, 1e6).astype(F32); v = np.array(v, F32)
    for r in (5, 5):
        zm = cv2.medianBlur(z, r); m = z < zm * .4; z = np.where(m, zm, z); v = np.where(m[..., None], np.stack([cv2.medianBlur(v[..., c].copy(), r) for c in range(v.shape[-1])], -1), v)
    return v, z
def tween(id, a, b, m):
    ka, kb = m - a, b - m; A, B = clean(id, a), clean(id, b); _, va, za = load(id, a); _, vb, zb = load(id, b)
    if id in EXT and 'PIX' in os.environ: va, za = unspeck(va, za); vb, zb = unspeck(vb, zb)
    Fa, Za, Qa = splat(vnext(va), np.minimum(za, 1e6), ka); Fb, Zb, Qb = splat(vprev(vb), np.minimum(zb, 1e6), kb); ha, hb = Qa == 0, Qb == 0
    Fa[ha] = -Fb[ha]; Fb[hb] = np.where(ha[hb][:, None], 0, -Fa[hb]); occ = (Qa > .5) & (Qb > .5); d = .05 * np.minimum(Za, Zb) + .05; Qa = np.where(occ & (Za > Zb + d), .001, Qa); Qb = np.where(occ & (Zb > Za + d), .001, Qb)
    ca = warp(np.log1p(A * 4), -Fa[..., 0] * ka, -Fa[..., 1] * ka, cv2.INTER_CUBIC); cb = warp(np.log1p(B * 4), -Fb[..., 0] * kb, -Fb[..., 1] * kb, cv2.INTER_CUBIC); wa = ((Qa + 1e-5) * kb / ((Qa + 1e-5) * kb + (Qb + 1e-5) * ka)).astype(F32); wa = np.where((wa > .02) & (wa < .98), cv2.GaussianBlur(wa, (0, 0), .8), wa)[..., None]
    c = np.maximum(np.expm1(ca * wa + cb * (1 - wa)) / 4, 0); return c, np.concatenate([np.where((wa > .5), -Fa, Fb), np.where(wa > .5, Fa, -Fb)], -1), np.minimum(np.minimum(Za, Zb), 1e6)
def frame(id, f):
    """clean linear image, forward velocity (px/frame), depth at local frame f (1-based)"""
    fs = frames(id)
    if f in fs: C, v, z = load(id, f); return clean(id, f), .5 * (vnext(v) - vprev(v)), np.minimum(z, 1e6)
    a = max(q for q in fs if q < f); b = min(q for q in fs if q > f); c, v, z = tween(id, a, b, f); return c, .5 * (v[..., 2:] - v[..., :2]), z
def mblur(C, v, z, shutter=.5, n=9):
    sp = np.hypot(v[..., 0], v[..., 1]); q_ = np.percentile(sp, 99.5)
    if q_ < 1.2: return C
    n = int(np.clip(np.percentile(sp, 99.95) * shutter * .9, 9, 41)) | 1; jit = (np.random.default_rng(int(abs(C[0, 0].sum()) * 1e6) % 9999).random(z.shape, F32) - .5) / (n - 1)
    big = cv2.dilate(sp, np.ones((9, 9), np.uint8)); big = cv2.dilate(big, np.ones((9, 9), np.uint8)); r = 9; s = 4; h, w = z.shape; sm = cv2.resize(v, (w // s, h // s), interpolation=cv2.INTER_NEAREST); ms = np.hypot(sm[..., 0], sm[..., 1]); best = ms.copy(); bv = sm.copy()
    for dy in range(-4, 5, 2):
        for dx in range(-4, 5, 2): q = np.roll(ms, (dy, dx), (0, 1)); m = q > best; best[m] = q[m]; bv[m] = np.roll(sm, (dy, dx), (0, 1))[m]
    vd = cv2.GaussianBlur(cv2.resize(bv, (w, h), interpolation=cv2.INTER_LINEAR), (0, 0), 3); md = np.hypot(vd[..., 0], vd[..., 1]) + 1e-3; acc = C * 1e-1; ws = np.full(z.shape, 1e-1, F32)
    k3 = np.ones((3, 3), np.uint8); sp = cv2.GaussianBlur(cv2.dilate(sp, k3), (0, 0), .8)
    for k in np.linspace(-.5, .5, n):
        kk = k + jit; o = vd * shutter * kk[..., None]; D = warp(C, o[..., 0], o[..., 1]); zs = warp(z, o[..., 0], o[..., 1], cv2.INTER_NEAREST); vs = warp(sp, o[..., 0], o[..., 1]); reach = np.abs(kk) * shutter * md; front = np.clip((z * 1.05 + .03 - zs) / (z * .03 + .02), 0, 1); w_ = front * np.clip(vs * shutter * .5 - reach + 1, 0, 1) + (1 - front) * np.clip(sp * shutter * .5 - reach + 1, 0, 1); acc += D * w_[..., None] + C * (1 - w_[..., None]); ws += 1      # what cannot reach this pixel is replaced by the pixel itself
    return acc / ws[..., None]
# ---------------------------------------------------------------- haze + swarm
def camera(id, f, h, w): c, _ = cam(id); r = c[f - 1]; M = r[:16].reshape(4, 4); return M, r[16] / 36 * w
@functools.lru_cache(4)
def horizon(id):
    f = frames(id)[len(frames(id)) // 2]; C, v, z = load(id, f); h, w = z.shape; M, fl = camera(id, f, h, w); x, y = grid(h, w); d = np.stack([(x - w / 2 + .5) / fl, -(y - h / 2 + .5) / fl, -np.ones_like(x)], -1) @ M[:3, :3].T; el = d[..., 2] / np.linalg.norm(d, axis=-1); m = (z > 1e5) & (el > 0) & (el < .03)
    return np.median(C[m], 0) if m.sum() > 50 else np.array([.5, .4, .35], F32)
def haze(id, f, C, z):
    zm = cv2.medianBlur(np.minimum(z, 1e6).astype(F32), 5); near = z < zm * .4; iso = near & (cv2.boxFilter(near.astype(F32), -1, (3, 3), normalize=False) <= 3); L_ = np.stack([cv2.medianBlur(C[..., c].astype(F32), 5) for c in range(3)], -1); C = np.where(iso[..., None], L_, C); z = np.where(iso, zm, z)
    h, w = z.shape; M, fl = camera(id, f, h, w); x, y = grid(h, w); d = np.stack([(x - w / 2 + .5) / fl, -(y - h / 2 + .5) / fl, -np.ones_like(x)], -1) @ M[:3, :3].T; el = d[..., 2]; sky_ = z > 1e5; hz = horizon(id).astype(F32); wz = M[2, 3] + el * z
    under = sky_ & (el < .0015); C = np.where(under[..., None], hz * .96, C)
    sea = (~sky_) & (wz < -40.5); far = cv2.GaussianBlur((sea * np.clip((z - 120) / 500, 0, 1)).astype(F32), (0, 0), 1.0) * sea; L = np.log1p(C * 4).astype(F32); md = np.stack([cv2.medianBlur(L[..., c], 5) for c in range(3)], -1); dk = sea & (L.sum(-1) < md.sum(-1) * .82); L = np.where(cv2.dilate(dk.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)[..., None] & sea[..., None], md, L); m = sea.astype(F32); q = cv2.GaussianBlur(L * m[..., None], (0, 0), sigmaX=4.0, sigmaY=.9) / (cv2.GaussianBlur(m, (0, 0), sigmaX=4.0, sigmaY=.9) + 1e-4)[..., None]; C = np.maximum(np.expm1(L + (q - L) * (far * .9)[..., None]) / 4, 0)
    k = (1 - np.exp(-np.maximum(z - 60, 0) / 2600)) * EXT[id]; k[z > 1e5] = 0; k = (k * .92)[..., None]; return C * (1 - k) + horizon(id).astype(F32) * k
def lights(id, f, C, z, expo):
    s = SWARM[id]; h, w = z.shape; t = (f - 1) / 24; M, fl = camera(id, f, h, w); Mi = np.linalg.inv(M); add = np.zeros((h * w, 3), F32); warm = np.array([1.0, .56, .22], F32); cyan = np.array([.42, .86, 1.0], F32); rg = np.random.default_rng(5); J = rg.normal(size=(swarm.N, 14, 2)); PH = rg.random((swarm.N, 14)) * 6.283
    x, y = grid(h, w); d = np.stack([(x - w / 2 + .5) / fl, -(y - h / 2 + .5) / fl, -np.ones_like(x)], -1) @ M[:3, :3].T; wz = M[2, 3] + d[..., 2] * z; sea = ((wz < -40.3) | (z > 1e5)).ravel(); zf = z.ravel(); G = 2 ** -expo
    def put(px, py, zc, e, col, mask):
        ok = (zc > .1); px, py, zc, e, col = px[ok], py[ok], zc[ok], e[ok], col[ok]; x0 = np.floor(px - .5).astype(int); y0 = np.floor(py - .5).astype(int); fx = px - .5 - x0; fy = py - .5 - y0
        for ox in (0, 1):
            for oy in (0, 1):
                X, Y = x0 + ox, y0 + oy; m = (X >= 0) & (X < w) & (Y >= 0) & (Y < h); i = (Y * w + X)[m]; vis = (sea[i] if mask else zf[i] > zc[m] * .99); i = i[vis]; q = (e[m] * (fx[m] if ox else 1 - fx[m]) * (fy[m] if oy else 1 - fy[m]))[vis, None] * col[m][vis]
                for c in range(3): add[:, c] += np.bincount(i, q[:, c], h * w).astype(F32)
    sub = (14 if id == '24b' else 5) if 'PIX' not in os.environ else 24
    for k in range(sub):
        tt = t + (k - (sub - 1) / 2) / 24 * .5 / sub; fm = float(ss(*s['form'], tt)) if 'form' in s else 0; tg = s['t0'] + tt; P, B, hot = swarm.state(tg, fm, tt, s.get('stars', 0)); col = warm + (cyan - warm) * np.clip(hot, 0, 1)[:, None] * (hot != 2)[:, None]; col = np.where((hot > 1)[:, None], np.array([1, .40, .10]), col).astype(F32)
        def proj(Q): c = Q @ Mi[:3, :3].T + Mi[:3, 3]; zc = -c[:, 2]; zz = np.maximum(zc, .05); return w / 2 + fl * c[:, 0] / zz, h / 2 - fl * c[:, 1] / zz, zc
        px, py, zc = proj(P); e = B * (3.2 * (fl / 900) ** 1.2 * np.clip(110 / np.maximum(zc, 5), .30, 14)) / sub * G * (.85 + .25 * np.sin(tt * 3 + PH[:, 0])); e = e * (1 + 1.1 * (hot > 0)); put(px, py, zc, e, col, False)
        R = P.copy(); R[:, 2] = -84 - P[:, 2]; px, py, zc = proj(R); e = e * 2.4
        for j in range(0, 14, 2): put(px + J[:, j, 0] * (1.5 + fl * .0035), py + (J[:, j, 1] * .55 - .45 + .25 * np.sin(tt * 2.1 + PH[:, j])) * fl * (.15 if id == '28' else .06), zc, e / 7 * (.6 + .6 * np.sin(tt * 5 + PH[:, j + 1])), col, True)
    if id in ('25', '26'):          # broad glitter path: waves mirror the swarm towards the viewer
        cx = P.mean(0); fm_ = float(ss(*s['form'], t)) if 'form' in s else 0; c_ = cx @ Mi[:3, :3].T + Mi[:3, 3]; X0 = w / 2 + fl * c_[0] / max(1, -c_[2]); far = np.array([cx[0], 9000., -42.]) @ Mi[:3, :3].T + Mi[:3, 3]; yh = h / 2 - fl * far[1] / max(1, -far[2]); m_ = 1500; amt = B.mean() * min(1, max(0, (cx[2] + 5) / 40)); tq = t * 2.2; sc = h / 720
        for g_ in (0, 1, 2):       # three generations of glints fade in and out against each other
            ph = tq + g_ / 3; rr = np.random.default_rng(int(ph) * 3 + g_); fade = math.sin(math.pi * (ph % 1)) ** 2; u = rr.random(m_) ** 1.25; Y = yh + 1 + u * (h - yh); Xs = X0 + rr.normal(size=m_) * w * (.050 + .06 * u) * (1 - .45 * fm_); e_ = 1.5 * amt * G * fade * (1 - .55 * u) * rr.random(m_) ** 2 * (1 + .5 * fm_); ln = (1.2 + 5 * u) * sc
            for q in np.linspace(-1, 1, 7): put(Xs + rr.normal(size=m_) * .25, Y + q * ln, np.full(m_, 1.), e_ * .30 * (1 - .8 * q * q), np.tile(warm, (m_, 1)), True)
    a = add.reshape(h, w, 3); a = a / (1 + .05 * G ** -1 * a.max(-1, keepdims=True)); core = cv2.GaussianBlur(a, (0, 0), .75) * 2.8; glow = cv2.GaussianBlur(a, (0, 0), 3.2) * 3.4 + cv2.GaussianBlur(a, (0, 0), 14) * 5; glow = glow / (1 + .22 / G * glow.max(-1, keepdims=True)); return C + core + glow * .8
# ---------------------------------------------------------------- picture finishing
def bloom(C, amt=.055):
    hi = np.minimum(np.maximum(C - .9, 0), 14); s = cv2.resize(hi, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(s, (0, 0), 2.2) * .5 + cv2.GaussianBlur(s, (0, 0), 8) * .32
    q = cv2.resize(s, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); b += cv2.resize(cv2.GaussianBlur(q, (0, 0), 7) * .30, (s.shape[1], s.shape[0])); b = cv2.resize(b, (C.shape[1], C.shape[0])); return C + b * amt * 6 * np.array([1.0, .93, .88], F32)
@functools.lru_cache(1)
def tone():
    import importlib.util; d = os.path.dirname(importlib.util.find_spec('bpy').origin); p = glob.glob(d + '/**/colormanagement/config.ocio', recursive=True)[0]; c = ocio.Config.CreateFromFile(p); g = ocio.GroupTransform(); g.appendTransform(ocio.ColorSpaceTransform(src='Linear Rec.709', dst=[l for l in c.getLooks() if l.getName() == 'AgX - Medium High Contrast'][0].getProcessSpace()))
    g = ocio.LegacyViewingPipeline(); dt = ocio.DisplayViewTransform(src='Linear Rec.709', display='sRGB', view='AgX'); g.setDisplayViewTransform(dt); g.setLooksOverrideEnabled(True); g.setLooksOverride('AgX - Medium High Contrast'); return g.getProcessor(c).getDefaultCPUProcessor()
@functools.lru_cache(8)
def font(name, size): return ImageFont.truetype(f'{ASSETS}/fonts/{name}.ttf', size)
def text_layer(txt, fnt, size, y, track=0, x=None):
    f = font(fnt, size); im = Image.new('L', (1920, 1080)); d = ImageDraw.Draw(im); ws = [f.getlength(c) + track for c in txt]; X = (1920 - sum(ws) + track) / 2 if x is None else x
    for c, q in zip(txt, ws): d.text((X, y), c, 255, f, anchor='ls'); X += q
    return np.asarray(im, F32) / 255
@functools.lru_cache(16)
def layer(*a): T = text_layer(*a); return T if T.shape[:2] == (H, W) else cv2.resize(T, (W, H), interpolation=cv2.INTER_AREA)
fio = lambda t, a, b, c, d: float(ss(a, b, t) * (1 - ss(c, d, t)))
TITLES = {'03a': [(('TEN YEARS LATER', 'light', 30, 960, 13), (1.1, 1.9, 3.7, 4.3))], '03b': [(('AN ORDINARY TUESDAY', 'title', 82, 300, 26), (.7, 1.8, 4.3, 5.1))], '30b': [(('See you in ten years.', 'serif', 58, 995, 2), (3.95, 4.4, 5.72, 5.98))]}
def gain(id, t):
    """(multiplier, white)"""
    d = DUR[id]; g, w = 1.0, 0.0
    if id == '01': g = float(ss(.2, 1.7, t))
    if id == '02': w = float(ss(d - .5, d, t)) ** 2
    if id == '03a': w = float(1 - ss(0, 1.1, t)) ** 1.6
    if id in ('15b', '18', '28', '22b'): g = 1 - float(ss(d - .55, d - .04, t))
    if id in ('16a', '19a', '29', '23a'): g = float(ss(0, .6, t))
    if id == '29': w = float(np.exp(-((t - 9.38) / .05) ** 2)) * .9 if t < 9.38 else max(.9 * math.exp(-(t - 9.38) / .16), float(ss(9.6, 9.98, t)))
    if id == '30a': w = float(1 - ss(0, .7, t)) ** 1.5
    if id == '30b': g = (1 - .66 * float(ss(3.85, 4.4, t))) * (1 - float(ss(5.3, 5.8, t)))
    return g, w
def finish(id, f):
    C, v, z = frame(id, f); expo = cam(id)[1]; C = mblur(C, np.clip(v, -90, 90).astype(F32), z.astype(F32)); t = (f - 1) / 24
    if id in EXT: C = haze(id, f, C, z)
    if id in SWARM: C = lights(id, f, C, z, expo)
    C = bloom(C * 2 ** expo); g, wh = gain(id, t); C = C * (g ** 2.2) + 0; C = np.ascontiguousarray(np.clip(C, 0, 500), F32); tone().applyRGB(C); C = cv2.resize(C, (W, H), interpolation=cv2.INTER_LANCZOS4); b = cv2.GaussianBlur(C, (0, 0), 1.6); C = C + np.clip((C - b) * .75, -.07, .07); b = cv2.GaussianBlur(C, (0, 0), 28); C = C + (C - b) * .05
    # grade
    L = C @ np.array([.2126, .7152, .0722], F32); L3 = L[..., None]; C = L3 + (C - L3) * (.50 + .50 * ss(.03, .22, L3)).astype(F32)      # film-like: shadows lose colour
    if id in OLD: C = L3 + (C - L3) * .80; C *= np.array([.985, 1.0, 1.02], F32); C = C * .97 + .012
    else: C = L3 + (C - L3) * 1.07; sh = np.clip(1 - L3 * 2.4, 0, 1); hi = np.clip(L3 * 1.8 - .8, 0, 1); C = C + sh * np.array([-.006, .001, .009], F32) + hi * np.array([.010, .002, -.012], F32)
    x, y = grid(H, W); r2 = ((x / W - .5) ** 2 * 1.1 + (y / H - .5) ** 2 * .9); C = C * (1 - .55 * np.clip(r2 - .06, 0, 1))[..., None] ; C = C * (1 - wh) + wh
    for a, k in TITLES.get(id, []):
        q = fio(t, *k)
        if q > 0:
            T = layer(*a); sdw = shadow(*a); C = C * (1 - .30 * q * sdw[..., None]); C = C * (1 - q * T[..., None]) + q * T[..., None] * np.array([1, .985, .95], F32)
    n = np.random.default_rng(int(START[id] * 24) + f); gr = cv2.resize(n.standard_normal((H * 2 // 3, W * 2 // 3), F32), (W, H), interpolation=cv2.INTER_CUBIC); C = C + (gr * (.0125 if id in OLD else .0085) * (.35 + 1.3 * np.sqrt(np.clip(L, 0, 1)) * (1 - .6 * np.clip(L, 0, 1))))[..., None] * (g * (1 - wh)) + (n.random((H, W, 1), F32) - .5) / 255
    return (np.clip(C, 0, 1) * 255 + .5).astype(np.uint8)
@functools.lru_cache(8)
def shadow(*a): return np.clip(cv2.GaussianBlur(layer(*a), (0, 0), 14) * 2.2, 0, 1)
def work(a): return finish(*a)
def encode(id, procs=4, crf=13):
    from multiprocessing import Pool; os.makedirs(OUT, exist_ok=True); N = int(DUR[id] * 24); o = f'{OUT}/{id}.mp4'; p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'fast', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', o + '.tmp.mp4'], stdin=subprocess.PIPE)
    with Pool(procs) as P:
        for im in P.imap(work, [(id, f) for f in range(1, N + 1)], chunksize=6): p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(o + '.tmp.mp4', o); print('SEG', id, N, flush=True)
def fast(id, lim=13):
    """in-between frames whose motion is too quick to interpolate cleanly: these get rendered for real"""
    fs = frames(id); out = []
    for a, b in zip(fs, fs[1:]):
        if b - a < 2: continue
        q = 0
        for f, g in ((a, vnext), (b, vprev)): v = np.nan_to_num(g(load(id, f)[1])); q = max(q, float(np.percentile(np.hypot(v[..., 0], v[..., 1]), 99)))
        if q > lim: out += range(a + 1, b)
    return out
if __name__ == '__main__':
    if sys.argv[2:3] == ['fast']: print('FAST', *fast(sys.argv[1])); sys.exit()
    id = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == 'still':
        for f in sys.argv[3].split(','): Image.fromarray(finish(id, int(f))).save(f'{SCR}/t/p_{id}_{f}.png')
    else: encode(id, int(os.environ.get('PROCS', 4)))
