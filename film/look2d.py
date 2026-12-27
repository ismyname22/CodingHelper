"""the film as 2D cel animation: same scenes and motion, light in three flat tones, ink lines, drawn on twos (12 drawings a second).
look2d.py <id> seq | <id> f,f     one render per drawing carries colour, own colour, normals, object numbers and depth"""
import sys, os, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive2 import *
import numpy as np, cv2, zlib, OpenEXR
F32 = np.float32; T3 = lambda *c: np.array(c, F32); srgb = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055).astype(F32)
AMB, SHADOW = .16, (.62, .60, 1.0)
def cast(o):
    """drawn by the animators (hard shadow edge) or part of the painted set?"""
    while o:
        if o.type == 'ARMATURE' or o.name.split('.')[0].startswith(('HAMUDI', 'Unit', 'Man', 'Young', 'Kid', 'Proto', 'Firefly', 'Piv')): return True
        o = o.parent
    return False
def cel(st):
    """every surface: hard toon shading of its own colour plus a little ambient, no gloss, glass left out"""
    for m in bpy.data.materials:
        m.pass_index = 0
        if not m.node_tree: continue
        nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None); out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if b and b.inputs['Transmission Weight'].default_value > .3 or m.name.split('.')[0] in ('glass', 'Glass', 'Lens', 'CaseGl'): out and [nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], out.inputs['Surface'])]; continue
        if not b or not out or b.inputs['Emission Strength'].default_value > .2 or m.name.startswith(('Mirror', 'Sea', 'NightWin')): continue
        N = nt.nodes.new; L = nt.links.new; t = N('ShaderNodeBsdfToon'); t.inputs['Size'].default_value = .62; t.inputs['Smooth'].default_value = .04; e = N('ShaderNodeEmission'); e.inputs[1].default_value = AMB; a = N('ShaderNodeAddShader'); hs = N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.12; c = b.inputs['Base Color']; m.pass_index = 1
        if 'Hair' in m.name: hs.inputs['Color'].default_value = (.040, .022, .016, 1)
        elif m.name.startswith('Cardboard'): hs.inputs['Color'].default_value = (.44, .27, .14, 1)
        elif c.links: L(c.links[0].from_socket, hs.inputs['Color'])
        else: hs.inputs['Color'].default_value = c.default_value
        L(hs.outputs[0], t.inputs['Color']); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*SHADOW, 1); L(hs.outputs[0], mx.inputs[6]); L(mx.outputs[2], e.inputs[0]); L(t.outputs[0], a.inputs[0]); L(e.outputs[0], a.inputs[1]); L(a.outputs[0], out.inputs['Surface'])
    for i, o in enumerate(bpy.data.objects): o.pass_index = 1 + zlib.crc32(o.name.encode()) % 14999 + (15000 if cast(o) else 0)
    for o in bpy.data.objects:          # glowing faces are light, not drawn objects: no line round them
        q = o.name.split('.')[0]
        if any(q.startswith(k) for k in ('HAMUDI', 'Unit', 'Proto')) and any(k in q for k in ('Eye', 'Mouth')): o.pass_index = 0
def ready(st, size, spp):
    st.rime = 0; st.setup(*size, spp, exposure=0, bounces=(1, 0, 1, 2), adaptive=.05); c = st.sc.cycles; c.use_adaptive_sampling = False; c.denoising_quality = 'FAST'; c.denoising_prefilter = 'NONE'; st.sc.render.resolution_percentage = 100; cel(st); st.camera.data.dof.use_dof = False
    vl = st.sc.view_layers[0]; vl.use_pass_vector = False; vl.use_pass_z = vl.use_pass_normal = vl.use_pass_diffuse_color = vl.use_pass_object_index = vl.use_pass_material_index = True; vl.cycles.denoising_store_passes = False
    im = st.sc.render.image_settings
    try: im.media_type = 'MULTI_LAYER_IMAGE'
    except Exception: pass
    im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '32'; im.exr_codec = 'NONE'
def shoot(st, f, p):
    st.sc.frame_set(f); st.sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    with OpenEXR.File(p, separate_channels=True) as e: ch = {k.split('.', 1)[1] if k.count('.') > 1 else k: np.array(v.pixels, F32) for q in e.parts if 'Noisy' not in q.name() for k, v in q.channels.items()}
    os.remove(p); g = lambda n, c: next(np.stack([ch[f'{q}.{k}'] for k in c], -1) for q in dict.fromkeys(k.rsplit('.', 1)[0] for k in ch) if q in n)
    return dict(col=g(('Combined',), 'RGB'), nor=g(('Normal',), 'XYZ'), alb=g(('DiffCol', 'Diffuse Color'), 'RGB'), dep=np.minimum(next(v for k, v in ch.items() if k.startswith('Depth') or k.startswith('Z') and '.' not in k), 1e5), id=next(v for k, v in ch.items() if 'IndexOB' in k or 'Object Index' in k), ma=next(v for k, v in ch.items() if 'IndexMA' in k or 'Material Index' in k))
def ink(P, W):
    """strongest where objects separate, finer where a form folds, thinner far away"""
    h = P['id']; d = np.log(np.maximum(P['dep'], 1e-3)); a = np.zeros_like(h)
    for ax in (0, 1): q = np.abs(np.roll(h, 1, ax) - h) > .5; q &= (np.minimum(np.roll(h, 1, ax), h) > .5); a = np.maximum(a, q)
    g = lambda x: np.sqrt(cv2.Sobel(x, cv2.CV_32F, 1, 0, ksize=3) ** 2 + cv2.Sobel(x, cv2.CV_32F, 0, 1, ksize=3) ** 2); z = np.clip(g(d) * 1.3 - .25, 0, 1); n = np.clip(g(P['nor']).max(-1) * .28 - .75, 0, 1) * .8 * (P['ma'] > .5); s = W / 1920; k = max(1, int(round(3 * s))); e = np.maximum(np.maximum(a, z), n); e[0] = e[-1] = 0; e[:, 0] = e[:, -1] = 0
    far = np.clip(1.5 * np.percentile(P['dep'], 25) / P['dep'], .30, 1); e = cv2.dilate(e, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) if k > 1 else e; return cv2.GaussianBlur(e, (0, 0), .75) * far
def level(P): c = P['ma'] > .5; q = P['col'].max(-1) / np.maximum(P['alb'].max(-1), .02); return float(np.percentile(q[c], 72)) if c.mean() > .03 else float(np.percentile(P['col'].max(-1), 80)) * 1.3
DAY = (T3(.34, .30, .50), T3(.66, .60, .74), T3(1, .95, .90), T3(1.26, 1.14, .96), 1.)
LAMP = (T3(.17, .20, .42), T3(.40, .40, .64), T3(.98, .80, .60), T3(1.24, 1.02, .72), 1.22)           # little room at night: lamp light and blue shadow
NIGHT = (T3(.09, .13, .30), T3(.22, .27, .50), T3(.55, .60, .84), T3(.96, 1.0, 1.06), 1.9)
def mood(id, f):
    if id == '06a': return NIGHT
    if id == '05b': k = float(np.clip((f / 24 - 1.13) / .12, 0, 1)); return tuple(a + (b - a) * k for a, b in zip(LAMP, NIGHT))
    return LAMP if id[:2] <= '07' or id == '33a' else DAY
def paint(P, ref, rng, id, f):
    """light becomes clear tones: violet shadow, clean middle, warm light; sky, sea and lamps stay painted"""
    s0, s1, s2, s3, dk = mood(id, f); C, A = P['col'], P['alb']; H, W = C.shape[:2]; s = W / 1920;  a = np.maximum(A.max(-1), .02); q = cv2.medianBlur(np.clip(C.max(-1) / a / ref, 0, 8).astype(F32), 5); q = cv2.bilateralFilter(q, 9, .25, 6 * s + 1); S = cv2.INTER_AREA; M = cv2.GaussianBlur((P['id'] > 15000).astype(F32), (0, 0), .5); b = cv2.bilateralFilter(cv2.resize(q, (W // 4, H // 4), interpolation=S), 21, .5, 8); b = cv2.resize(b, (W, H)); b = np.where(np.abs(b - q) < .35 + .25 * q, b, q) / dk; q = q / (1 + (dk - 1) * (.35 if dk < 1.5 else .85)); u = lambda x: x * x * (3 - 2 * x); t = lambda lo, w: (u(np.clip((q - lo + w) / (2 * w), 0, 1)) * M + u(np.clip((b - lo + lo * .62) / (lo * 1.24), 0, 1)) * (1 - M))[..., None]
    lo = lambda x: cv2.resize(cv2.GaussianBlur(cv2.resize(x, (W // 8, H // 8), interpolation=S), (0, 0), 6 * s), (W, H)); hue = lo(C / np.maximum(C.max(-1, keepdims=True), 1e-4)) / np.maximum(lo(A / np.maximum(A.max(-1, keepdims=True), 1e-4)), .05); hue = hue / hue.mean(-1, keepdims=True); hue = 1 + (np.clip(hue, .45, 1.7) - 1) * .72
    k = s0 + (s1 - s0) * t(.36, .03) + (s2 - s1) * t(.80, .03) + (s3 - s2) * t(1.65, .04); skin = M[..., None] * (T3(1.14, .98, .92) if s0[2] > .4 and s0[0] < .2 else T3(1, 1, 1)) + 1 - M[..., None]; X = srgb(np.clip(A * k * hue * skin * 1.12, 0, 1))
    D = C / ref * .62; D = srgb(1 - np.exp(-D * 1.25)).astype(F32); D5 = np.stack([cv2.medianBlur(D[..., i], 5) for i in range(3)], -1); D = np.where((P['id'] > 15000)[..., None] | (D.max(-1, keepdims=True) > .93), D, D5); D = cv2.bilateralFilter(D, 7, .14, 5); m = cv2.GaussianBlur((P['ma'] > .5).astype(F32), (0, 0), .6)[..., None]; X = D + (X - D) * m
    e = ink(P, W); X = X + (T3(.085, .045, .065) - X) * (e * .95)[..., None]
    G = np.clip(C / ref - 1.5, 0, 6) * (P['ma'] < .5)[..., None] * (P['id'][..., None] + (P['dep'][..., None] < 1e4) > 0); gl = lo(G) * .30 + cv2.GaussianBlur(G, (0, 0), 9 * s) * .22; X = 1 - (1 - X) * np.exp(-gl); return np.clip(X, 0, 1)
def finish(X, P, id, f, ref):
    import post2, post; H, W = X.shape[:2]; t = (f - 1) / 24
    if id in post.SWARM: X = 1 - (1 - X) * np.exp(-1.6 * np.maximum(post.lights(id, f, np.zeros_like(X), P['dep'].astype(F32), post.cam(id)[1]), 0) * 2 ** post.cam(id)[1])
    g, wh = post2.gain2(id, t); X = X * g; X = X * (1 - wh) + wh; y, x = np.mgrid[0:H, 0:W].astype(F32); X = X * (1 - .34 * np.clip(((x / W - .5) ** 2 + (y / H - .5) ** 2) - .08, 0, 1))[..., None]
    for a, k in post2.titles(id):
        q = post.fio(t, *k)
        if q > 0: T = cv2.resize(post.layer(*a), (W, H), interpolation=cv2.INTER_AREA); sd = cv2.resize(post.shadow(*a), (W, H)); X = X * (1 - .35 * q * sd[..., None]); X = X * (1 - q * T[..., None]) + q * T[..., None] * T3(1, .985, .95)
    return (np.clip(X, 0, 1) * 255 + .5).astype(np.uint8)
if __name__ == '__main__':
    id = sys.argv[1]; st, d = make2(id); size = (int(os.environ.get('WIDTH', 1280)), int(os.environ.get('WIDTH', 1280)) * 9 // 16); ready(st, size, int(os.environ.get('SPP', 3))); last = int(round(d['dur'] * 24)); out = f'{SCR}/d2/{id}'; os.makedirs(out, exist_ok=True); os.makedirs(f'{SCR}/fr2/{id}', exist_ok=True); cam = []
    if 'THREADS' in os.environ: st.sc.render.threads_mode = 'FIXED'; st.sc.render.threads = int(os.environ['THREADS']); cv2.setNumThreads(int(os.environ['THREADS']))
    for f in range(1, last + 1): st.sc.frame_set(f); cam.append(np.r_[np.array(st.camera.matrix_world).ravel(), st.camera.data.lens])
    np.savez(f'{SCR}/fr2/{id}/cam.npz', cam=np.array(cam), step=2, expo=st.expo); seq = sys.argv[2] == 'seq'; fr = list(range(1, last + 1, 2)) if seq else [max(1, int(float(s[:-1]) * last / 100)) if '%' in s else int(s) for s in sys.argv[2].split(',')]
    r = f'{out}/ref.txt'; ref = float(open(r).read()) if seq and os.path.exists(r) else None; t0 = time.time()
    for f in fr:
        p = f'{out}/{f:04d}.jpg' if seq else f'{SCR}/t/d2_{id}_{f}.png'
        if seq and os.path.exists(p): continue
        t1 = time.time(); P = shoot(st, f, f'{out}/x{os.getpid()}.exr'); t2 = time.time()
        if ref is None:
            ref = level(P)
            if seq: open(r, 'w').write(str(ref))
        cv2.imwrite(p, finish(paint(P, ref, None, id, f), P, id, f, ref)[..., ::-1], [1, 95]); print('2D', id, f, 'ref', round(ref, 3), 'render', round(t2 - t1, 1), 'paint', round(time.time() - t2, 1), flush=True)
    if seq:
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '24', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'fast', '-crf', '15', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', f'{SCR}/seg2/{id}.tmp.mp4'], stdin=subprocess.PIPE)
        for f in range(1, last + 1): p.stdin.write(open(f'{out}/{f - 1 + f % 2:04d}.jpg', 'rb').read())
        p.stdin.close(); assert p.wait() == 0; os.rename(f'{SCR}/seg2/{id}.tmp.mp4', f'{SCR}/seg2/{id}.mp4'); print('DONE', id, last, 'frames', round(time.time() - t0), 's', flush=True)
