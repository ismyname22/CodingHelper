"""Procedural performance system shared by the human and the robot. All motion is evaluated per frame and baked to keyframes."""
import bpy, os, math, random, numpy as np
from mathutils import Vector, Matrix, Quaternion
FPS = 24
V = Vector
def ease(x): x = max(0., min(1., x)); return x * x * x * (x * (6 * x - 15) + 10)
PIXW = 'PIX' in os.environ; FLIPS = []       # frames in which the body turns past 180 degrees
class Track:
    """keys [(t, value)], eased between keys. value: float or tuple"""
    def __init__(s, keys):
        if not isinstance(keys, list): keys = [(0, keys)]
        s.k = sorted([(k[0], np.atleast_1d(np.array(k[1], float))) for k in keys], key=lambda a: a[0]); s.sc = np.ndim(keys[0][1]) == 0
    def __call__(s, t):
        k = s.k
        if t <= k[0][0]: v = k[0][1]
        elif t >= k[-1][0]: v = k[-1][1]
        else:
            i = max(j for j in range(len(k)) if k[j][0] <= t); a, b = k[i], k[i + 1]; v = a[1] + (b[1] - a[1]) * ease((t - a[0]) / (b[0] - a[0] + 1e-9))
        return float(v[0]) if s.sc else v
def spring(X, f=3.0, z=.75):
    """second-order follow: gives overlap + a little overshoot"""
    X = np.asarray(X, float); y = X[0].copy(); v = np.zeros_like(y); w = 2 * math.pi * f; out = [y.copy()]; n = 4; dt = 1 / FPS / n
    for i in range(1, len(X)):
        for q in range(n):
            tgt = X[i - 1] + (X[i] - X[i - 1]) * (q + 1) / n; a = w * w * (tgt - y) - 2 * z * w * v; v += a * dt; y += v * dt
        out.append(y.copy())
    return np.array(out)
def wob(t, seed, f=.35): return (math.sin(2*math.pi*f*t + seed*1.7) + .6*math.sin(2*math.pi*f*2.13*t + seed*2.9) + .35*math.sin(2*math.pi*f*3.7*t + seed*.7)) / 1.95
def rot(ax, deg): return Matrix.Rotation(math.radians(deg), 3, ax)
def aim(d0, d1): return V(d0).rotation_difference(V(d1)).to_matrix()
def frame(d, n):
    d = V(d).normalized(); n = V(n); n = (n - d * n.dot(d)); n = n.normalized() if n.length > 1e-5 else d.orthogonal().normalized(); return Matrix((d, n, d.cross(n))).transposed()

PIXEL = 1. if os.environ.get('PIX') else 0.      # the new heads look more awake with slightly wider lids
class Actor:
    def __init__(s, rig, kind, dur, seed=1, face=None, head_h=None):
        s.rig, s.kind, s.dur, s.seed = rig, kind, dur, seed; s.face = face or []
        b = rig.data.bones; s.H = {x.name: x.head_local.copy() for x in b}; s.R = {x.name: x.matrix_local.to_3x3() for x in b}; s.par = {x.name: x.parent.name if x.parent else None for x in b}
        s.order = [x.name for x in b]; s.order.sort(key=lambda n: s.depth(n))
        H = s.H; s.hip0 = (H['thigh_l'] + H['thigh_r']) / 2; s.legL = ((H['calf_l'] - H['thigh_l']).length, (H['foot_l'] - H['calf_l']).length)
        s.armL = ((H['lowerarm_l'] - H['upperarm_l']).length, (H['hand_l'] - H['lowerarm_l']).length); s.ank = H['foot_l'].z; s.hw = abs(H['foot_l'].x)
        s.snow = 'snow' in rig; s.toon = 'lidu_l' in H or s.snow; s.eye_h = rig['eye_h'] if 'eye_h' in rig else 1.640 if s.toon else {'human': 1.6376, 'robot': 1.51}[kind]; s.eye_f = {'human': .13, 'robot': .12}[kind]
        s.hf = {}
        for q in 'lr':
            d = (H[f'middle_01_{q}'] - H[f'hand_{q}']).normalized(); lat = H[f'index_01_{q}'] - (H.get(f'pinky_01_{q}') or H[f'ring_01_{q}']); n = d.cross(lat) * (1 if q == 'l' else -1)
            # palm normal must face the body / down in the A pose: flip so that it points inward
            if n.dot(V((-1 if q == 'l' else 1, 0, -.3))) < 0: n = -n
            s.hf[q] = (d, n.normalized(), n.cross(d).normalized())
        s.T = dict(pos=Track((0., 0., 0.)), yaw=Track(0.), crouch=Track(.012), lean=Track(0.), side=Track(0.), twist=Track(0.), shift=Track(0.), look=None, lookw=Track(1.), nod=Track(0.), tilt=Track(0.), turn=Track(0.),
                   shrugl=Track(0.), shrugr=Track(0.), breath=Track(1.), headp=Track(0.), idle=Track(1.))
        s.hand = {'l': None, 'r': None}; s.curl = {'l': Track(.28), 'r': Track(.28)}; s.point = {'l': Track(0.), 'r': Track(0.)}; s.pole = {'l': None, 'r': None}
        s.feet = None; s.steps = None; s.f = {}; s.speech = []; s.blinks = None; s.noblink = False; s.swing = Track(0.); s.eyes_only = Track(.35); s.wrist = 62.; s.thumb = {'l': Track(26.), 'r': Track(26.)}; s.grip = {}
    def depth(s, n):
        d = 0
        while s.par[n]: n = s.par[n]; d += 1
        return d
    def set(s, **k):
        for a, v in k.items(): s.T[a] = Track(v)
        return s
    def hands(s, side, keys, curl=None, pole=None, point=None):
        """keys: [(t, pos|None, fingers_dir, palm_normal)] in world space; None = arm relaxes at the side"""
        s.hand[side] = keys
        if curl is not None: s.curl[side] = Track(curl)
        if pole is not None: s.pole[side] = pole
        if point is not None: s.point[side] = Track(point)
        return s
    def expr(s, **k):
        for a, v in k.items(): s.f[a] = Track(v)
        return s
    def say(s, wav, t0, gain=1.0): s.speech.append((wav, t0, gain)); return s
    def walk(s, pts, t0, t1, step=.62, soft=0.):
        """walk along a polyline; planted feet, no sliding. soft: share of the time spent slowing down at the end"""
        P = [np.array(p[:2], float) for p in pts]; seg = [np.linalg.norm(b - a) for a, b in zip(P, P[1:])]; L = sum(seg)
        def at(d):
            d = max(0, min(L, d)); i = 0
            while i < len(seg) - 1 and d > seg[i]: d -= seg[i]; i += 1
            return P[i] + (P[i + 1] - P[i]) * d / seg[i]
        def dirn(d): v = at(d + .22) - at(d - .22); return v / (np.linalg.norm(v) + 1e-9)
        n = max(2, round(L / step)); T = (t1 - t0) / n
        s.steps = dict(at=at, dirn=dirn, L=L, n=n, T=T, t0=t0, t1=t1, soft=soft); return s
    # ---------------------------------------------------------------- evaluate
    def bake(s):
        N = int(round(s.dur * FPS)) + 1; ts = np.arange(N) / FPS; T = s.T; H = s.H; hum = s.kind == 'human'
        rnd = random.Random(s.seed * 77); st = s.steps
        look = None
        if T['look'] is not None: look = T['look']; gz = None       # gaze is blended as an angle, never as a point in space
        # mouth envelopes
        env = np.zeros(N); wide = np.zeros(N)
        for wav, t0, g in s.speech:
            import soundfile as sf
            a, sr = sf.read(wav); a = a if a.ndim == 1 else a[:, 0]; h = sr // FPS
            for i in range(N):
                k = int((i / FPS - t0) * sr) ; k0 = max(0, k - h // 2); w = a[k0:k0 + h] if k + h > 0 else a[:0]
                if len(w) > 32:
                    r = math.sqrt(float((w ** 2).mean())); env[i] = max(env[i], min(1, r * 9 * g)); sp = np.abs(np.fft.rfft(w * np.hanning(len(w)))); fr = np.fft.rfftfreq(len(w), 1 / sr); b1 = sp[(fr > 300) & (fr < 900)].sum(); b2 = sp[(fr > 1600) & (fr < 3200)].sum(); wide[i] = np.clip(b2 / (b1 + 1e-6) * 1.3 - .35, -1, 1) * min(1, r * 14)
        env = np.convolve(np.pad(env, 1, mode='edge'), [.22, .56, .22], 'valid'); wide = np.convolve(np.pad(wide, 1, mode='edge'), [.25, .5, .25], 'valid')
        on = env > .08
        if on.sum() > 8:       # use the voice's own range: its brightest sounds spread the lips, its darkest ones round them
            lo, mid, hi = np.percentile(wide[on], [12, 50, 88]); wide = np.where(on, np.clip((wide - mid) / max(hi - lo, .05) * 1.5, -1, 1) * np.clip(env * 2.2, 0, 1), 0); wide = np.convolve(np.pad(wide, 1, mode='edge'), [.22, .56, .22], 'valid')
        talk = np.convolve(env, np.ones(9) / 9, 'same')
        # blinks
        bl = np.zeros(N); times = s.blinks
        if times is None:
            times = []; t = rnd.uniform(.5, 2.2)
            while t < s.dur: times.append(t); t += rnd.uniform(1.8, 4.6) if rnd.random() > .15 else .32
        if not s.noblink:
            for t in times:
                for i, tt in enumerate(ts): d = (tt - t) * FPS; bl[i] = max(bl[i], np.interp(d, [-2, 0, 1, 4], [0, 1, 1, 0]))
        sac = [];  c = np.zeros(2); nx = 0
        for t in ts:
            if t >= nx: c = np.array([rnd.gauss(0, 1.3), rnd.gauss(0, .8)]); nx = t + rnd.uniform(.35, 1.6)
            sac.append(c.copy())
        hs = {q: s.hand_track(q, ts) for q in 'lr'}
        Q = {n: np.zeros((N, 4)) for n in s.order}; loc = np.zeros((N, 3)); rootp = np.zeros((N, 3)); rooty = np.zeros(N); prevq = {}; eyekeys = {k: np.zeros(N) for k in ('lookx', 'lookz')}
        lagc = None; lids = np.zeros(N)
        s.world = {k: [] for k in ('hand_l', 'hand_r', 'head')}
        for i, t in enumerate(ts):
            idl = T['idle'](t); br = T['breath'](t) * math.sin(2 * math.pi * t * .27 + s.seed); p = V(T['pos'](t)); yaw = T['yaw'](t); G = {}; walkw = 0; bob = 0; sway = 0; ph = 0
            feet = None
            if st:
                u = (t - st['t0']) / (st['t1'] - st['t0']); 
                prog = max(0, min(1, u)); so = st['soft']
                if so: v_ = 2 / (2 - so); prog = v_ * prog if prog < 1 - so else 1 - v_ * (1 - prog) ** 2 / (2 * so)
                d = prog * st['L']; q = st['at'](d); p = V((q[0], q[1], p.z)); dv = st['dirn'](d); yw = math.degrees(math.atan2(dv[0], -dv[1])); 
                if 0 <= u <= 1: walkw = min(1, u * st['n'] / .8, (1 - prog) * st['n'] / .8)
                yaw = yw + yaw; ph = prog * st['n']; sw = math.sin(math.pi * ph)
                bob = -.018 * walkw * math.cos(2 * math.pi * ph) - .012 * walkw; sway = .018 * walkw * math.sin(math.pi * (ph))
                feet = s.feet_at(st, prog, yaw, (t - st['t1']) / .5 if PIXW else 0)
            Ry = rot('Z', yaw); fwd = Ry @ V((0, -1, 0)); rt = Ry @ V((1, 0, 0))
            lean = T['lean'](t) + 2.5 * walkw; side = T['side'](t); tw = T['twist'](t); sh = T['shift'](t) + (.011 * wob(t, s.seed, .13) + .006 * talk[i] * wob(t, s.seed + 17, .5)) * idl
            swing = walkw * math.sin(math.pi * ph) if st else 0
            pelR = rot('Y', side * .25 + sway * 60 + sh * 40) @ rot('X', lean * .30) @ rot('Z', -swing * 5)
            hz = s.hip0.z - T['crouch'](t) - .012 + bob
            hip = V((sh + sway, .0 + (lean * .0016), hz))          # actor-local
            G['Root'] = Matrix.Identity(3); G['pelvis'] = pelR
            sp = lambda w, k: rot('Z', tw * w + swing * 5 * k) @ rot('Y', side * w - sh * 40 * w - sway * 50 * w) @ rot('X', lean * w * .7 + br * 1.05 * k + (1.0 * wob(t, s.seed + 3, .11) + 2.2 * talk[i] * wob(t, s.seed + 19, .62)) * idl * k)
            G['spine_01'] = pelR @ sp(.25, .3); G['spine_02'] = G['spine_01'] @ sp(.35, .5); G['spine_03'] = G['spine_02'] @ sp(.40, .8)
            if i == 0 or lagc is None: lagc = G['spine_03'].to_quaternion()
            # head aim
            base = G['spine_03']; hl = V((0, 0, 0)); ey = ez_ = 0
            hp = hip + pelR @ (H['spine_01'] - s.hip0) + G['spine_01'] @ (H['spine_02'] - H['spine_01']) + G['spine_02'] @ (H['spine_03'] - H['spine_02']) + G['spine_03'] @ (H['head'] - H['spine_03'])
            tk = talk[i] * 1.0
            nod = T['nod'](t) + tk * 2.6 * wob(t, s.seed + 9, 1.1) + 1.3 * wob(t, s.seed + 5, .19) * idl; tilt = T['tilt'](t) + tk * 1.8 * wob(t, s.seed + 11, .7) + 1.3 * wob(t, s.seed + 6, .15) * idl; turn = T['turn'](t) + tk * 2.0 * wob(t, s.seed + 13, .8) + 1.1 * wob(t, s.seed + 7, .13) * idl
            if look is not None:
                e0 = hp + base @ V((0, -s.eye_f, s.eye_h - H['head'].z)); w = T['lookw'](t); E0 = p + Ry @ e0; fwd = Ry @ V((0, -1, 0)); by = math.degrees(math.atan2(fwd.x, -fwd.y)); wr_ = lambda a: (a + 180) % 360 - 180
                ks = look.k; n0 = max([j for j in range(len(ks)) if ks[j][0] <= t] or [0]); n1 = min(n0 + 1, len(ks) - 1); q_ = ease((t - ks[n0][0]) / (ks[n1][0] - ks[n0][0] + 1e-9)) if n1 > n0 else 0.; an = []
                for n_ in (n0, n1): dv = V(ks[n_][1]) - E0; an.append((wr_(math.degrees(math.atan2(dv.x, -dv.y)) - by), math.degrees(math.atan2(dv.z, math.hypot(dv.x, dv.y)))))
                wy = an[0][0] + (an[1][0] - an[0][0]) * q_ + by; wp_ = an[0][1] + (an[1][1] - an[0][1]) * q_; nw = np.array([wy, wp_])
                if gz is None: gz = [[nw.copy(), np.zeros(2), 2 * math.pi * 6.0, .9], [nw.copy(), np.zeros(2), 2 * math.pi * 2.3, .85]]; pr_ = nw.copy()
                nw[0] = pr_[0] + wr_(nw[0] - pr_[0])
                for g_ in gz:
                    for q__ in range(4): tq_ = pr_ + (nw - pr_) * (q__ + 1) / 4; g_[1] += (g_[2] ** 2 * (tq_ - g_[0]) - 2 * g_[3] * g_[2] * g_[1]) / FPS / 4; g_[0] += g_[1] / FPS / 4
                pr_ = nw; eo = s.eyes_only(t); y_, p_ = wr_(gz[0][0][0] - by), gz[0][0][1]; yh, ph_ = wr_(gz[1][0][0] - by), gz[1][0][1]; FLIPS.append((s.kind, i + 1)) if abs(gz[1][0][0] - by) > 180 else None      # eyes arrive first, the head follows
                hy, hpz = np.clip(yh * (1 - eo * .6), -72, 72) * w, np.clip(ph_ * (1 - eo), -42, 38) * w; ey, ez_ = np.clip(y_ * w - hy, -26, 26), np.clip(p_ * w - hpz, -20, 20)
                HG = rot('Z', hy + turn) @ rot('X', -hpz + nod) @ rot('Y', tilt)
            else: HG = base @ rot('Z', turn) @ rot('X', nod) @ rot('Y', tilt); 
            G['head'] = HG; qa, qb = base.to_quaternion(), HG.to_quaternion(); G['neck_01'] = qa.slerp(qb, .45).to_matrix()
            # forward kinematics
            pos = {'pelvis': hip + pelR @ (H['pelvis'] - s.hip0)}; pos['Root'] = V((0, 0, 0))
            def fk(n): pr = s.par[n]; pos[n] = pos[pr] + G[pr] @ (H[n] - H[pr])
            for n in ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'head'): fk(n)
            for q, sg in (('l', 1), ('r', -1)):
                fk(f'clavicle_{q}'); shr = T['shrug' + q](t)
                A, Bn, C = f'upperarm_{q}', f'lowerarm_{q}', f'hand_{q}'; a, b = s.armL
                w, wp, wd, wn = [x[i] for x in hs[q]]
                chest = G['spine_03']; reach = (Ry.transposed() @ (V(wp) - p)) if w > 0 else V()
                lift = max(0, (reach.z - (pos[f'clavicle_{q}'].z)) / .45) * w if w > 0 else 0
                G[f'clavicle_{q}'] = chest @ rot('Y', -sg * (shr * 14 + min(1, lift) * 16 + br * .8)); fk(A); S = pos[A]
                rest = S + chest @ V((sg * (.105 if hum else .10), -.055 - .5 * abs(0), -(a + b) * .955)) + V((0, (-.20 if q == 'l' else .20) * swing * (1 if st else 0) + 0.0, .02 * abs(swing) + .004 * br)) + V((.008 * wob(t, s.seed + sg, .12), .010 * wob(t, s.seed + 2 * sg, .14), 0)) * idl
                
                if 0 < w < 1:
                    r0, r1 = rest - S, reach - S; n0, n1 = r0.normalized(), r1.normalized(); k_ = max(0, .75 - n0.dot(n1)) * 4 * w * (1 - w) * .62; dr = n0.lerp(n1, w) + (chest @ V((sg * .85, -.55, 0))) * k_; dr = dr.normalized() if dr.length > .05 else (chest @ V((sg, 0, 0))); tg = S + dr * (r0.length * (1 - w) + r1.length * w) * (1 - .10 * 4 * w * (1 - w))
                else: tg = reach if w >= 1 else rest
                dv = tg - S; L = min(dv.length, (a + b) * .9985); dn = dv.normalized(); tg = S + dn * L
                pl = s.pole[q]; pole = V(pl) if pl else V((sg * .55, .75, -.45)); pole = V((pole.x if pl is None else pole.x, pole.y, pole.z))
                pole = (V((sg * .25, 1, 0))).lerp(pole, w) if hum or True else pole
                pole = chest @ pole; pole = (pole - dn * pole.dot(dn)).normalized()
                ca = max(-1, min(1, (a * a + L * L - b * b) / (2 * a * L))); E = S + dn * a * ca + pole * a * math.sqrt(1 - ca * ca)
                d1, d2 = (E - S).normalized(), (tg - E).normalized(); r1, r2 = (H[Bn] - H[A]).normalized(), (H[C] - H[Bn]).normalized()
                bendn = d1.cross(d2); ref = bendn if bendn.length > .02 else pole.cross(d1)
                h0 = r1.cross(r2); h0 = h0 if h0.length > .02 else V((sg * .5, 1, 0)).cross(r1)
                # hinge axis consistent
                G[A] = frame(d1, ref) @ frame(r1, h0).transposed(); G[Bn] = frame(d2, ref) @ frame(r2, h0).transposed()
                # hand
                fd, fn, fx = s.hf[q]; HD0 = frame(fd, fn)
                rel_d = d2; rel_n = chest @ V((-sg, .15, 0)); wantd = (Ry.transposed() @ V(wd)); wantn = (Ry.transposed() @ V(wn))
                Gr = frame(rel_d, rel_n) @ HD0.transposed(); Gt = frame(wantd, wantn) @ HD0.transposed() if w > 0 else Gr
                G[C] = Gr.to_quaternion().slerp(Gt.to_quaternion(), w).to_matrix()
                hd = G[C] @ fd; ang_ = math.degrees(hd.angle(d2)); lim = s.wrist
                if ang_ > lim: G[C] = Quaternion(hd.cross(d2).normalized(), math.radians((ang_ - lim) * .85)).to_matrix() @ G[C]
                # split wrist twist into the forearm
                qf = G[Bn].to_quaternion(); rel = qf.inverted() @ G[C].to_quaternion(); ax = r2; tw_ = Quaternion((rel.w, *(ax * V((rel.x, rel.y, rel.z)).dot(ax)))); 
                if tw_.magnitude > 1e-4: tw_.normalize(); G[Bn] = (qf @ Quaternion().slerp(tw_, .55)).to_matrix()
                pos[Bn] = E; pos[C] = tg
                cu, pt = s.curl[q](t), s.point[q](t)
                xax = fx
                for fi, nm in enumerate(('index', 'middle', 'ring', 'pinky')):
                    if f'{nm}_01_{q}' not in H: continue
                    c = cu * (1 + .10 * fi) + .02 * wob(t, fi + s.seed, .2) * idl
                    if nm == 'index': c = c * (1 - pt)
                    else: c = c + (1.0 - c) * pt
                    g = G[C]
                    axis = (fd.cross(fn)).normalized()
                    for k, m in enumerate((62, 82, 58)):
                        g = g @ Matrix.Rotation(math.radians(m * c), 3, axis); G[f'{nm}_0{k+1}_{q}'] = g
                g = G[C]; axis = (fd.cross(fn)).normalized(); tax = (axis * .55 + fd * (.8 * sg * -1) * -1 * (1 if q == 'l' else 1)).normalized() if False else axis
                gg = g @ Matrix.Rotation(math.radians(26 * cu + 14 * pt), 3, (fd * (1 if (fd.cross(fn)).dot(fx) > 0 else -1)) ) ; 
                if (hum or getattr(s, 'padgrip', None)) and s.thumb[q]:
                    t0 = (H[f'thumb_03_{q}'] - H[f'thumb_01_{q}']).normalized(); gg = gg @ Matrix.Rotation(math.radians(s.thumb[q](t)), 3, t0.cross(fd).normalized())       # resting thumb lies along the hand
                if getattr(s, 'padgrip', None): t0 = (H[f'thumb_03_{q}'] - H[f'thumb_01_{q}']).normalized(); gg = Matrix.Rotation(math.radians(s.padgrip[q](t)) * (1 if (g @ fd).cross(g @ fn).dot(g @ t0) > 0 else -1), 3, (g @ fd).normalized()) @ gg      # thumb comes over the top of the pad
                for k, m in enumerate((14, 34, 40)): gg = gg @ Matrix.Rotation(math.radians(m * min(1, cu + .3 * pt)), 3, axis); G[f'thumb_0{k+1}_{q}'] = gg
                # legs
                th, ca_, fo = f'thigh_{q}', f'calf_{q}', f'foot_{q}'; fk(th); a, b = s.legL; S = pos[th]
                pitch = 0; fy = 0
                if feet: ft, fyaw, pitch = feet[q]; ft = Ry.transposed() @ (V(ft) - V((p.x, p.y, 0))); ft = V((ft.x, ft.y, ft.z + s.ank - p.z)); fy = fyaw - yaw
                elif s.feet and s.feet.get(q) is not None:
                    fx_ = s.feet[q]; fx_ = fx_(t) if callable(fx_) else fx_; ft = Ry.transposed() @ (V(fx_[:3]) - p); ft.z += s.ank; fy = (fx_[3] if len(fx_) > 3 else yaw) - yaw; pitch = fx_[4] if len(fx_) > 4 else 0
                else: ft = V((sg * (s.hw * .80 + .0), H[fo].y - s.hip0.y, s.ank)); fy = sg * 7
                RF = rot('Z', fy) @ rot('X', pitch)
                dv = ft - S; L = min(dv.length, (a + b) * .9992); dn = dv.normalized(); tg = S + dn * L; pole = RF @ V((sg * .06, -1, .15)); pole = (pole - dn * pole.dot(dn)).normalized()
                cc = max(-1, min(1, (a * a + L * L - b * b) / (2 * a * L))); K = S + dn * a * cc + pole * a * math.sqrt(1 - cc * cc)
                r1, r2 = (H[ca_] - H[th]).normalized(), (H[fo] - H[ca_]).normalized(); d1, d2 = (K - S).normalized(), (tg - K).normalized()
                G[th] = frame(d1, pole) @ frame(r1, V((0, -1, 0))).transposed(); G[ca_] = frame(d2, pole) @ frame(r2, V((0, -1, 0))).transposed(); G[fo] = RF; G[f'ball_{q}'] = rot('Z', fy) @ rot('X', pitch if pitch < 0 else pitch * .15)
            lids[i] = ez_ + sac[i][1]
            if hum:
                sy, sz = sac[i]
                for q in 'lr': G['eye_' + q] = HG @ rot('Z', ey + sy) @ rot('X', -(ez_ + sz))
                if s.toon:
                    f_ = lambda k: s.f[k](t) if k in s.f else 0.
                    for q, sg in (('l', 1), ('r', -1)):
                        U = q.upper(); hp_ = np.clip(f_('happy'), 0, 1); c_ = np.clip(max(bl[i], f_('blink' + U), hp_), 0, 1); sq = f_('squint') + f_('squint' + U); sm_ = np.clip(f_('smile'), 0, 1); w_ = f_('eyewide') + .55 * (1 - .6 * abs(np.clip(f_('sad'), 0, 1))) * PIXEL; sd_, an_ = f_('sad'), f_('angry')
                        o_u = -31 + 12 * sq + 3 * sm_ - 13 * w_ + 6 * sd_ + 8 * an_ - np.clip(ez_ + sz, -18, 14) * .75; o_l = 43 - 13 * sq - 11 * sm_ + 4 * w_ - np.clip(ez_, -12, 12) * .3; m_ = 14 - 16 * hp_
                        ro = sg * (13 * sd_ - 14 * an_) * (1 - c_)
                        G['lidu_' + q] = HG @ rot('Y', ro) @ rot('X', o_u + (m_ - o_u) * c_); G['lidl_' + q] = HG @ rot('X', o_l + (m_ - o_l) * c_)
            else: eyekeys['lookx'][i] = np.clip((ey + sac[i][0]) / 20, -1, 1); eyekeys['lookz'][i] = np.clip((ez_ + sac[i][1]) / 16, -1, 1)
            # to local quaternions
            for n in s.order:
                g = G.get(n); pr = s.par[n]
                if g is None: g = G[n] = G[pr] if pr else Matrix.Identity(3)
                gp = G[pr] if pr else Matrix.Identity(3); q = (s.R[n].transposed() @ gp.transposed() @ g @ s.R[n]).to_quaternion()
                if n in prevq and prevq[n].dot(q) < 0: q = -q
                prevq[n] = q.copy(); Q[n][i] = q
            loc[i] = s.R['pelvis'].transposed() @ (pos['pelvis'] - H['pelvis']); rootp[i] = p; rooty[i] = math.radians(yaw)
            for q in 'lr': s.world['hand_' + q].append((p + Ry @ pos['hand_' + q], Ry @ G['hand_' + q]))
            s.world['head'].append((p + Ry @ pos['head'], Ry @ HG))
        fr = np.arange(N) + 1.
        rig = s.rig; rig.animation_data_clear(); act = bpy.data.actions.new(rig.name + 'A'); rig.animation_data_create(); rig.animation_data.action = act
        fc = Curves(rig, act)
        for n in s.order:
            rig.pose.bones[n].rotation_mode = 'QUATERNION'
            for k in range(4): fc.add(f'pose.bones["{n}"].rotation_quaternion', k, fr, Q[n][:, k])
        for k in range(3): fc.add('pose.bones["pelvis"].location', k, fr, loc[:, k]); fc.add('location', k, fr, rootp[:, k])
        rooty = np.unwrap(rooty); fc.add('rotation_euler', 2, fr, rooty)
        # face
        X = {k: np.array([tr(t) for t in ts]) for k, tr in s.f.items()}; z = np.zeros(N); g = lambda k: X.get(k, z).copy()
        if s.toon:
            sm = g('smile') * (1 - .35 * np.clip(talk * 2, 0, 1)); K = dict(smile=sm, open=np.clip(env * 1.05 + g('open'), 0, 1.25), wide=np.clip(g('wide') + np.maximum(0, wide) * .9, 0, 1.2), pucker=np.clip(g('pucker') + np.maximum(0, -wide) * .9 * (env > .05), 0, 1.2), sad=g('sad') * .8 + g('mouthsad'), press=g('press'), lop=g('lop'))
            acc = talk * .5 * np.array([max(0, wob(t, s.seed + 21, .6)) for t in ts])
            if s.snow:
                hp = np.clip(g('happy'), 0, 1); dn = np.clip(-(lids + 2.) / 44, -.25, .38)
                for q in 'LR': c = np.clip(np.maximum(bl, g('blink' + q)), 0, 1); K['happy' + q] = hp * (1 - c); K['blink' + q] = np.clip(c + (np.maximum(dn, 0) + .11) * (1 - c) + .22 * hp * (1 - c), 0, 1); K['squint' + q] = np.clip(g('squint') + g('squint' + q) + .30 * sm + .3 * g('sad'), 0, 1.2) * (1 - c); K['wide' + q] = np.clip(g('eyewide') + np.maximum(-dn, 0) * 1.2, 0, 1.3) * (1 - c)
                X.setdefault('browIn', np.zeros(N)); X['browIn'] = X['browIn'] * .8 + .10 * (1 - np.clip(g('angry') + g('browDn'), 0, 1)); X['browUp'] = g('browUp') + .10; K['open'] = K['open'] * .72; K['sad'] = g('sad') * .9 + g('mouthsad'); K['smile'] = np.clip(K['smile'], 0, 1.15)
            for q in 'LR': K['browUp' + q] = g('browUp') + g('browUp' + q) + acc + g('eyewide') * .5; K['browIn' + q] = g('browIn') + g('sad') * .9; K['browDn' + q] = g('browDn') + g('angry') + g('browDn' + q)
        elif hum:
            K = {k: g(k) for k in X}; op = g('open') + env * .33; K['open'] = op; K['wide'] = g('wide') + np.maximum(0, wide) * .5; K['pucker'] = g('pucker') + np.maximum(0, -wide) * .75 * (env > .05); K['upper'] = g('upper') + env * .20; K['part'] = g('part') + env * .22
            K['press'] = g('press')
            sm = g('smile') * (1 - .45 * np.clip(talk * 2.2, 0, 1)); K['smile'] = sm      # nobody speaks through a full grin
            for q in 'LR':
                K['blink' + q] = np.maximum(np.maximum(g('blink' + q), np.clip(-lids / 22, 0, 1) * .24), bl * 1.0); K['squint' + q] = g('squint' + q) + g('squint') + sm * .16
                for e in ('browUp', 'browIn', 'browDn', 'wide_'): 
                    if e in X: K[e.rstrip('_') + q] = K.get(e + q, z) + X[e]
                K['browUp' + q] = K.get('browUp' + q, z) + talk * .22 * np.array([max(0, wob(t, s.seed + 21, .6)) for t in ts])
                if 'eyewide' in X: K['wide' + q] = X['eyewide']
        else:
            K = dict(blink=np.clip(bl, 0, 1) * (1 - np.clip(g('happy'), 0, 1)), happy=g('happy'), sad=g('sad'), flat=g('flat'), angry=g('angry'), wide=g('wide'), smile=g('smile') * (1 - np.clip(env * 1.3, 0, 1)), open=np.clip(env * 1.15 + g('open'), 0, 1.3), lookx=eyekeys['lookx'], lookz=eyekeys['lookz'])
            for q in ('blinkL', 'blinkR'):
                if q in X: K[q] = X[q]
        for o in s.face:
            ks = o.data.shape_keys
            if not ks: continue
            ks.animation_data_clear(); a = bpy.data.actions.new(o.name + 'K'); ks.animation_data_create(); ks.animation_data.action = a; f2 = Curves(ks, a)
            for k, vals in K.items():
                if s.kind == 'robot' and k in ('blinkL', 'blinkR'):
                    if not o.name.endswith('Eye' + k[-1]): continue
                    k, vals = 'blink', np.maximum(vals, K['blink'])
                elif s.kind == 'robot' and k == 'blink' and ('blink' + o.name[-1]) in K: continue
                if k in ks.key_blocks: ks.key_blocks[k].value = 0; f2.add(f'key_blocks["{k}"].value', 0, fr, vals)
        s.env = env
        return s
    def feet_at(s, st, prog, yaw, close=0):
        out = {}; n, L = st['n'], st['L']; ph = prog * n
        for q, sg, off in (('l', 1, 0), ('r', -1, 1)):
            # foot q lands on step k where k%2==off ; half stance each
            def plant(k):
                d = 0 if k <= 0 else L if k >= n else L * (k + .5) / n; c = st['at'](d); dv = st['dirn'](d); r = np.array([-dv[1], dv[0]]); 
                r = -r if False else r
                y = math.degrees(math.atan2(dv[0], -dv[1])); lat = V((1, 0, 0)); lat = rot('Z', y) @ lat; return V((c[0], c[1], 0)) + lat * sg * s.hw * .62, y
            k = math.floor(ph); fr = ph - k
            if k % 2 == off: a = b = plant(k); sw = None      # stance foot is at step k ... body moves from k-.5.. handled by phase shift
            else: sw = fr
            if sw is None: P, y = plant(k); out[q] = (P, y, 24 * max(0, fr - .55) / .45 if ph < n else 0); 
            else:
                if close > 0 and ph >= n: sw = min(1, close)      # the back foot steps up beside the other one
                A, ya = plant(k - 1); Bp, yb = plant(k + 1); e = sw * sw * (3 - 2 * sw); P = A.lerp(Bp, e); P.z = .085 * math.sin(math.pi * min(1, sw * 1.02)) ** 1.1 if (Bp - A).length > .01 else 0; out[q] = (P, ya + (yb - ya) * e, np.interp(sw, [0, .3, .75, 1], [24, 30, -14, -2]) if (Bp - A).length > .01 else 0)
        return out
    def hand_track(s, q, ts):
        k = s.hand[q]; N = len(ts)
        if not k or all(a[1] is None for a in k): return np.zeros(N), np.zeros((N, 3)), np.tile([0, 0, -1.], (N, 1)), np.tile([1., 0, 0], (N, 1))
        K = []
        for i, a in enumerate(k):
            a = list(a) + [None] * (4 - len(a)); K.append(a)
        valid = [a for a in K if a[1] is not None]
        def fill(i, j):
            if K[i][1] is not None: return K[i][j]
            nx = [a for a in K[i:] if a[1] is not None]; return (nx[0] if nx else valid[-1])[j]
        W = Track([(a[0], 0. if a[1] is None else 1.) for a in K]); P = Track([(a[0], tuple(fill(i, 1))) for i, a in enumerate(K)]); D = Track([(a[0], tuple(fill(i, 2) or (0, -1, 0))) for i, a in enumerate(K)]); Nn = Track([(a[0], tuple(fill(i, 3) or (0, 0, -1))) for i, a in enumerate(K)])
        pos = np.array([P(t) for t in ts])
        for ax in range(3): pos[:, ax] += np.array([.0028 * wob(t, s.seed + ax * 3 + ord(q), .31) for t in ts])
        return np.array([W(t) for t in ts]), spring(pos, 4.2, .8), spring([D(t) for t in ts], 4, .85), spring([Nn(t) for t in ts], 4, .85)

class Curves:
    """fcurve creation that works with Blender 5 slotted actions"""
    def __init__(s, idb, act):
        s.act = act; s.idb = idb
        slot = act.slots.new(id_type=idb.id_type, name=idb.name); layer = act.layers.new('L'); strip = layer.strips.new(type='KEYFRAME'); s.bag = strip.channelbag(slot, ensure=True); idb.animation_data.action_slot = slot
    def add(s, path, idx, fr, val):
        if np.ptp(val) < 1e-7: fr, val = fr[:1], val[:1]
        f = s.bag.fcurves.new(path, index=idx); f.keyframe_points.add(len(fr)); co = np.empty(2 * len(fr)); co[0::2] = fr; co[1::2] = val; f.keyframe_points.foreach_set('co', co)
        f.keyframe_points.foreach_set('interpolation', [1] * len(fr)); f.update()

def animate(idb, path, idx, fn, dur):
    """bake fn(t) onto any property"""
    N = int(round(dur * FPS)) + 1; 
    if not idb.animation_data: idb.animation_data_create()
    act = idb.animation_data.action
    if not act: act = bpy.data.actions.new(idb.name + 'A'); idb.animation_data.action = act; c = Curves(idb, act); _C[idb.name_full + idb.id_type] = c
    c = _C[idb.name_full + idb.id_type]; vals = np.array([fn(i / FPS) for i in range(N)], float)
    if vals.ndim == 1: c.add(path, idx or 0, np.arange(N) + 1., vals)
    else:
        for k in range(vals.shape[1]): c.add(path, k, np.arange(N) + 1., vals[:, k])
_C = {}
