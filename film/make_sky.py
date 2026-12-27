"""HDR equirect skies computed in numpy: scattering-style gradients, sun glow, perspective-correct lit fbm clouds."""
import numpy as np, os, sys, cv2
os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
OUT = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets')
W, H = 4096, 2048
rs = np.random.default_rng(4)
def tile_noise(n=1024, octs=7, seed=0, pers=.52):
    r = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); a = 1; tot = 0
    for o in range(octs):
        g = r.random((4 * 2 ** o,) * 2).astype(np.float32); g = np.pad(g, 2, mode='wrap'); k = n // (4 * 2 ** o)
        b = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)[2*k:2*k+n, 2*k:2*k+n]; out += a * b; tot += a; a *= pers
    return out / tot
N1, N2 = tile_noise(seed=1), tile_noise(seed=2, octs=6)
def samp(N, u, v): n = N.shape[0]; return cv2.remap(N, ((u % 1) * n).astype(np.float32), ((v % 1) * n).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sky(name, sun_az, sun_el, zen, mid, hor, glow, sunc, cov, cl_lit, cl_dark, stars=0, sun_s=60):
    # blender equirect: u=0..1 -> azimuth; direction (x,y,z): u = atan2(y,-x)/(2pi)+.5
    u = (np.arange(W) + .5) / W; v = 1 - (np.arange(H) + .5) / H; th = (u - .5) * 2 * np.pi; ph = (v - .5) * np.pi
    T, P = np.meshgrid(th, ph); d = np.stack([-np.cos(P) * np.cos(T) * -1 * -1, np.cos(P) * np.sin(T), np.sin(P)], -1).astype(np.float32); d[..., 0] = -np.cos(P) * np.cos(T)
    a, e = np.radians(sun_az), np.radians(sun_el); S = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], np.float32)
    z = d[..., 2]; h = np.clip(z, 0, 1); c = (d @ S)[..., None]
    zen, mid, hor, glow, sunc, cl_lit, cl_dark = [np.array(q, np.float32) for q in (zen, mid, hor, glow, sunc, cl_lit, cl_dark)]
    t1 = ss(0, .22, h)[..., None]; t2 = ss(.12, .9, h)[..., None]; col = hor * (1 - t1) + mid * t1; col = col * (1 - t2) + zen * t2
    lowg = np.exp(-h * 7)[..., None]; col = col + glow * (np.clip(c, 0, 1) ** 6 * .55 + np.clip(c, 0, 1) ** 60 * 1.0) * (lowg * .85 + .15) + sunc * (np.clip(c, 0, 1) ** 900) * 1.6
    if stars:
        q = rs.integers(0, W * H, 5200); yy, xx = q // W, q % W; m = rs.pareto(2.2, 5200) * .18 * stars; ok = yy < H * .47
        for y, x, k in zip(yy[ok], xx[ok], m[ok]): col[y, x] += min(k, 3) * np.array([1, .95, .9]) if k % .02 > .01 else min(k, 3) * np.array([.8, .9, 1])
    zz = np.clip(z, .012, 1) + .035; px, py = d[..., 0] / zz, d[..., 1] / zz; sc = .055
    w = samp(N2, px * sc * .6 + .3, py * sc * .6); n = samp(N1, px * sc + .06 * w, py * sc * 1.25 + .06 * w)
    o = .012; n2 = samp(N1, (px + S[0] * .35) * sc + .06 * w, (py + S[1] * .35) * sc * 1.25 + .06 * w)
    dens = ss(1 - cov - .06, 1 - cov + .20, n * .9 + w * .1 + .0); lit = np.clip(.55 + (n - n2) * 7, 0, 1.35); fade = ss(.0, .05, z) * (1 - .35 * ss(.5, 1, z))
    edge = np.clip(c[..., 0], 0, 1) ** 4
    cc = cl_dark + (cl_lit - cl_dark) * lit[..., None] + glow * (edge * (1 - dens * .7) * 1.4)[..., None]; A = (dens * fade * .92)[..., None]; hz = np.exp(-np.clip(z, 0, 1) * 9)[..., None] * .55; cc = cc * (1 - hz) + col * hz
    col = col * (1 - A) + cc * A
    col += sunc * sun_s * ss(np.cos(np.radians(.9)), np.cos(np.radians(.55)), c)
    below = (z < 0)[..., None]; g = hor * .35 * np.exp(np.clip(z, -1, 0) * 3)[..., None] + mid * .12; col = np.where(below, g, col)
    import OpenEXR; a = np.ascontiguousarray(np.clip(col, 0, 400).astype(np.float16)); OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': a}).write(f'{OUT}/sky_{name}.exr'); np.save(f'{OUT}/sun_{name}.npy', S)
    p = np.clip(col[::4, ::4] / (1 + col[::4, ::4]), 0, 1) ** (1 / 2.2); cv2.imwrite(f'{OUT}/../t/sky_{name}.jpg', p[:, :, ::-1][:260] * 255)
sky('dawn', 38, 5.5, (.09, .17, .36), (.36, .43, .60), (1.05, .62, .42), (2.6, 1.15, .45), (9, 5.2, 2.4), .47, (1.35, .80, .60), (.26, .27, .40))
sky('day', 60, 38, (.12, .28, .66), (.36, .58, .95), (.85, .98, 1.10), (.9, .85, .7), (9, 8.2, 7), .44, (1.7, 1.68, 1.65), (.62, .70, .82))
sky('dusk', -28, .8, (.022, .035, .105), (.105, .10, .22), (.95, .36, .18), (2.3, .72, .22), (4, 1.5, .5), .46, (.62, .25, .24), (.045, .045, .095), stars=.5, sun_s=8)
sky('night', -28, -6, (.006, .010, .030), (.014, .022, .055), (.075, .060, .085), (.20, .08, .05), (0, 0, 0), .40, (.030, .032, .055), (.008, .010, .022), stars=1.6, sun_s=0)
