"""4000 Fireflies as an analytic particle choreography: P(t) -> positions, brightness. t = seconds after the button press."""
import numpy as np
N = 4000; r = np.random.default_rng(11); U = r.random((N, 6)); K = np.arange(N) / N
C = np.array([-6., 150., 44.])            # centre of the sky picture
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)
def proto(t):
    """v0.1 drawn in lights, front view, waving. returns Nx3 in metres around origin (~60 m tall)"""
    g = np.random.default_rng(5); parts = []
    def rect(cx, cz, w, h, n, fill=0.):
        q = g.random((n, 2)); p = np.zeros((n, 2)); m = int(n * (1 - fill)); s = q[:m, 0] * (2 * w + 2 * h); e = np.where(s < w, 0, np.where(s < w + h, 1, np.where(s < 2 * w + h, 2, 3)))
        p[:m, 0] = np.select([e == 0, e == 1, e == 2, e == 3], [s - w / 2, np.full(m, w / 2), w / 2 - (s - w - h), np.full(m, -w / 2)]); p[:m, 1] = np.select([e == 0, e == 1, e == 2, e == 3], [np.full(m, h / 2), h / 2 - (s - w), np.full(m, -h / 2), -h / 2 + (s - 2 * w - h)])
        p[m:, 0] = (q[m:, 0] - .5) * w; p[m:, 1] = (q[m:, 1] - .5) * h; return p + [cx, cz]
    def seg(a, b, n, w=.8): q = g.random(n)[:, None]; return np.array(a) + (np.array(b) - np.array(a)) * q + g.normal(0, w * .35, (n, 2))
    A = 1.18 + .42 * np.sin(2 * np.pi * .8 * t); sh = np.array([17.5, 5]); el = sh + [8.5, 3.5]; ha = el + 15 * np.array([np.cos(A), np.sin(A)])
    P = [rect(0, -2, 34, 26, 900), rect(0, 22, 29, 19, 760), rect(0, 22.5, 21, 11.5, 420), rect(-5, 24, 3, 5, 230, .75), rect(5, 24, 3, 5, 230, .75), seg((-4.5, 19), (0, 17.6), 90, .3), seg((0, 17.6), (4.5, 19), 90, .3), rect(-9, -19, 8, 5, 200), rect(9, -19, 8, 5, 200), seg((9, 31.5), (11, 42), 90, .3), seg(sh, el, 160), seg(el, ha, 180), rect(ha[0], ha[1] + 2, 5.5, 5.5, 300, .5)]
    B = np.concatenate(P); a = np.zeros(N, int); hot = np.zeros(N); s = 0
    for i, p in enumerate(P): hot[s:s + len(p)] = {3: 1, 4: 1, 5: 1, 6: 1, 12: 2}.get(i, 0); s += len(p)
    if len(B) < N: B = np.concatenate([B, rect(0, -2, 34, 26, N - len(B), .15)])
    B = B[:N]; return np.stack([B[:, 0], g.normal(0, .8, N), B[:, 1]], 1), hot
PERM = np.random.default_rng(3).permutation(N)
def state(t, form=0., wave_t=0., stars=0.):
    """t: time since launch; form 0..1 morph into v0.1; stars 0..1 disperse to a drifting field"""
    t0 = np.where(np.arange(N) == 0, 0, 2.2 + 9.5 * K ** .75); age = np.maximum(0, t - t0); on = np.clip(age * 2.2, 0, 1)
    src = np.stack([-7 + 14 * U[:, 0], 5.5 + 4.5 * U[:, 1], np.full(N, .05)], 1)
    up = np.minimum(age, 60); s = ss(0, 9, up); th = 2 * np.pi * (U[:, 2] + .10 * up * (.7 + .5 * U[:, 3])) ; R = 4 + 30 * s * (.35 + .9 * U[:, 4]); cen = np.stack([-6 * s, 8 + 142 * s, .05 + 1.6 * np.minimum(up, 1.5) + 34 * ss(.6, 9, up)], 1)
    hel = cen + np.stack([R * np.cos(th), R * .55 * np.sin(th), (U[:, 5] - .5) * 40 * s * np.sqrt(np.maximum(0, 1.02 - ((.35 + .9 * U[:, 4]) / 1.25) ** 2)) + s * (7 * np.sin(th * 2 + up * .55) + 4 * np.sin(th * 3 - up * .8)) + 2 * np.sin(up * .7 + U[:, 0] * 6)], 1); lift = ss(0, 3.2, up)[:, None]; low = src + np.stack([.5 * np.sin(up * 1.3 + U[:, 2] * 7), .5 * np.cos(up * 1.1 + U[:, 3] * 7), 1.5 * up ** 1.15], 1)
    P = low * (1 - lift) + hel * lift; hot = np.zeros(N)
    if form > 0:
        q, h = proto(wave_t); inv = np.empty(N, int); inv[PERM] = np.arange(N); f = ss(0, 1, np.clip(form * 1.5 - .5 * U[:, 3], 0, 1))[:, None]; P = P * (1 - f) + (C + q[inv] + .35 * np.sin(t * 1.7 + U[:, :3] * 40)) * f; hot = h[inv] * f[:, 0]
    if stars > 0: f = ss(0, 1, np.clip(stars * 1.4 - .4 * U[:, 1], 0, 1))[:, None]; S = np.stack([-190 + 380 * U[:, 0], 90 + 200 * U[:, 4], 2 + 125 * U[:, 5] ** 1.2], 1) + 3 * np.sin(t * .25 + U[:, :3] * 50); P = P * (1 - f) + S * f; hot = hot * (1 - f[:, 0])
    b = on * (.72 + .28 * np.sin(t * (2 + 3 * U[:, 0]) + U[:, 5] * 60)) * (.55 + .9 * U[:, 3] ** 2); return P, b, hot
