"""second generation of the characters: feature-animation look. Simple strong shapes, real strands for beard, brows and curls, woven cloth, deep skin."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
from scipy.spatial import cKDTree
import toon as T
from toon import A3, ell, cap, rbox, su, smax, ss, sculpt, front
from human import new_mesh, nodes, setp
from robot import simple
# ------------------------------------------------------------------ heads
def sym(P): x = P.copy(); x[..., 0] = np.sqrt(x[..., 0] ** 2 + 1e-6); return x
def m_skull(P):
    x = sym(P); d = su(rbox(P, (0, .016, 1.690), (.142, .154, .148), .118), rbox(P, (0, -.004, 1.560), (.136, .138, .108), .092), .07)
    return su(d, ell(x, (.050, -.122, 1.706), (.058, .026, .018)), .040)
def socket(P, x, d, r, k): return smax(d, r - np.linalg.norm(x - A3(T.EX, T.EY, T.EZ), axis=-1), k)
def m_face(P):
    x = sym(P); d = m_skull(P); d = su(d, ell(x, (.080, -.098, 1.592), (.042, .042, .030)), .04); d = socket(P, x, d, T.ER + .0045, .010)
    d = su(d, cap(P, (0, -.146, 1.660), (0, -.186, 1.618), .015, .024), .024); d = su(d, ell(P, (0, -.200, 1.606), (.036, .034, .030)), .016); d = su(d, ell(x, (.028, -.176, 1.598), (.018, .020, .017)), .010)
    d = smax(d, -ell(x, (.013, -.196, 1.578), (.0075, .010, .008)), .006)
    e = ell(x, (.164, .020, 1.632), (.024, .036, .050)); e = smax(e, -ell(x, (.186, .008, 1.636), (.015, .020, .032)), .010); d = su(d, e, .016); return su(d, cap(P, (0, .024, 1.34), (0, .016, 1.54), .080, .074), .03)
def k_skull(P):
    return su(ell(P, (0, .016, 1.695), (.156, .162, .150)), ell(P, (0, -.022, 1.566), (.134, .128, .098)), .075)
def k_face(P):
    x = sym(P); d = k_skull(P); d = su(d, ell(x, (.076, -.094, 1.566), (.052, .046, .042)), .045); d = socket(P, x, d, T.ER + .0035, .009); d = su(d, ell(P, (0, -.160, 1.603), (.0200, .021, .0165)), .024)
    e = ell(x, (.158, .018, 1.622), (.017, .028, .038)); e = smax(e, -ell(x, (.176, .010, 1.624), (.011, .015, .023)), .009); d = su(d, e, .014); return su(d, cap(P, (0, .022, 1.34), (0, .018, 1.54), .058, .052), .022)
# ------------------------------------------------------------------ strands
def hairmat(name, mel=.9, red=.35, rough=.32):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    for k, v in (('Melanin', mel), ('Melanin Redness', red), ('Roughness', rough), ('Radial Roughness', .45), ('Coat', .0), ('Random Color', .35), ('Random Roughness', .2)):
        if k in h.inputs: h.inputs[k].default_value = v
    i = nt.nodes.new('ShaderNodeHairInfo'); nt.links.new(i.outputs['Random'], h.inputs['Random']); nt.links.new(h.outputs[0], o.inputs[0]); return m
def curves(name, S, R, mat, ao=None, bone='head'):
    """S: (n, k, 3) strands in rest position, R: (n, k) or (k,) radii; rides on a bone"""
    n, k = S.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.attributes['position'].data.foreach_set('vector', S.astype(np.float32).ravel()); a = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.broadcast_to(R, (n, k)).astype(np.float32).ravel()); c.materials.append(mat); o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o)
    if ao: b = ao.data.bones[bone]; o.parent = ao; o.parent_type = 'BONE'; o.parent_bone = bone; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    return o
def scatter(v, t, n, w, rng):
    """n random points on a surface, density by vertex weight w"""
    A = v[t]; ar = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) * w[t].mean(1); i = rng.choice(len(t), n, p=ar / ar.sum()); u = rng.random((n, 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]; return A[i, 0] + u[:, :1] * (A[i, 1] - A[i, 0]) + u[:, 1:] * (A[i, 2] - A[i, 0])
def grad(f, p, e=.002): g = np.stack([f(p + e * np.eye(3)[i]) - f(p - e * np.eye(3)[i]) for i in range(3)], -1); return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def beardmask(v):
    """1 inside the beard, soft at its edge; free round the lips"""
    x = np.abs(v[:, 0]); az = np.degrees(np.arctan2(x, -v[:, 1] + .01)); zl = np.interp(az, [0, 10, 20, 34, 52, 70, 84, 94], [1.578, 1.578, 1.574, 1.562, 1.566, 1.592, 1.630, 1.662]); w = ss(0, .012, zl - v[:, 2]) * ss(104, 94, az) * ss(1.405, 1.435, v[:, 2]); lip = ((x / .052) ** 2 + ((v[:, 2] - 1.531) / .0125) ** 2); return w * ss(.75, 1.25, lip) * ss(.013, .006, np.abs(m_skull(v)))
def beard(name, ao, f, v, t, mat, n=52000):
    rng = np.random.default_rng(2); r = scatter(v, t, n, beardmask(v), rng); N = grad(f, r); x = np.abs(r[:, 0]); chin = ss(.075, .0, x) * ss(1.55, 1.47, r[:, 2]); tash = ss(1.538, 1.545, r[:, 2]) * ss(.075, .05, x); L = (.021 + .020 * chin - .007 * tash - .010 * ss(1.57, 1.64, r[:, 2])) * rng.uniform(.75, 1.15, n)
    side = np.clip(r[:, 0] / .012, -1, 1)[:, None] * A3(1, 0, 0); down = A3(0, -.10, -1) + side * (-.18 * ss(.04, .12, x)[:, None] + .95 * tash[:, None]); down = unit(down - N * (down * N).sum(1, keepdims=True)); K = 9
    c = scatter(v, t, 2300, beardmask(v), rng); tr = cKDTree(c); _, ci = tr.query(r); cn = grad(f, c); off = c[ci] - r; ph = rng.uniform(0, 6.28, len(c))[ci]; amp = rng.uniform(.0012, .0034, len(c))[ci]; bend = rng.normal(0, .35, (len(c), 3))[ci]; S = np.empty((n, K, 3)); p = r - N * .002; S[:, 0] = p; T2 = np.cross(N, down)
    for k in range(1, K): u = k / (K - 1); d = unit(N * (.95 * (1 - u) ** 1.3 + .05) + down * (.35 + .75 * u) + bend * u * .5); p = p + d * (L / (K - 1))[:, None]; S[:, k] = p + off * (.62 * u ** 1.4) + (T2 * np.sin(ph + u * 7.5)[:, None] + N * np.cos(ph + u * 7.5)[:, None]) * (amp * u)[:, None]
    lim = f(S.reshape(-1, 3)).reshape(n, K); S += np.maximum(.0012 - lim, 0)[..., None] * N[:, None] * (np.arange(K) > 0)[None, :, None]; return curves(name + 'BeardHair', S, np.interp(np.arange(K) / (K - 1), [0, .5, 1], [.00052, .00046, .00012]), mat, ao)
def brows(name, ao, f, mat, n=1500, th=1., z0=1.712, up=0., inn=0.):
    rng = np.random.default_rng(7); out = []
    for q in (1, -1):
        u = rng.beta(1.15, 1.35, n); h = rng.normal(0, .36, n).clip(-1, 1); x = q * (.016 + .080 * u); z = z0 + up + .013 * np.sin(np.pi * np.minimum(1, u * 1.1) * .82) - .012 * u ** 3 + inn * (1 - u) ** 2 + h * .0125 * th * (1 - .62 * u ** 2); y = front(f, x, z); r = np.stack([x, y, z], 1); N = grad(f, r); d = A3(q, 0, 0) * (.55 + .6 * u)[:, None] + A3(0, 0, 1) * (.75 - 1.25 * u - .55 * h)[:, None]; d = unit(d - N * (d * N).sum(1, keepdims=True)); L = rng.uniform(.013, .021, n) * (.75 + .35 * th) * (1 - .3 * u); K = 6; S = np.empty((n, K, 3)); p = r.copy(); S[:, 0] = p - N * .001; j = rng.normal(0, .13, (n, 3))
        for k in range(1, K): w = k / (K - 1); p = p + unit(N * (.62 * (1 - w) + .02) + d + j * w + A3(q * .4, 0, -.25) * w) * (L / (K - 1))[:, None]; S[:, k] = p
        out.append(S)
    return curves(name + 'BrowHair', np.concatenate(out), np.interp(np.arange(6) / 5, [0, .5, 1], [.00055, .0005, .00012]), mat, ao)
def kidhair(name, ao, mat, per=58, seed=5):
    """centre parting, wavy strands drawn to two ties beside the neck, two springy bunches"""
    rng = np.random.default_rng(seed); C = A3(0, .018, 1.690); K = 34; out = []; fr = []
    def onhead(d, h):          # point above the scalp in direction d
        lo, hi = np.zeros(len(d)) + .10, np.zeros(len(d)) + .26
        for _ in range(16): m = (lo + hi) / 2; i = k_skull(C + d * m[:, None]) < 0; lo = np.where(i, m, lo); hi = np.where(i, hi, m)
        return C + d * (lo + h)[:, None]
    for q in (1, -1):
        tie = A3(q * .166, .030, 1.590); dt = unit(tie - C)
        for li in range(330):
            s = rng.random(); a = math.radians(-34 + 196 * s) if li % 3 else math.radians(rng.uniform(-46, 20)); xo = rng.uniform(.004, .05) if li % 3 else rng.uniform(.01, .13); r0 = unit(A3(q * xo / .16, -math.cos(a), math.sin(a) + (.75 if li % 3 == 0 else 0)) if li % 3 == 0 else A3(q * xo / .16, -math.cos(a + .85), math.sin(a + .85))); w = np.arccos(np.clip(r0 @ dt, -1, 1)); u = np.linspace(0, 1, K); G = (np.sin((1 - u) * w)[:, None] * r0 + np.sin(u * w)[:, None] * dt) / max(math.sin(w), 1e-3); lift = rng.uniform(.004, .017); wv = rng.uniform(.0040, .0092); f0 = rng.uniform(6.5, 10.5) * w; ph = rng.uniform(0, 6.28); base = onhead(unit(G), lift * np.sin(np.pi * np.clip(u * .9 + .1, 0, 1)) * np.minimum(1, 6 * u) - .002 + .005 * np.minimum(1, 6 * u)); side = unit(np.cross(np.gradient(base, axis=0), base - C)); nn = unit(base - C); base = base + side * (wv * np.sin(u * f0 * 2.2 + ph) * np.minimum(1, 4 * u))[:, None] + nn * (wv * .9 * np.cos(u * f0 * 2.2 + ph) * np.minimum(1, 4 * u))[:, None]
            jt = rng.normal(0, 1, (per, 2)); jt /= np.maximum(1, np.linalg.norm(jt, axis=1, keepdims=True) / 1.4); rad = .0060 * np.minimum(1, .25 + 5 * u) * (1 - .35 * u); jt = jt * rng.uniform(.8, 1.3, (per, 1)); S = base[None] + side[None] * (jt[:, :1] * rad)[..., None] + nn[None] * (jt[:, 1:] * rad * .7)[..., None]; out.append(S)
        for li in range(170):           # corkscrew curls of the bunch
            a0 = rng.uniform(0, 6.28); ro = rng.random() ** .5; L = rng.uniform(.115, .185); u = np.linspace(0, 1, K); dr = A3(q * (.55 + .25 * math.cos(a0) * ro), .75 * math.sin(a0) * ro - .10, 0); ax = tie + A3(q * .006, 0, 0) + dr * (.105 * np.sin(np.pi * np.minimum(u * .78, .5)) * (1 - .22 * u ** 2))[:, None] + A3(0, 0, -1) * (L * u ** 1.15 - .016 * np.sin(np.pi * np.minimum(1, u * 2.2)))[:, None]; ax += A3(math.cos(a0), math.sin(a0), 0) * (.017 * ro * np.sin(np.pi * np.clip(u, .0, .9)))[:, None]; tn = rng.uniform(2.4, 3.6) * 6.28; rh = rng.uniform(.0085, .0150) * np.minimum(1, u * 5) * (1 - .25 * u); ph = rng.uniform(0, 6.28); sg = rng.choice((1, -1)); base = ax + np.stack([np.cos(u * tn * sg + ph) * rh, np.sin(u * tn * sg + ph) * rh, 0 * u], 1); m = per // 2 + 8; jt = rng.normal(0, .0021, (m, 1, 3)) * (.7 + .9 * u)[None, :, None]; out.append(base[None] + jt)
        fl = 420; d = unit(rng.normal(0, 1, (fl, 3)) * A3(.8, .8, .5) + A3(q * .5, -.1, .75)); p = onhead(d, np.full(fl, .008)); dd = unit(rng.normal(0, .6, (fl, 3)) + d * .7 + A3(q * .5, 0, -.2)); u = np.linspace(0, 1, K); ph = rng.uniform(0, 6.28, (fl, 1)); cc = np.stack([np.cos(ph + u * 9), np.sin(ph + u * 9), np.sin(ph * 2 + u * 7)], -1) * (.0035 * u)[None, :, None]; fr.append(p[:, None] + dd[:, None] * (rng.uniform(.012, .034, (fl, 1)) * u)[..., None] + cc)
    S = np.concatenate(out + fr); hz = 1.575 + .215 * ss(.0, -.12, S[..., 1]) - .030 * ss(.02, .12, np.abs(S[..., 0])) * ss(-.02, -.12, S[..., 1]); bad = ((S[..., 1] < .0) & (np.abs(S[..., 0]) < .152) & (S[..., 2] < hz - .012) & (S[..., 2] > 1.54)).any(1); bad |= ((S[..., 1] < -.040) & (S[..., 2] < 1.60) & (np.abs(S[..., 0]) < .150)).any(1); S = S[~bad]; return curves(name + 'Hair', S, np.interp(np.linspace(0, 1, K), [0, .8, 1], [.00048, .00042, .00012]), mat, ao)
# ------------------------------------------------------------------ materials
def weave(m, scale=2000., strength=.45, fuzz=.35):
    """knitted cloth: two crossing waves plus uneven yarn; stays on the surface"""
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']; at = N('ShaderNodeAttribute'); at.attribute_name = 'Rest'; sp = N('ShaderNodeSeparateXYZ'); L(at.outputs['Vector'], sp.inputs[0])
    def mt(op, a, bb=None, v=None):
        q = N('ShaderNodeMath'); q.operation = op; L(a, q.inputs[0]) if not isinstance(a, float) else setattr(q.inputs[0], 'default_value', a)
        if bb is not None: L(bb, q.inputs[1])
        if v is not None: q.inputs[1].default_value = v
        return q.outputs[0]
    ang = mt('ARCTAN2', sp.outputs[0], sp.outputs[1]); xx = mt('MULTIPLY', ang, v=scale * .16); zz = mt('MULTIPLY', sp.outputs[2], v=scale); ab = mt('ABSOLUTE', mt('SINE', xx)); zig = mt('SINE', mt('ADD', zz, mt('MULTIPLY', ab, v=2.2))); h = mt('MULTIPLY', mt('ADD', zig, v=1.), mt('POWER', ab, v=.5)); ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 260; ns.inputs['Detail'].default_value = 3; L(at.outputs['Vector'], ns.inputs[0]); hh = mt('ADD', h, mt('MULTIPLY', ns.outputs[0], v=1.1)); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = .0016; L(hh, bp.inputs['Height'])
    old = b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].links else None
    if old: L(old, bp.inputs['Normal'])
    L(bp.outputs[0], b.inputs['Normal']); col = tuple(b.inputs['Base Color'].default_value); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = tuple(c * .55 for c in col[:3]) + (1,); mx.inputs[7].default_value = tuple(min(1, c * 1.25) for c in col[:3]) + (1,); r = N('ShaderNodeMapRange'); r.inputs['From Max'].default_value = 2.4; L(hh, r.inputs[0]); L(r.outputs[0], mx.inputs[0]); L(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .92; b.inputs['Sheen Weight'].default_value = fuzz; b.inputs['Sheen Roughness'].default_value = .4; b.inputs['Sheen Tint'].default_value = tuple(min(1, c * 1.5 + .1) for c in col[:3]) + (1,); return m
def skin2(m):
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Subsurface Weight'].default_value = .55; b.inputs['Subsurface Scale'].default_value = .020; b.inputs['Subsurface Radius'].default_value = (1, .36, .20); b.inputs['Roughness'].default_value = .56; b.inputs['Coat Weight'].default_value = .03; b.inputs['Coat Roughness'].default_value = .30
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 5; L(T.restnode(nt, (16, 16, 16)).outputs[0], n.inputs[0]); src = b.inputs['Base Color'].links[0].from_socket; h = N('ShaderNodeHueSaturation'); r = N('ShaderNodeMapRange'); r.inputs['To Min'].default_value = .86; r.inputs['To Max'].default_value = 1.12; L(n.outputs[0], r.inputs[0]); L(r.outputs[0], h.inputs['Value']); L(src, h.inputs['Color']); L(h.outputs[0], b.inputs['Base Color'])
def cornea(name, ao, s, q):
    C = A3(q * T.EX, T.EY, T.EZ); m = bpy.data.materials.get('PixCornea')
    if not m: m = simple('PixCornea', color=(1, 1, 1), rough=.02); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.12; b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .02
    n, V, F = 48, [], []; A = np.radians(np.linspace(0, 100, 26)); R = T.ER + .0008
    for a in A: r = R + .0036 * math.exp(-(math.degrees(a) / 24) ** 4); V += [C + r * A3(math.sin(a) * math.cos(b_), -math.cos(a), math.sin(a) * math.sin(b_)) for b_ in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for j in range(len(A) - 1): F += [[j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n] for i in range(n)]
    o = new_mesh(f'{name}Cornea{s}', V, F, m); T.rigid(o, ao, f'eye_{s}'); o.visible_shadow = False; return o
def build(name='Man', child=False, **k):
    """the figure of toon.build with new head shapes, strands and cloth"""
    keep = {n: getattr(T, n) for n in ('FR', 'FK', 'ARM', 'IRIS', 'MW', 'EX', 'EY', 'EZ', 'ER', 'skull', 'face', 'kface', 'hair')}
    if child: T.EX, T.EY, T.EZ, T.ER = .061, -.098, 1.640, .0500; T.skull = k_skull; T.kface = k_face; T.hair = lambda P: smax(k_skull(P) - .0045, -(P[..., 2] - (1.575 + .215 * ss(.0, -.12, P[..., 1]) - .030 * ss(.02, .12, np.abs(P[..., 0])) * ss(-.02, -.12, P[..., 1]))), .012)
    else: T.EX, T.EY, T.EZ, T.ER = .054, -.114, 1.650, .0430; T.skull = m_skull; T.face = m_face
    T.FR, T.FK = .92, .0055
    T.ARM = (.044, .040, .040, .041, .029) if child else (.050, .045, .044, .047, .032)
    T.IRIS, T.MW = (1.22, .045) if child else (1.10, .046)
    try:
        shr = T.shrink; T.shrink = lambda *a: None; ao = T.build(name, child=child, beard_on=False, **k); f = k_face if child else m_face; hm = hairmat(name + 'Strand', .80 if child else .84, .42)
        for o in [o for o in bpy.data.objects if o.parent == ao and 'Brow' in o.name]: bpy.data.objects.remove(o)
        for s, q in (('l', 1), ('r', -1)): cornea(name, ao, s, q)
        if child: kidhair(name, ao, hm); brows(name, ao, f, hm, 900, .55, 1.716)
        else: v, t = sculpt(f, (-.20, -.24, 1.40), (.20, .06, 1.70), .005); beard(name, ao, f, v, t, hm); brows(name, ao, f, hm, 2000, 1.15, 1.716)
        headweights(name, k_skull if child else m_skull)
        for n, sc in ((name + 'Shirt', 2000.), (name + 'Jeans', 2400.), (name + 'Rib', 2000.)):
            if n in bpy.data.materials: weave(bpy.data.materials[n], sc)
        if not bpy.data.materials['ToonSkin'].get('pix'): skin2(bpy.data.materials['ToonSkin']); lb = bpy.data.materials['ToonLid'].node_tree.nodes['Principled BSDF']; lb.inputs['Subsurface Weight'].default_value = .5; lb.inputs['Subsurface Scale'].default_value = .012; bpy.data.materials['ToonSkin']['pix'] = 1
        if child: shr(name, ao); squeeze(name, ao)
    finally: [setattr(T, n, v) for n, v in keep.items()]; T.shrink = shr
    return ao
def headweights(name, sk):
    """the whole skull and jaw turn with the head bone (the strands do too); only the neck column bends"""
    o = bpy.data.objects[name + 'Head']; n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); inside = ss(.030, .010, sk(v)); wt = np.maximum(inside, ss(1.40, 1.49, v[:, 2])); wt = np.round(wt, 2); H, K = o.vertex_groups['head'], o.vertex_groups['neck_01']
    for q in np.unique(wt): i = np.where(wt == q)[0].tolist(); H.add(i, float(q), 'REPLACE'); K.add(i, float(1 - q), 'REPLACE')
def squeeze(name, ao):
    """same child proportions for the strands (they are given in grown-up coordinates)"""
    for o in bpy.data.objects:
        if o.parent == ao and o.type == 'CURVES':
            a = o.data.attributes['position']; c = np.empty(len(a.data) * 3, np.float32); a.data.foreach_get('vector', c); a.data.foreach_set('vector', T.childmap(c.reshape(-1, 3)).astype(np.float32).ravel()); b = ao.data.bones['head']; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
