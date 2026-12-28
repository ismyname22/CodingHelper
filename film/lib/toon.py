"""the man as an animation-film character: every part is sculpted from smoothly blended volumes, so there is no uncanny half realism.
Same bone names as the robot, plus eyes and eyelids that really turn round the eyeball."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
from skimage.measure import marching_cubes
from human import new_mesh, nodes, setp
from robot import simple, emissive
A3 = lambda *a: np.array(a, float)
# ------------------------------------------------------------------ volumes
def ell(P, c, r):
    q = (P - A3(*c)) / A3(*r); k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / A3(*r), axis=-1); return k0 * (k0 - 1) / (k1 + 1e-9)
def cap(P, a, b, ra, rb=None):
    a, b = A3(*a), A3(*b); rb = ra if rb is None else rb; d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def rbox(P, c, h, r, R=None):
    q = P - A3(*c); q = q @ R if R is not None else q; q = np.abs(q) - (A3(*h) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -su(-a, -b, k)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sculpt(f, lo, hi, h):
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); F = f(G); v, t, _, _ = marching_cubes(F, 0, spacing=(h,) * 3); v = v + A3(*lo)
    # project onto the true surface once: removes the last trace of the grid
    e = h * .5; g = np.stack([f(v + e * np.eye(3)[i]) - f(v - e * np.eye(3)[i]) for i in range(3)], -1) / (2 * e); v = v - np.clip(f(v) / np.maximum((g ** 2).sum(-1), .3), -h * .6, h * .6)[:, None] * g; t = t[:, ::-1]
    # relax along the surface: the grid leaves slivers, which would shade as dark specks
    E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); n = np.maximum(np.bincount(E[:, 0], minlength=len(v)), 1)
    for _ in range(4):
        S = np.stack([np.bincount(E[:, 0], v[E[:, 1], k], len(v)) for k in range(3)], 1) / n[:, None] - v; nn = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6); v = v + .6 * (S - nn * (S * nn).sum(1, keepdims=True)) + .12 * nn * (S * nn).sum(1, keepdims=True)
    return v, t
# ------------------------------------------------------------------ head
EY, EX, EZ, ER = -.100, .058, 1.640, .0485; IRIS = 1.0; MW = .037; ARM = (.049, .051, .052, .057, .036); FR = 1.0; FK = .009
def skull(P):
    x = P.copy(); x[..., 0] = np.sqrt(x[..., 0] ** 2 + 1e-6)
    d = su(ell(P, (0, .014, 1.690), (.148, .162, .150)), ell(P, (0, -.012, 1.548), (.124, .126, .112)), .09); d = su(d, ell(x, (.066, -.088, 1.572), (.046, .040, .040)), .05); d = su(d, ell(x, (.050, -.112, 1.702), (.052, .026, .018)), .045)
    return d
def face(P):
    x = P.copy(); x[..., 0] = np.sqrt(x[..., 0] ** 2 + 1e-6); d = skull(P); d = smax(d, -ell(x, (EX, EY - .032, EZ), (.052, .040, .046)), .022)
    d = su(d, cap(P, (0, -.128, 1.650), (0, -.166, 1.600), .013, .019), .022); d = su(d, ell(P, (0, -.170, 1.592), (.027, .027, .023)), .014); d = su(d, ell(x, (.021, -.153, 1.586), (.014, .017, .013)), .008)
    e = ell(x, (.158, .016, 1.622), (.019, .034, .046)); e = smax(e, -ell(x, (.178, .008, 1.626), (.014, .019, .029)), .010); d = su(d, e, .016)
    d = su(d, cap(P, (0, .022, 1.34), (0, .014, 1.54), .071, .064), .030); return d
def cheekline(P):
    """height of the upper beard edge round the head"""
    az = np.degrees(np.arctan2(np.abs(P[..., 0]), -P[..., 1] + .01)); return np.interp(az, [0, 8, 24, 42, 62, 80, 92, 180], [1.574, 1.576, 1.560, 1.553, 1.572, 1.612, 1.650, 1.655]), az
def beard(P, grooves=True):
    zl, az = cheekline(P); base = skull(P); base = su(base, ell(P, (0, -.060, 1.462), (.088, .074, .058)), .06)
    th = .020 * ss(0, .045, zl - P[..., 2]) * ss(98, 78, az) + .001; th = th + .006 * ss(26, 6, az) * ss(.05, .012, zl - P[..., 2])
    if grooves: a_ = np.arctan2(np.abs(P[..., 0]) + .004, -P[..., 1]); q_ = 1 - np.abs(np.sin(a_ * 11 + 7 * (P[..., 2] - 1.5) + .5 * np.sin(P[..., 2] * 55 + a_ * 3))); th = th - .0030 * q_ ** 3 * ss(.0, .035, zl - P[..., 2])
    d = base - th; d = smax(d, P[..., 2] - zl, .010); d = smax(d, (az - 97) * .0024, .010); d = smax(d, -(P[..., 2] - 1.400), .02); d = smax(d, P[..., 1] - .035, .012); return d
def tash(P):
    """moustache: two soft wings"""
    x = P.copy(); x[..., 0] = np.sqrt(x[..., 0] ** 2 + 1e-5); g = .0007 * np.sin(x[..., 0] * 190 + P[..., 2] * 260)
    return su(cap(x, (.006, -.158, 1.566), (.036, -.150, 1.560), .0125, .012), cap(x, (.036, -.150, 1.560), (.066, -.120, 1.538), .012, .005), .012) - g
def front(f, x, z, y0=-.26, y1=0.):
    """first surface met when looking at the face from the front"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); y = np.full(x.shape, y0)
    for _ in range(60): d = f(np.stack([x, y, z], -1)); y = np.minimum(y + np.maximum(d, 0) * .8, y1)
    return y
# ------------------------------------------------------------------ skeleton
def skeleton(name):
    J = {'pelvis': ((0, 0, .86), (0, 0, .94)), 'spine_01': ((0, 0, .94), (0, 0, 1.03)), 'spine_02': ((0, 0, 1.03), (0, 0, 1.14)), 'spine_03': ((0, 0, 1.14), (0, 0, 1.32)), 'neck_01': ((0, .016, 1.375), (0, .010, 1.44)), 'head': ((0, .008, 1.45), (0, .008, 1.70))}
    P = dict(pelvis='Root', spine_01='pelvis', spine_02='spine_01', spine_03='spine_02', neck_01='spine_03', head='neck_01')
    for s, q in (('l', 1), ('r', -1)):
        sh, el, wr = Vector((q * .205, .004, 1.305)), Vector((q * .365, .012, 1.075)), Vector((q * .490, -.030, .870)); J[f'clavicle_{s}'] = ((q * .05, 0, 1.305), sh); J[f'upperarm_{s}'] = (sh, el); J[f'lowerarm_{s}'] = (el, wr); d = (wr - el).normalized()
        P[f'clavicle_{s}'] = 'spine_03'; P[f'upperarm_{s}'] = f'clavicle_{s}'; P[f'lowerarm_{s}'] = f'upperarm_{s}'; P[f'hand_{s}'] = f'lowerarm_{s}'; J[f'hand_{s}'] = (wr, wr + d * .06)
        for nm, fy, ls in (('index', -.034, (.036, .028, .022)), ('middle', -.004, (.040, .030, .023)), ('ring', .026, (.034, .026, .021))):
            b0 = wr + d * .090 + Vector((0, fy, 0)); pr = f'hand_{s}'
            for k, l in enumerate(ls): b1 = b0 + (d + Vector((0, fy * 1.6, 0))).normalized() * l; J[f'{nm}_0{k+1}_{s}'] = (b0, b1); P[f'{nm}_0{k+1}_{s}'] = pr; pr = f'{nm}_0{k+1}_{s}'; b0 = b1
        b0 = wr + d * .030 + Vector((0, -.030, 0)); pr = f'hand_{s}'; td = (d * .75 + Vector((-q * .15, -.65, 0))).normalized()
        for k, l in enumerate((.034, .030, .024)): b1 = b0 + td * l; J[f'thumb_0{k+1}_{s}'] = (b0, b1); P[f'thumb_0{k+1}_{s}'] = pr; pr = f'thumb_0{k+1}_{s}'; b0 = b1; td = (td + d * .25).normalized()
        hp, kn, an = Vector((q * .098, 0, .86)), Vector((q * .108, -.012, .475)), Vector((q * .112, .015, .085)); J[f'thigh_{s}'] = (hp, kn); J[f'calf_{s}'] = (kn, an); J[f'foot_{s}'] = (an, an + Vector((0, -.12, -.06))); J[f'ball_{s}'] = (an + Vector((0, -.12, -.06)), an + Vector((0, -.18, -.06)))
        P[f'thigh_{s}'] = 'pelvis'; P[f'calf_{s}'] = f'thigh_{s}'; P[f'foot_{s}'] = f'calf_{s}'; P[f'ball_{s}'] = f'foot_{s}'
        c = Vector((q * EX, EY, EZ))
        for b in ('eye', 'lidu', 'lidl'): J[f'{b}_{s}'] = (c, c + Vector((0, -.03, 0))); P[f'{b}_{s}'] = 'head'
    arm = bpy.data.armatures.new(name + 'Rig'); ao = bpy.data.objects.new(name + 'Rig', arm); bpy.context.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    e = arm.edit_bones.new('Root'); e.head = (0, .05, 0); e.tail = (0, -.05, 0)
    for b, (h, t) in J.items(): e = arm.edit_bones.new(b); e.head = h; e.tail = t
    for b, p in P.items(): arm.edit_bones[b].parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); ao['toon'] = 1; return ao, J
def restpos(o): n = len(o.data.vertices); c = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', c); a = o.data.attributes.get('Rest') or o.data.attributes.new('Rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', c); return o
def restnode(nt, scale): N = nt.nodes.new; a = N('ShaderNodeAttribute'); a.attribute_name = 'Rest'; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; nt.links.new(a.outputs['Vector'], mp.inputs[0]); return mp
def bumpy(m, scale, strength, dist, detail=2):
    """soft irregularities that stay on the surface"""
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; L(restnode(nt, scale).outputs[0], n.inputs[0]); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist; L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal']); return m
def mesh(name, v, t, mat, ao, J, bones, soft, col=None):
    """soft: metres over which one bone hands over to the next"""
    ob = new_mesh(name, v, t, mat); me = ob.data
    if isinstance(bones, str): ob.vertex_groups.new(name=bones).add(range(len(v)), 1, 'REPLACE')
    else:
        D = np.stack([cap(v, *J[b], 0) for b in bones], 1); W = np.exp(-(D - D.min(1, keepdims=True)) / soft); W[W < .02] = 0; W /= W.sum(1, keepdims=True)
        # evening out the weights over the surface keeps bends round
        E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); n = np.zeros(len(v)); np.add.at(n, E.ravel(), 1)
        for _ in range(12): S = np.zeros_like(W); np.add.at(S, E[:, 0], W[E[:, 1]]); np.add.at(S, E[:, 1], W[E[:, 0]]); W = .5 * W + .5 * S / n[:, None]
        for i, b in enumerate(bones):
            g = ob.vertex_groups.new(name=b); w = np.round(W[:, i], 2)
            for q in np.unique(w):
                if q > .015: g.add(np.where(w == q)[0].tolist(), float(q), 'REPLACE')
    if col is not None: a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[col, np.ones(len(v))].astype(np.float32).ravel())
    m = ob.modifiers.new('arm', 'ARMATURE'); m.object = ao; m.use_deform_preserve_volume = 'Torso' not in name; ob.parent = ao; return restpos(ob)
def skinmat(name, rough=.52):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, b = nodes(name); setp(b, rough=rough); a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; nt.links.new(a.outputs[0], b.inputs['Base Color']); setp(b, sss=.30, spec=.42); b.inputs['Subsurface Radius'].default_value = (1, .32, .18); b.inputs['Subsurface Scale'].default_value = .014; return bumpy(m, (55, 55, 55), .10, .002, 3)
def strands(m, col):
    """combed hair: noise stretched downwards drives colour and a fine relief"""
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']; mp = restnode(nt, (330, 330, 26)); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 3; n.inputs['Distortion'].default_value = .6; L(mp.outputs[0], n.inputs[0]); r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = .34, .68; e[0].color = (*[c * .45 for c in col], 1); e[1].color = (*[min(1, c * 2.1 + .002) for c in col], 1); L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color']); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .0014; L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
SKIN = A3(.72, .400, .270)
def skincol(v):
    c = np.tile(SKIN, (len(v), 1)); x = np.abs(v[:, 0]); r = np.exp(-(((x - .082) / .034) ** 2 + ((v[:, 2] - 1.585) / .026) ** 2)) * (v[:, 1] < -.04) * .50 + np.exp(-(np.linalg.norm(v - A3(0, -.185, 1.592), axis=1) / .032) ** 2) * .45 + (x > .150) * (np.abs(v[:, 2] - 1.622) < .06) * .35; r = np.clip(r, 0, .7)[:, None]
    c = c * (1 - r) + A3(.74, .250, .170) * r; s = ss(.02, -.10, -v[:, 1]) * ss(1.60, 1.70, v[:, 2]) * ss(1.83, 1.74, v[:, 2]) * .10; return c * (1 - s[:, None])
# ------------------------------------------------------------------ build
# ------------------------------------------------------------------ child
def kface(P):
    """round cheeks, small nose, short thin neck"""
    x = P.copy(); x[..., 0] = np.sqrt(x[..., 0] ** 2 + 1e-6); d = skull(P); d = su(d, ell(P, (0, -.020, 1.548), (.132, .128, .096)), .05); d = su(d, ell(x, (.070, -.088, 1.560), (.056, .044, .044)), .04); d = smax(d, -ell(x, (EX, EY - .036, EZ + .002), (.050, .036, .043)), .012)
    d = su(d, ell(P, (0, -.150, 1.594), (.0185, .020, .0155)), .020); e = ell(x, (.158, .016, 1.614), (.017, .030, .040)); e = smax(e, -ell(x, (.178, .008, 1.618), (.012, .016, .024)), .010); d = su(d, e, .016); return su(d, cap(P, (0, .022, 1.34), (0, .018, 1.54), .062, .055), .022)
def curls():
    """dark curls: centre parting, two bunches tied beside the neck"""
    r = np.random.default_rng(3); B = []
    for q in (1, -1):
        for i in range(15): u = i / 14; a = i * 2.4; rr = .026 + .020 * math.sin(math.pi * min(1, u * 1.15)); B.append((q * (.172 + .030 * math.sin(math.pi * u) + .020 * math.cos(a)), .018 + .026 * math.sin(a), 1.590 - .150 * u, rr + r.uniform(-.003, .004)))
        for i in range(9): u = i / 8; B.append((q * (.060 + .105 * u), -.112 + .105 * u ** 1.4, 1.800 - .075 * u ** 1.6, .024 + r.uniform(-.003, .004)))          # soft waves along the forehead
    for i in range(46):
        a, b = r.uniform(0, 2 * math.pi), r.uniform(-.1, 1.35); n = A3(math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))
        if n[1] > -.35 or n[2] > .8: p = A3(0, .016, 1.690) + n * A3(.158, .172, .160); B.append((*p, r.uniform(.020, .030)))
    return B
def hair(P, B=[]):
    B = B or curls(); x = np.abs(P[..., 0]); d = ell(P, (0, .018, 1.692), (.166, .180, .166)); d = smax(d, -(P[..., 2] - (1.560 + .230 * ss(-.02, -.12, P[..., 1]) - .028 * ss(.02, .12, x) * ss(-.02, -.12, P[..., 1]))), .02)
    for c in B: d = su(d, np.linalg.norm(P - A3(*c[:3]), axis=-1) - c[3], .012)
    return d + .010 * np.exp(-(x / .006) ** 2) * (P[..., 2] > 1.70)
def childmap(v):
    """grown-up proportions -> child: head stays big, body gets short"""
    v = np.asarray(v, float); z = v[..., 2]; f = lambda q: np.interp(q, [-1, 0, 1.38, 1.455, 2.455], [-.6, 0, .828, .852, 1.652]); k = .66 + (.80 - .66) * ss(1.36, 1.46, z); o = v.copy(); o[..., 0] = v[..., 0] * k; o[..., 1] = .008 + (v[..., 1] - .008) * k; o[..., 2] = f(z); return o
def shrink(name, ao):
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.parent != ao: continue
        K = o.data.shape_keys.key_blocks if o.data.shape_keys else []
        for b in [k.data for k in K] + [o.data.vertices]: c = np.empty(len(b) * 3); b.foreach_get('co', c); b.foreach_set('co', childmap(c.reshape(-1, 3)).ravel())
        o.data.update()
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for e in ao.data.edit_bones: h, t = childmap(np.array([e.head, e.tail])); e.head, e.tail = h, t
    bpy.ops.object.mode_set(mode='OBJECT'); ao['eye_h'] = float(childmap([[0, 0, EZ]])[0, 2]); ao['neck'] = float(childmap([[0, 0, 1.45]])[0, 2]); ao['k'] = .62
def chestprint(name, txt, f, mat, ao, J):
    cu = bpy.data.curves.new(name + 'Txt', 'FONT'); cu.body = txt; cu.size = .098; cu.align_x = 'CENTER'; cu.shear = .25; cu.offset = .0012; o = bpy.data.objects.new('tmp', cu); bpy.context.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(2): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .010], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
    V = np.array([v.co for v in bm.verts]); F = [[v.index for v in q.verts] for q in bm.faces]; bm.free(); X, Z = V[:, 0] * 1.0, 1.205 + V[:, 1]; Y = front(f, X, Z) - .0035; return mesh(name + 'Print', np.c_[X, Y, Z], np.array(F), mat, ao, J, ('spine_02', 'spine_03'), .05)
def build(name='Man', shirt=(.040, .045, .060), pants=(.050, .110, .240), hair_=(.020, .012, .009), beard_on=True, young=False, child=False):
    ao, J = skeleton(name); skin = skinmat('ToonSkin'); hm = simple(name + 'Hair', color=hair_, rough=.62); black = simple('ToonFrame', color=(.012, .012, .014), rough=.28); grey = simple('ToonTemple', color=(.26, .28, .31), rough=.4)
    v, t = sculpt(kface if child else face, (-.21, -.255, 1.34), (.21, .20, 1.86), .0045); mesh(name + 'Head', v, t, skin, ao, J, ('head', 'neck_01'), .03, skincol(v))
    if beard_on:
        bf = (lambda P: su(beard(P), tash(P), .010)); v, t = sculpt(bf, (-.18, -.23, 1.38), (.18, .06, 1.67), .0038); strands(hm, hair_); mesh(name + 'Beard', v, t, hm, ao, J, 'head', 0)
    if child: strands(hm, hair_); v, t = sculpt(hair, (-.27, -.20, 1.34), (.27, .24, 1.92), .0050); mesh(name + 'Curls', v, t, hm, ao, J, 'head', 0); [tube(f'{name}Tie{q}', [(q * .166 + .020 * math.cos(a), .016 + .020 * math.sin(a), 1.592) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)], [.008] * 14, simple('KidTie', color=(.70, .72, .80), rough=.6), ao, 'head', closed=True) for q in (1, -1)]
    surf = (lambda P: np.minimum(np.minimum(beard(P, False) - .002, face(P)), tash(P))) if beard_on else (kface if child else face)
    facial(name, ao, surf, hm, skin, beard_on); specs(name, ao, black, grey) if not child else specs(name, ao, simple('KidFrame', color=(.23, .085, .13), rough=.3), simple('KidTemple', color=(.45, .20, .27), rough=.3), 1.0, .0036, .0475)
    # --- body
    cl = bumpy(simple(name + 'Shirt', color=shirt, rough=.82), (22, 22, 13), .45, .016, 2); jn = simple(name + 'Jeans', color=pants, rough=.85)
    def sh_(P):
        d = ell(P, (0, .004, 1.215), (.200, .130, .150)); d = su(d, ell(P, (0, -.012, 1.03), (.164, .134, .160)), .10); d = su(d, rbox(P, (0, -.002, .895), (.164, .122, .10), .09), .08)
        x = P.copy(); x[..., 0] = np.sqrt(x[..., 0] ** 2 + 1e-6); d = su(d, cap(x, (.04, .014, 1.335), (.205, .006, 1.292), .058, .074), .06); d = su(d, cap(P, (0, .014, 1.30), (0, .014, 1.385), .100, .088), .05); d = su(d, cap(x, (.205, .006, 1.292), (.300, .010, 1.166), .074, .076), .05); d = smax(d, P[..., 2] - (1.378 + .20 * (P[..., 1] - .014)), .004)
        a, b = A3(.205, .004, 1.305), A3(.365, .012, 1.075); n = (b - a) / np.linalg.norm(b - a); cut = (x - (a + (b - a) * .60)) @ n; d = np.where(x[..., 0] > .17, smax(d, cut, .008), d); X, Y, Z = x[..., 0], P[..., 1], P[..., 2]; rg = lambda q: (1 - np.abs(np.sin(q))) ** 2; sg = np.sign(P[..., 0])
        d = d - .0085 * rg(52 * (Z - .30 * X * (1 + .3 * sg) + .012 * np.sin(17 * X + 3 * sg) + .10 * Y)) * ss(.855, .90, Z) * ss(1.09, .97, Z) * (.35 + .65 * ss(.02, .13, X)); d = d - .0085 * rg(42 * (Z - .95 * (X - .16) + .02 * sg * Y)) * ss(.105, .155, X) * ss(1.12, 1.18, Z) * ss(1.31, 1.25, Z) * ss(.33, .27, X)
        return smax(d, .835 - P[..., 2], .010)
    v, t = sculpt(sh_, (-.36, -.17, .82), (.36, .18, 1.42), .0065); T = ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r'); mesh(name + 'Torso', v, t, cl, ao, J, T, .035)
    def col_(P): R = np.hypot(P[..., 0] / 1.10, P[..., 1] - .014); zc = 1.378 + .20 * (P[..., 1] - .014); return np.hypot(R - .0845, (P[..., 2] - zc) * .62) - .0085
    v, t = sculpt(col_, (-.12, -.12, 1.34), (.12, .14, 1.43), .0035); mesh(name + 'Collar', v, t, simple(name + 'Rib', color=[c * .75 for c in shirt], rough=.85), ao, J, ('spine_03', 'neck_01'), .03)
    def pt_(P):
        d = None
        for q in (1, -1):
            hp, kn, an = (np.array(J[f'{b}_{"l" if q > 0 else "r"}'][0]) for b in ('thigh', 'calf', 'foot')); e = su(cap(P, hp, kn, .094, .070), cap(P, kn, an + A3(0, 0, .015), .069, .060), .03); d = e if d is None else su(d, e, .018)
        d = su(d, rbox(P, (0, .000, .870), (.140, .102, .075), .065), .05); return smax(smax(d, .072 - P[..., 2], .008), P[..., 2] - .925, .01)
    v, t = sculpt(pt_, (-.23, -.14, .05), (.23, .14, .97), .0075); mesh(name + 'Legs', v, t, jn, ao, J, ('pelvis', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r'), .028)
    for s, q in (('l', 1), ('r', -1)):
        lj = lambda b: J[f'{b}_{s}']
        def arm_(P):
            a, e, w = (np.array(lj(b)[0]) for b in ('upperarm', 'lowerarm', 'hand')); a = a + (e - a) * .56; d = su(cap(P, a, e, ARM[0], ARM[1]), cap(P, e, e + (w - e) * .32, ARM[2], ARM[3]), .03); d = su(d, cap(P, e + (w - e) * .32, w, ARM[3], ARM[4]), .02); dr = (w - e) / np.linalg.norm(w - e); side = A3(0, 1, 0); side = side - dr * (side @ dr); side /= np.linalg.norm(side); n = np.cross(dr, side)
            pc = w + dr * .055; R = np.stack([dr, side, n], 1); d = su(d, rbox(P, pc, (.053, .049, .024), .022, R), .024)
            for nm, r in (('index', .0172), ('middle', .0176), ('ring', .0164)):
                f = None
                for k in (1, 2, 3): h, tt = J[f'{nm}_0{k}_{s}']; g = cap(P, h, tt, FR * r * (1.04 - .05 * k), FR * r * (.99 - .05 * k)); f = g if f is None else np.minimum(f, g)
                d = su(d, f, FK)
            f = None
            for k in (1, 2, 3): h, tt = J[f'thumb_0{k}_{s}']; g = cap(P, h, tt, .0205 - .001 * k, .0200 - .0015 * k); f = g if f is None else np.minimum(f, g)
            return su(d, f, .016)
        wr = J[f'hand_{s}'][0]; lo = (min(q * .18, q * .66), -.15, .64); hi = (max(q * .18, q * .66), .10, 1.36); v, t = sculpt(arm_, lo, hi, .0048); B = [f'{b}_{s}' for b in ('upperarm', 'lowerarm', 'hand')] + [f'{n}_0{k}_{s}' for n in ('index', 'middle', 'ring', 'thumb') for k in (1, 2, 3)]
        mesh(f'{name}Arm{s.upper()}', v, t, skin, ao, J, B, .012, np.tile(SKIN, (len(v), 1)))
        fx = J[f'foot_{s}'][0][0]
        def shoe(P): d = su(ell(P, (fx, -.095, .045), (.058, .100, .046)), ell(P, (fx, .022, .062), (.052, .066, .062)), .05); return smax(d, .022 - P[..., 2], .006)
        def sole(P): return smax(su(ell(P * A3(1, 1, 0) + A3(0, 0, .02), (fx, -.095, .02), (.064, .110, .5)), ell(P * A3(1, 1, 0) + A3(0, 0, .02), (fx, .022, .02), (.057, .074, .5)), .05), np.abs(P[..., 2] - .014) - .014, .006)
        v, t = sculpt(shoe, (fx - .08, -.22, .0), (fx + .08, .12, .14), .005); mesh(f'{name}Shoe{s.upper()}', v, t, simple('ToonShoe', color=(.74, .72, .68), rough=.6), ao, J, (f'foot_{s}', f'ball_{s}'), .02); v, t = sculpt(sole, (fx - .09, -.23, -.01), (fx + .09, .13, .04), .005); mesh(f'{name}Sole{s.upper()}', v, t, simple('ToonSole', color=(.80, .22, .04), rough=.6), ao, J, (f'foot_{s}', f'ball_{s}'), .02)
    if child: chestprint(name, 'Golden', sh_, simple('KidGold', color=(.60, .36, .055), rough=.35), ao, J); shrink(name, ao)
    return ao
def irisgrad(m):
    if 'grad' in m.node_tree.nodes: return
    nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; a = N('ShaderNodeAttribute'); a.attribute_name = 'Rest'; s = N('ShaderNodeSeparateXYZ'); L(a.outputs['Vector'], s.inputs[0]); g = N('ShaderNodeMapRange'); g.name = 'grad'; g.inputs['From Min'].default_value = EZ - .021; g.inputs['From Max'].default_value = EZ + .017; L(s.outputs[2], g.inputs[0]); r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].color = (.52, .235, .062, 1); e[1].color = (.055, .020, .007, 1); L(g.outputs[0], r.inputs[0]); L(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
def rigid(ob, ao, bone): ob.vertex_groups.new(name=bone).add(range(len(ob.data.vertices)), 1, 'REPLACE'); m = ob.modifiers.new('arm', 'ARMATURE'); m.object = ao; ob.parent = ao; return restpos(ob)
def facial(name, ao, surf, hm, skin, beard_on):
    lid = simple('ToonLid', color=tuple(SKIN * A3(.92, .80, .76)), rough=.5); lash = simple('ToonLash', color=(.02, .012, .010), rough=.6); white = simple('ToonWhite', color=(.86, .85, .82), rough=.16); iris = simple('ToonIris', color=(.150, .060, .018), rough=.15); irisgrad(iris); ring = simple('ToonRing', color=(.030, .012, .006), rough=.15); pup = simple('ToonPupil', color=(.004, .003, .003), rough=.08); spark = emissive('ToonSpark', (1, 1, 1), 3.0)
    for s, q in (('l', 1), ('r', -1)):
        C = A3(q * EX, EY, EZ); n, m = 48, 40; V, F, M = [], [], []            # polar sphere, pole = looking direction; ring angles chosen so that the iris has a crisp edge
        A = np.radians(np.r_[0, 7, *(IRIS * np.array((13.0, 13.4, 19, 24.6, 25.0, 28.6, 29.0))), np.linspace(40, 180, 22)])
        for a in A: V += [C + ER * A3(math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b)) for b in np.linspace(0, 2 * math.pi, n, endpoint=False)]
        for j in range(len(A) - 1):
            mi = 0 if A[j + 1] <= math.radians(13.2 * IRIS) else 1 if A[j + 1] <= math.radians(24.8 * IRIS) else 2 if A[j + 1] <= math.radians(28.8 * IRIS) else 3
            for i in range(n): F.append([j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n]); M.append(mi)
        o = new_mesh(f'{name}Eye{s}', V, F, pup); [o.data.materials.append(k) for k in (iris, ring, white)]; o.data.polygons.foreach_set('material_index', M); rigid(o, ao, f'eye_{s}')
        for nme, up, bone in (('LidU', 1, f'lidu_{s}'), ('LidL', -1, f'lidl_{s}')):   # half shells that turn round the eyeball
            R = ER + .0022; V, F, M = [], [], []; na, nb = 40, 20
            for th in (0, .0032):
                for j in range(nb + 1):
                    el = math.pi * j / nb      # 0 = front edge, over the top, to the back edge
                    for i in range(na + 1): az = math.pi * (i / na); r = R + th; x = -math.cos(az); y_ = -math.sin(az) * math.cos(el); z = math.sin(az) * math.sin(el) * up; V.append(C + r * A3(x, y_, z))
            w = na + 1; off = (nb + 1) * w
            for j in range(nb):
                for i in range(na): f = [off + j * w + i, off + j * w + i + 1, off + (j + 1) * w + i + 1, off + (j + 1) * w + i]; F.append(f if up < 0 else f[::-1]); M.append(0)
            for i in range(na): F.append([i, i + 1, off + i + 1, off + i]); M.append(1 if up > 0 else 0)
            o = new_mesh(f'{name}{nme}{s}', V, F, lid); o.data.materials.append(lash); o.data.polygons.foreach_set('material_index', M); rigid(o, ao, bone)
            if up > 0:      # dark lash line along the edge of the upper lid
                P = [C + (R + .0026) * A3(-math.cos(a), -math.sin(a), 0) for a in np.linspace(math.radians(16), math.radians(164), 28)]; tube(f'{name}Lash{s}', P, [.0012 + .0022 * math.sin(math.pi * i / 27) for i in range(28)], lash, ao, bone)
        d = A3(-.30, -.86, .42); d /= np.linalg.norm(d); bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=.0062, location=C + d * (ER - .0040)); o = bpy.context.object; o.name = f'{name}Spark{s}'; o.data.materials.append(spark); o.data.transform(Matrix.Translation(o.location)); o.location = (0, 0, 0); o.visible_diffuse = False; o.visible_glossy = False; rigid(o, ao, 'head')
    BR = .62 if name == 'Kid' else 1
    # --- brows: thick soft strokes that slide on the forehead
    def brow(q, up=0, inn=0, dn=0):
        P = []; R = []
        for i in range(22):
            u = i / 21; x = q * (.018 + .080 * u + inn * -.004 * (1 - u)); z = 1.7090 + .012 * math.sin(math.pi * min(1, u * 1.15) * .80) - .013 * u ** 3 + up * (.020 + .006 * math.sin(math.pi * u)) + inn * (.015 * (1 - u) ** 2 - .003 * u) - dn * (.016 * (1 - u) + .003)
            P.append((x, z)); R.append((.0104 * BR) * (1 - .62 * u ** 2.2) * (.70 + .30 * min(1, i / 3)))
        X, Z = np.array(P).T; Y = front(skull, X, Z) - .0035; return np.c_[X, Y, Z], R
    for s, q in (('L', 1), ('R', -1)):
        P, R = brow(q); o = tube(f'{name}Brow{s}', P, R, hm, ao, 'head', flat=.62); o.shape_key_add(name='Basis')
        for k, a in (('browUp', dict(up=1)), ('browIn', dict(inn=1)), ('browDn', dict(dn=1))): P2, _ = brow(q, **a); key(o, k + s, tubev(P2, R, .62))
    # --- mouth: lips, teeth, tongue as one sheet lying on the beard
    lipm = simple('ToonLip', color=(.50, .185, .140), rough=.42); dark = simple('ToonMouth', color=(.045, .006, .008), rough=.8); tooth = simple('ToonTooth', color=(.86, .84, .78), rough=.3); tong = simple('ToonTongue', color=(.52, .10, .095), rough=.5); nu = 36; MZ = 1.531
    def mouth(smile=0, open=0, wide=0, pucker=0, sad=0, press=0, lop=0):
        rows = []; a = MW * (1 + .30 * smile + .20 * wide - .38 * pucker + .02 * sad - .06 * open)
        for r in range(12):
            for i in range(nu + 1):
                u = i / nu * 2 - 1; arc = math.sqrt(max(0, 1 - u * u)); c = 1 - u * u; mid = MZ + smile * (.017 * u * u - .004) - sad * (.013 * u * u - .004) + lop * .008 * u + .0005 * math.cos(3 * math.pi * u) * c * (1 - min(1, open))
                gap = .0007 * arc + open * (.0065 + .0275 * arc + .004 * smile * arc) * arc; topg = mid + gap * .22; bot = mid - gap * .78; tu = (.0052 + .0016 * pucker - .0022 * press - .0008 * smile) * arc ** .8 + .0004; tl = (.0078 + .0020 * pucker - .0034 * press - .0010 * smile) * arc ** .7 + .0004
                if r <= 2: z = topg + tu * (1 - r / 2); o_ = (.0030, .0072, .0040)[r]
                elif r >= 9: z = bot - tl * ((r - 9) / 2); o_ = (.0040, .0086, .0030)[r - 9]
                else: f = (0, .20, .36, .37, .62, .85)[r - 3] ; z = topg + (bot - topg) * f; o_ = .0016
                rows.append((a * u, z, o_ + .004 * pucker * c * (1 if r <= 2 or r >= 9 else 0)))
        X, Z, O = np.array(rows).T; return np.c_[X, front(surf, X, Z) - O, Z]
    B = mouth(); F, M = [], []; w = nu + 1
    for r in range(11):
        for i in range(nu): F.append([(r + 1) * w + i, (r + 1) * w + i + 1, r * w + i + 1, r * w + i]); M.append(0 if r < 2 or r >= 9 else 1 if r == 2 else 2 if r in (3, 4) else 3 if r >= 7 else 1)
    o = new_mesh(name + 'Mouth', B, F, lipm); [o.data.materials.append(k) for k in (dark, tooth, tong)]; o.data.polygons.foreach_set('material_index', M); rigid(o, ao, 'head'); o.shape_key_add(name='Basis')
    for k in ('smile', 'open', 'wide', 'pucker', 'sad', 'press', 'lop'): key(o, k, mouth(**{k: 1}))
def key(o, k, co): sk = o.shape_key_add(name=k); sk.data.foreach_set('co', np.asarray(co, float).ravel()); sk.value = 0; sk.slider_min = -1.5; sk.slider_max = 1.5
def tubev(P, R, flat=1., n=14, closed=False):
    P = np.asarray(P, float); T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); V = []
    for p, t, r in zip(P, T, R):
        s_ = np.cross(t, A3(0, 1, 0)); s_ /= np.linalg.norm(s_) + 1e-9; b = np.cross(s_, t); V += [p + r * (math.cos(a) * s_ + math.sin(a) * flat * b) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    if not closed: V += [P[0] - T[0] * R[0] * .5, P[-1] + T[-1] * R[-1] * .5]
    return np.array(V)
def tube(name, P, R, mat, ao, bone, flat=1., n=14, closed=False):
    V = tubev(P, R, flat, n, closed); k = len(P); F = [[j * n + i, j * n + (i + 1) % n, ((j + 1) % k) * n + (i + 1) % n, ((j + 1) % k) * n + i] for j in range(k if closed else k - 1) for i in range(n)]
    if not closed: F += [[k * n, (i + 1) % n, i] for i in range(n)] + [[k * n + 1, (k - 1) * n + i, (k - 1) * n + (i + 1) % n] for i in range(n)]
    o = new_mesh(name, V, F, mat); o.data.update(); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return rigid(o, ao, bone)
def specs(name, ao, black, grey, e_=2 / 3.0, r_=.0046, h_=.0420):
    """glasses: rounded frames, bent slightly round the face"""
    fy = lambda x: -.1840 + 2.6 * x * x
    for q in (1, -1):
        P = []
        for a in np.linspace(0, 2 * math.pi, 56, endpoint=False):
            c, s = math.cos(a), math.sin(a); e = e_; x = q * (EX + .004) + .0525 * math.copysign(abs(c) ** e, c); z = EZ - .002 + h_ * math.copysign(abs(s) ** e, s); x += .004 * q * (s if s > 0 else 0) * abs(c); x += q * .013 * max(0, -s) * max(0, -c * q); P.append((x, fy(x), z))
        tube(f'{name}Rim{q}', P, [r_] * 56, black, ao, 'head', closed=True); x0 = q * (EX + .056); tube(f'{name}Hinge{q}', [(x0, fy(x0), EZ + .018), (q * .128, -.105, EZ + .020), (q * .143, -.085, EZ + .020)], [.0050, .0050, .0044], black, ao, 'head')
        tube(f'{name}Temple{q}', [(q * .143, -.085, EZ + .020), (q * .156, -.045, EZ + .018), (q * .163, .000, EZ + .016), (q * .166, .030, EZ + .010)], [.0040] * 4, grey, ao, 'head')
    tube(name + 'Bridge', [(x, fy(x) - .003 * (1 - (x / .010) ** 2), EZ + .010 + .004 * (1 - (x / .010) ** 2)) for x in np.linspace(-.010, .010, 7)], [.0042] * 7, black, ao, 'head')
