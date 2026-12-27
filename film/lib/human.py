"""Procedural stylised human, built from the CC0 MakeHuman/MPFB base mesh (shipped in the `anny` PyPI package)."""
import bpy, gzip, json, os, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
A = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets') + '/mpfb2/'
NV = 19158

def load_target(rel):
    d = np.zeros((NV, 3))
    with gzip.open(A + 'targets/' + rel + '.target.gz', 'rt') as f:
        for l in f:
            if l[0] in '#\n': continue
            p = l.split()
            if len(p) == 4: d[int(p[0])] = [float(x) for x in p[1:]]
    return np.stack([d[:, 0], -d[:, 2], d[:, 1]], 1) * .1

def load_base():
    v, f, grp = [], [], []
    g = ''
    for l in open(A + '3dobjs/base.obj'):
        if l.startswith('v '): v.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '): g = l.split()[1]
        elif l.startswith('f '):
            f.append([int(x.split('/')[0]) - 1 for x in l.split()[1:]]); grp.append(g)
    v = np.array(v)
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * .1, f, grp

EXPR = {'blinkL':'eye-left-closure','blinkR':'eye-right-closure','wideL':'eye-left-opened-up','wideR':'eye-right-opened-up',
 'squintL':'eye-left-slit','squintR':'eye-right-slit','browDnL':'eyebrows-left-down','browDnR':'eyebrows-right-down',
 'browUpL':'eyebrows-left-up','browUpR':'eyebrows-right-up','browInL':'eyebrows-left-inner-up','browInR':'eyebrows-right-inner-up',
 'smile':'mouth-corner-puller','open':'mouth-open','part':'mouth-parling','pucker':'mouth-pursing','press':'mouth-compression',
 'frown':'mouth-depression','wide':'mouth-retraction','upper':'mouth-elevation','protrude':'mouth-protusion','nose':'nose-compression'}

def morph(v, spec):
    for k, w in spec.items(): v = v + load_target(k) * w
    return v

def new_mesh(name, v, f, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob

def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF']

def setp(b, **k):
    al = dict(color='Base Color', rough='Roughness', metal='Metallic', sss='Subsurface Weight', coat='Coat Weight', coat_r='Coat Roughness',
              spec='Specular IOR Level', alpha='Alpha', emit='Emission Color', emit_s='Emission Strength', trans='Transmission Weight', ior='IOR', sheen='Sheen Weight', sheen_r='Sheen Roughness')
    for a, v in k.items():
        s = b.inputs[al[a]]
        s.default_value = (*v, 1) if a in ('color', 'emit') and len(v) == 3 else v

def link_attr(nt, name):
    n = nt.nodes.new('ShaderNodeAttribute'); n.attribute_name = name; return n

def smooth_verts(v, faces, idx, it, lam=.5, pin=()):
    """laplacian smoothing restricted to idx"""
    nb = {i: set() for i in idx}; s = set(idx)
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            if a in s and b in s: nb[a].add(b); nb[b].add(a)
    keys = [i for i in idx if nb[i] and i not in pin]
    v = v.copy()
    for _ in range(it):
        new = {i: v[i] * (1 - lam) + lam * v[list(nb[i])].mean(0) for i in keys}
        for i, p in new.items(): v[i] = p
    return v

def vnormals(v, faces):
    n = np.zeros_like(v)
    for f in faces:
        a, b, c = v[f[0]], v[f[1]], v[f[2]]
        k = np.cross(b - a, c - a)
        for i in f: n[i] += k
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)

class Strands:
    """hair as real triangle-tube geometry that inherits weights + shape-key motion from the skin it grows on"""
    def __init__(s): s.v=[]; s.f=[]; s.root=[]
    def add(s, pts, r0, face, bary, segs=3):
        base = len(s.v); n = len(pts)
        for i, p in enumerate(pts):
            d = (pts[min(i+1, n-1)] - pts[max(i-1, 0)]); d = d / (np.linalg.norm(d) + 1e-9)
            u = np.cross(d, [.3, .9, .2]); u /= np.linalg.norm(u) + 1e-9; w = np.cross(d, u)
            r = r0 * (1 - .8 * i / (n - 1))
            for k in range(segs):
                a = 2 * math.pi * k / segs; s.v.append(p + r * (math.cos(a) * u + math.sin(a) * w)); s.root.append((face, bary))
        for i in range(n - 1):
            for k in range(segs):
                a, b = base + i*segs + k, base + i*segs + (k+1) % segs
                s.f.append([a, b, b + segs, a + segs])

def build_human(name='Man', age=0.0, morphs=None, beard=1.0, grey=0.0, shirt_col=(.027,.029,.034), pants_col=(.03,.045,.075), seed=1):
    rnd = random.Random(seed); nr = np.random.default_rng(seed)
    v0, faces, grp = load_base()
    M = 'macrodetails/'
    young, old = 1 - age, age
    spec = {}
    mus, wei = .80, .62     # strong, solid build
    for ag, wa in (('young', young), ('old', old)):
        if wa <= 0: continue
        spec[M + f'caucasian-male-{ag}'] = wa
        for mm, wm in (('averagemuscle', 1 - mus), ('maxmuscle', mus)):
            for ww, wt in (('averageweight', 1 - wei), ('maxweight', wei)):
                spec[M + f'universal-male-{ag}-{mm}-{ww}'] = wa * wm * wt
    spec.update(morphs or {})
    v = morph(v0, spec)
    keys = {k: load_target('expression/units/caucasian/' + t) for k, t in EXPR.items()}
    # joints
    rig = json.load(open(A + 'rigs/standard/rig.game_engine.json'))
    vg = json.load(open(A + 'mesh_metadata/basemesh_vertex_groups.json'))
    def ids(g): return [i for a, b in vg[g] for i in range(a, b + 1)]
    def jp(d):
        if d.get('strategy') == 'CUBE': return v[ids(d['cube_name'])].mean(0)
        if d.get('strategy') == 'MEAN': return v[d['vertex_indices']].mean(0)
        if 'vertex_index' in d: return v[d['vertex_index']]
        return np.array(d['default_position'])
    gz = v[ids('joint-ground')].mean(0)[2]
    v[:, 2] -= gz
    arm = bpy.data.armatures.new(name + 'Rig'); ao = bpy.data.objects.new(name + 'Rig', arm); bpy.context.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for b, d in rig.items():
        e = arm.edit_bones.new(b); e.head = Vector(jp(d['head'])); e.tail = Vector(jp(d['tail']))
        if b == 'Root': e.head = (0, .05, 0); e.tail = (0, -.05, 0)
    for b, d in rig.items():
        if d.get('parent'): arm.edit_bones[b].parent = arm.edit_bones[d['parent']]
    eyec = {}
    for s in 'lr':
        c = v[ids(f'helper-{s}-eye')].mean(0); eyec[s] = c
        vv = v[ids(f'helper-{s}-eye')]; c = (vv.max(0) + vv.min(0)) / 2; eyec[s] = c
        e = arm.edit_bones.new('eye_' + s); e.head = Vector(c); e.tail = Vector(c + [0, -.03, 0]); e.parent = arm.edit_bones['head']
    bpy.ops.object.mode_set(mode='OBJECT')
    wj = json.load(open(A + 'rigs/standard/weights.game_engine.json'))['weights']
    bones = list(rig); W = np.zeros((NV, len(bones)))
    for bi, b in enumerate(bones):
        for i, w in wj.get(b, []): W[i, bi] = w
    # helpers without weights inherit from nearest body vertex
    kd = KDTree(13380); [kd.insert(v[i], i) for i in range(13380)]; kd.balance()
    for i in np.where(W.sum(1) < 1e-4)[0]: W[i] = W[kd.find(v[i])[1]]
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    def bind(ob, weights, shape=None, subsurf=0, solid=0):
        gs = [ob.vertex_groups.new(name=b) for b in bones]
        for bi in np.where(weights.max(0) > .005)[0]:
            col = weights[:, bi]
            for i in np.where(col > .005)[0]: gs[bi].add([int(i)], float(col[i]), 'REPLACE')
        if shape:
            ob.shape_key_add(name='Basis'); co = np.array([p.co for p in ob.data.vertices])
            for k, d in shape.items():
                if np.abs(d).max() < 1e-5: continue
                sk = ob.shape_key_add(name=k); sk.data.foreach_set('co', (co + d).ravel()); sk.slider_max = 1.6; sk.slider_min = -1; sk.value = 0
        m = ob.modifiers.new('arm', 'ARMATURE'); m.object = ao; m.use_deform_preserve_volume = True
        if solid: s = ob.modifiers.new('sol', 'SOLIDIFY'); s.thickness = solid; s.offset = -1
        if subsurf: s = ob.modifiers.new('sub', 'SUBSURF'); s.levels = subsurf; s.render_levels = subsurf
        ob.parent = ao
    out = {'rig': ao, 'v': v, 'eyec': eyec}
    jz = lambda b: ao.data.bones[b].head_local
    bn = vnormals(v[:13380], [f for f, g in zip(faces, grp) if g == 'body'])
    # --- regions
    dom = np.array(bones)[W.argmax(1)]
    armw = {s: W[:, [bones.index(b) for b in (f'upperarm_{s}', f'lowerarm_{s}', f'hand_{s}')]].sum(1) for s in 'lr'}
    def along(i, s):
        a, b = jz(f'upperarm_{s}'), jz(f'lowerarm_{s}'); d = b - a; return (Vector(v[i]) - a).dot(d) / d.length_squared
    neckz = jz('neck_01').z; hipz = jz('thigh_l').z
    nk = W[:, [bones.index('neck_01'), bones.index('head')]].sum(1)
    # --- neckline: one clean plane for shirt collar and hidden skin
    tq = [f for f, g in zip(faces, grp) if g == 'helper-tights']
    def torso_(i): return hipz - .10 < v[i, 2] and nk[i] < .55 and all(armw[s][i] <= .5 for s in 'lr')
    ec = {}
    for f in tq:
        if all(torso_(i) or any(armw[s][i] > .5 for s in 'lr') for i in f):
            for a, b in zip(f, f[1:] + f[:1]): ec[(min(a, b), max(a, b))] = ec.get((min(a, b), max(a, b)), 0) + 1
    cq = np.array(sorted({i for e, c in ec.items() if c == 1 for i in e if v[i, 2] > neckz - .12 and abs(v[i, 0]) < .13})); NP = np.linalg.lstsq(np.c_[np.ones(len(cq)), v[cq, 1]], v[cq, 2], rcond=None)[0]; NP[0] += .021
    print('neckline', len(cq), NP.round(3), 'fit', float(np.abs(v[cq, 2] - NP[0] - NP[1] * v[cq, 1]).max()))
    # --- skin object
    def hidden(i):
        d = dom[i]
        if d == 'head': return False
        for s in 'lr':
            if d in (f'lowerarm_{s}', f'hand_{s}') or any(d.startswith(x) and d.endswith('_' + s) for x in ('thumb','index','middle','ring','pinky')): return False
            if d == f'upperarm_{s}': return along(i, s) < .60
        return v[i, 2] < NP[0] + NP[1] * v[i, 1] - .003
    bf = [f for f, g in zip(faces, grp) if g == 'body' and not all(hidden(i) for i in f)]
    used = sorted({i for f in bf for i in f}); mp = {i: k for k, i in enumerate(used)}
    skin = skin_material(name)
    body = new_mesh(name + 'Skin', v[used], [[mp[i] for i in f] for f in bf], skin)
    HB.clear(); HB.update({b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in ao.data.bones})
    skin_masks(body, v[used], W[used], bones, eyec, bn[used], beard, dom[used])
    bind(body, W[used], {k: d[used] for k, d in keys.items()}, subsurf=1); out['skin'] = body
    # teeth + tongue
    for part, col, r in (('helper-upper-teeth', (.75,.71,.62), .25), ('helper-lower-teeth', (.75,.71,.62), .25), ('helper-tongue', (.24,.075,.065), .45)):
        pf = [f for f, g in zip(faces, grp) if g == part]; u = sorted({i for f in pf for i in f}); m2 = {i: k for k, i in enumerate(u)}
        m, nt, b = nodes(name + part); setp(b, color=col, rough=r, sss=.1)
        o = new_mesh(name + part, v[u], [[m2[i] for i in f] for f in pf], m); sh_ = {k: d[u].copy() for k, d in keys.items()}
        if part == 'helper-tongue': f_ = np.clip((v[u, 1].max() - v[u, 1]) / np.ptp(v[u, 1]) * 1.4, 0, 1)[:, None]; sh_['open'] = np.array([0, .013, -.0185]) * f_; o.data.vertices.foreach_set('co', (v[u] + np.array([0, .004, -.0045]) * f_).ravel())
        if part == 'helper-upper-teeth': o.data.vertices.foreach_set('co', (v[u] + np.array([0, -.0005, -.0075])).ravel())
        bind(o, W[u], sh_, 1)
    # --- eyes
    em = eye_material(name)
    for s in 'lr':
        r = float(np.ptp(v[ids(f'helper-{s}-eye')][:, 2]) / 2)
        me = eye_mesh(r); o = bpy.data.objects.new(f'{name}Eye_{s}', me); bpy.context.collection.objects.link(o); me.materials.append(em)
        o.parent = ao; o.parent_type = 'BONE'; o.parent_bone = 'eye_' + s
        o.matrix_parent_inverse = (ao.data.bones['eye_' + s].matrix_local @ Matrix.Translation((0, ao.data.bones['eye_' + s].length, 0))).inverted()
        o.location = eyec[s]
    # --- clothes from the 'tights' helper
    tf = [f for f, g in zip(faces, grp) if g == 'helper-tights']
    tn = vnormals(v, tf)
    CUT = .72
    nk = W[:, [bones.index('neck_01'), bones.index('head')]].sum(1)
    def on_shirt(i):
        for s in 'lr':
            if armw[s][i] > .5: return along(i, s) < CUT + .06
        return hipz - .10 < v[i, 2] and nk[i] < .55
    sf_ = [f for f in tf if all(on_shirt(i) for i in f)]
    su = sorted({i for f in sf_ for i in f})
    sv = v.copy()
    waist = jz('spine_02').z
    for i in su:
        off = .010
        z = v[i, 2]
        t = np.clip((jz('spine_03').z + .12 - z) / .35, 0, 1); off += .020 * t
        for s in 'lr':
            if armw[s][i] > .3: off += .016 * np.clip(along(i, s), 0, 1)
        sv[i] = v[i] + tn[i] * off
    edges = {}
    for f in sf_:
        for a, b in zip(f, f[1:] + f[:1]): edges[(min(a,b), max(a,b))] = edges.get((min(a,b), max(a,b)), 0) + 1
    border = {i for e, c in edges.items() if c == 1 for i in e}
    if os.environ.get('DBG'):
        for i in sorted(border): print('B', i, np.round(v[i],3), dom[i], [round(float(armw[s][i]),2) for s in 'lr'], [round(along(i,s),2) for s in 'lr'], round(float(nk[i]),2))
    sv = smooth_verts(sv, sf_, su, 14, .55, pin=border)
    bvh = BVHTree.FromPolygons([tuple(p) for p in v[:13380]], [f for f, g in zip(faces, grp) if g == 'body'])
    def push(vv, idx, mn):
        for i in idx:
            q, n_, _, dist = bvh.find_nearest(Vector(vv[i]))
            if q is None: continue
            sd = (Vector(vv[i]) - q).dot(n_)
            if sd < mn: vv[i] = np.array(q + n_ * mn)
        return vv
    for _ in range(2): sv = push(sv, su, .009); sv = smooth_verts(sv, sf_, su, 2, .4, pin=border)
    sv = push(sv, su, .008)
    # straighten collar + hems
    sv = smooth_border(sv, edges, 10)
    cqs = set(cq.tolist())
    for i in border:
        for s in 'lr':
            if armw[s][i] > .5:
                a_, b_ = np.array(jz(f'upperarm_{s}')), np.array(jz(f'lowerarm_{s}')); d_ = b_ - a_; sv[i] -= d_ * ((sv[i] - a_) @ d_ / (d_ @ d_) - CUT)
        if i in cqs:
            for _ in range(6):
                sv[i, 2] = NP[0] + NP[1] * sv[i, 1]; q, n_, _, dist = bvh.find_nearest(Vector(sv[i])); n2 = np.array(n_) * [1, 1, 0]; n2 /= max(1e-6, np.linalg.norm(n2)); sv[i] = np.array(q) + n2 * .0062
            sv[i, 2] = NP[0] + NP[1] * sv[i, 1]
        if v[i, 2] < hipz + .05: sv[i, 2] = hipz - .075 + .02 * abs(sv[i, 0]) / .2
    # drape: below the chest the front falls vertically instead of tucking under
    chest_front = min(sv[i, 1] for i in su if abs(v[i, 0]) < .12)
    m2 = {i: k for k, i in enumerate(su)}
    shirt = new_mesh(name + 'Shirt', sv[su], [[m2[i] for i in f] for f in sf_], fabric_material(name + 'ShirtM', shirt_col, 1.0))
    bind(shirt, W[su], None, subsurf=2, solid=.004); out['shirt'] = shirt
    # ribbed collar band
    nb_ = {}
    for (a, b), c in edges.items():
        if c == 1 and a in cqs and b in cqs: nb_.setdefault(a, []).append(b); nb_.setdefault(b, []).append(a)
    loop = [next(iter(nb_))]; prev = None
    while True:
        nx = [q for q in nb_[loop[-1]] if q != prev]
        if not nx or nx[0] == loop[0]: break
        prev = loop[-1]; loop.append(nx[0])
        if len(loop) > 400: break
    print('collar loop', len(loop), 'of', len(cqs)); LP = sv[loop]; cen = LP.mean(0); K = 8; cv = []; cw = []
    for p, i in zip(LP, loop):
        o_ = (p - cen) * [1, 1, 0]; o_ /= np.linalg.norm(o_)
        for k in range(K): t_ = 2 * np.pi * k / K; cv.append(p + o_ * (.0008 + .0034 * np.cos(t_)) + np.array([0, 0, 1]) * (.0085 * np.sin(t_) - .003)); cw.append(W[i])
    n_l = len(loop); cf = [[a * K + k, a * K + (k + 1) % K, ((a + 1) % n_l) * K + (k + 1) % K, ((a + 1) % n_l) * K + k] for a in range(n_l) for k in range(K)]
    co_ = new_mesh(name + 'Collar', np.array(cv), cf, fabric_material(name + 'CollarM', tuple(1.25 * c for c in shirt_col), .15)); bind(co_, np.array(cw), None, subsurf=1)
    wr = bpy.data.textures.new(name + 'wr', 'CLOUDS'); wr.noise_scale = .16; wr.noise_depth = 2
    d = shirt.modifiers.new('wr', 'DISPLACE'); d.texture = wr; d.strength = .016; d.mid_level = .5; d.texture_coords = 'LOCAL'
    shirt.modifiers.move(3, 1); shirt.modifiers.move(3, 1)      # arm, sub, wr, sol: thickness last, or the lining pokes through
    # pants
    def on_pants(i): return dom[i] in ('pelvis','thigh_l','thigh_r','calf_l','calf_r','spine_01','foot_l','foot_r') and .07 < v[i, 2] < hipz + .10
    pf = [f for f in tf if all(on_pants(i) for i in f)]; pu = sorted({i for f in pf for i in f}); pv = v.copy()
    kz = jz('calf_l').z
    for i in pu: pv[i] = v[i] + tn[i] * (.010 + .016 * np.clip((hipz - .1 - v[i, 2]) / .5, 0, 1))
    pv = push(smooth_verts(pv, pf, pu, 8, .5), pu, .008); m2 = {i: k for k, i in enumerate(pu)}
    pf = [f for f in pf if max(v[i, 2] for i in f) < hipz - .005]; pu = sorted({i for f in pf for i in f}); m2 = {i: k for k, i in enumerate(pu)}      # nothing hidden under the shirt may poke out
    pants = new_mesh(name + 'Pants', pv[pu], [[m2[i] for i in f] for f in pf], fabric_material(name + 'PantsM', pants_col, .7)); bind(pants, W[pu], None, 2)
    d = pants.modifiers.new('wr', 'DISPLACE'); d.texture = wr; d.strength = .012; d.texture_coords = 'LOCAL'
    # shoes
    shf = [f for f, g in zip(faces, grp) if g == 'body' and all(v[i, 2] < .115 for i in f)]; hu = sorted({i for f in shf for i in f})
    hv = v.copy(); fnrm = vnormals(v, shf)
    for i in hu: hv[i] = v[i] + fnrm[i] * .012
    hv = smooth_verts(hv, shf, hu, 25, .6); hv[hu] += fnrm[hu] * .012; hv[hu, 2] = np.maximum(hv[hu, 2], .002)
    m2 = {i: k for k, i in enumerate(hu)}
    m, nt, b = nodes(name + 'Shoe'); setp(b, color=(.42,.40,.37), rough=.6)
    tmp = new_mesh('tmp', hv[hu], [[m2[i] for i in f] for f in shf]); fill_holes(tmp); r_ = tmp.modifiers.new('r', 'REMESH'); r_.mode = 'VOXEL'; r_.voxel_size = .007
    q = tmp.modifiers.new('s', 'SMOOTH'); q.factor = .6; q.iterations = 22
    em_ = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); nv = np.array([p.co for p in em_.vertices]); nf = [list(p.vertices) for p in em_.polygons]; bpy.data.objects.remove(tmp)
    nv[:, 2] = np.maximum(nv[:, 2], .003)
    kd2 = KDTree(len(hu)); [kd2.insert(v[i], k) for k, i in enumerate(hu)]; kd2.balance()
    sh = new_mesh(name + 'Shoes', nv, nf, m); bind(sh, W[[hu[kd2.find(p)[1]] for p in nv]], None, 0)
    # --- hair strands
    hair_all(out, name, v, W, faces, grp, keys, dom, eyec, bones, bind, rnd, beard, grey, jz)
    glasses(out, name, v, eyec, ao, faces, grp)
    return out

def fill_holes(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()

def smooth_border(v, edges, it):
    nb = {}
    for (a, b), c in edges.items():
        if c == 1: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    v = v.copy()
    for _ in range(it):
        new = {i: .4 * v[i] + .6 * v[n].mean(0) for i, n in nb.items()}
        for i, p in new.items(): v[i] = p
    return v

def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def beard_density(p, eyec, mouth, lipsd, jaw_side_x):
    """1 inside beard region. p: Nx3"""
    ez = eyec['l'][2]; mx, my, mz = mouth
    x = np.abs(p[:, 0]); z = p[:, 2]; y = p[:, 1]
    # upper cheek line: rises from the moustache to the sideburn
    line = mz + .002 + np.interp(x, [0, .022, .035, .05, .064, .08], [.024, .023, .014, .014, .038, .058])
    d = 1 - sst(-.006, .004, z - line)
    d *= sst(mz - .088, mz - .066, z + (y - my) * .10)            # neck line
    d *= 1 - sst(.030, .042, y - (my + .062))                       # stop in front of the ear
    lip = np.sqrt((x / .0268) ** 2 + ((z - mz) / np.where(z > mz, .0088, .0106)) ** 2)
    d *= sst(.92, 1.12, lip)
    d *= 1 - .55 * np.exp(-((x - .021) / .006) ** 2 - ((z - mz + .012) / .006) ** 2)
    return d

def hair_all(out, name, v, W, faces, grp, keys, dom, eyec, bones, bind, rnd, beard, grey, jz):
    bf = [f for f, g in zip(faces, grp) if g == 'body' and all(dom[i] in ('head', 'neck_01') for i in f)]
    tris = [t for f in bf for t in ((f[0], f[1], f[2]), (f[0], f[2], f[3]) if len(f) == 4 else None) if t]
    T = np.array(tris); P = v[T]; ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    mouth = out['mouth'] = mouth_center(v, eyec)
    cz = lambda pts: pts
    nr = np.random.default_rng(5)
    def sample(n, mask):
        w = ar * mask; w = w / w.sum(); fi = nr.choice(len(T), n, p=w); r = nr.random((n, 2)); s = np.sqrt(r[:, 0])
        ba = np.stack([1 - s, s * (1 - r[:, 1]), s * r[:, 1]], 1); return fi, ba, (P[fi] * ba[:, :, None]).sum(1)
    cen = P.mean(1); front = nrm[:, 1] < .75
    ez = eyec['l'][2]; ear_y = mouth[1] + .10
    S = Strands()
    # beard
    if beard > 0:
        m = beard_density(cen, eyec, mouth, None, None) + .02; m *= (cen[:, 2] < ez - .004) & (cen[:, 1] < ear_y) & (cen[:, 2] > mouth[2] - .1)
        inside = (np.abs(cen[:, 0]) < .03) & (cen[:, 1] > mouth[1] + .024) & (np.abs(cen[:, 2] - mouth[2]) < .02) ; m = m * ~inside
        fi, ba, pt = sample(int(12500 * beard), m); dn = beard_density(pt, eyec, mouth, None, None)
        for k in np.where(nr.random(len(pt)) < dn)[0]:
            p, n = pt[k], nrm[fi[k]]; L = (.0055 + .0045 * nr.random()) * (.75 + .35 * dn[k])
            dwn = np.array([p[0] * 1.2, -.02, -1.0]) if p[2] < mouth[2] + .006 or abs(p[0]) > .034 else np.array([np.sign(p[0]) * .9, -.1, -.7])
            dwn = dwn / np.linalg.norm(dwn); j = nr.normal(0, .22, 3)
            d0 = n * .75 + dwn * .6 + j; d0 /= np.linalg.norm(d0); d1 = n * .25 + dwn + j; d1 /= np.linalg.norm(d1)
            S.add([p - n * .0008, p + d0 * L * .5, p + d0 * L * .5 + d1 * L * .55], .00015 + .00011 * nr.random() ** 2, fi[k], ba[k])
    # eyebrows
    for s, sg in (('l', 1), ('r', -1)):
        ex = abs(eyec['l'][0]); bx = np.abs(cen[:, 0]); side = np.sign(cen[:, 0]) == sg
        def bd(p):
            x = np.abs(p[:, 0]) - ex; zc = ez + np.interp(x, [-.022, -.008, .012, .030], [.0195, .0235, .0265, .0175]); h = np.interp(x, [-.024, -.018, .010, .032], [.0035, .0052, .0042, .0012])
            return (1 - sst(.7, 1.15, np.abs(p[:, 2] - zc) / h)) * sst(-.025, -.020, x) * (1 - sst(.022, .027, x))
        m = ((cen[:, 2] > ez + .008) & (cen[:, 2] < ez + .04) & side & (bx < ex + .035) & (nrm[:, 1] < -.1)).astype(float) + 0
        fi, ba, pt = sample(9000, m); dn = bd(pt)
        ks = np.where(nr.random(len(pt)) < dn)[0][:900]
        for k in ks:
            p, n = pt[k], nrm[fi[k]]; x = abs(p[0]) - ex; t = np.interp(x, [-.022, -.012, .0, .03], [1.2, .7, .25, -.25])
            d = np.array([sg * 1.0, .12, t]); d /= np.linalg.norm(d); d = d + n * .22 + nr.normal(0, .10, 3); L = .0068 + .003 * nr.random()
            S.add([p - n * .0005, p + d * L * .5, p + d * L - n * .0008], .000085, fi[k], ba[k])
    # eyelashes: along the lid margins
    lash_dir(S, v, eyec, T, P, nrm, nr)
    # cropped scalp stubble at the sides/back (bald on top)
    def scalp(p):
        cy = mouth[1] + .10; hz = ez + .035
        side = sst(.052, .064, np.abs(p[:, 0])); back = sst(cy + .0, cy + .05, p[:, 1])
        d = np.maximum(side * sst(mouth[1] + .058, mouth[1] + .112, p[:, 1]), back)
        return d * (1 - sst(hz + .018, hz + .045, p[:, 2])) * sst(mouth[2] - .005, mouth[2] + .02, p[:, 2] + .02 * 0)
    m = ((cen[:, 1] > mouth[1] + .055) & (cen[:, 2] > mouth[2] - .02) & (cen[:, 2] < ez + .09)).astype(float)
    fi, ba, pt = sample(14000, m); dn = scalp(pt)
    for k in np.where(nr.random(len(pt)) < dn * .9)[0]:
        p, n = pt[k], nrm[fi[k]]
        if ear_region(p, eyec, mouth): continue
        d = n * .8 + np.array([0, .3, -.6]) * .5 + nr.normal(0, .15, 3); d /= np.linalg.norm(d); L = .0022 + .001 * nr.random()
        S.add([p - n * .0006, p + d * L], .00008, fi[k], ba[k])
    V = np.array(S.v); fi = np.array([r[0] for r in S.root]); ba = np.array([r[1] for r in S.root])
    w = (W[T[fi]] * ba[:, :, None]).sum(1)
    sh = {k: (d[T[fi]] * ba[:, :, None]).sum(1) for k, d in keys.items()}
    m, nt, b = nodes(name + 'Hair'); setp(b, rough=.42, spec=.35)
    g = nt.nodes.new('ShaderNodeObjectInfo'); at = link_attr(nt, 'tone'); r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color = (.012, .008, .006, 1); r.color_ramp.elements[0].position = 0
    r.color_ramp.elements[1].color = (.105, .062, .036, 1); r.color_ramp.elements[1].position = .9
    e = r.color_ramp.elements.new(.96); e.color = (.42, .40, .38, 1)
    nt.links.new(at.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color'])
    o = new_mesh(name + 'Hair', V, S.f, m); tone = np.zeros(len(V)); i = 0
    rs = np.random.default_rng(3); prev = None; t = 0
    for q, rt in enumerate(S.root):
        kk = (rt[0], rt[1][0])
        if kk != prev: prev = kk; t = .97 if (rs.random() < grey and S.v[q][2] < ez - .01) else rs.random() * .9
        tone[q] = t
    o.data.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', tone)
    bind(o, w, sh); out['hair'] = o; print(name, 'strand verts', len(V))

def ear_region(p, eyec, mouth): return abs(p[0]) > .079

def mouth_center(v, eyec):
    z = (v[_ids('helper-upper-teeth'), 2].min() + v[_ids('helper-lower-teeth'), 2].max()) / 2
    f = min(v[k, 1] for k in range(13380) if abs(v[k, 0]) < .004 and abs(v[k, 2] - z) < .012)
    return np.array([0, f, z - .0055])

def lash_dir(S, v, eyec, T, P, nrm, nr):
    cen = P.mean(1)
    up, lo = _LASH
    for s, sg in (('l', 1), ('r', -1)):
        for (strips, sign, L0) in ((up[s], 1, .0085), (lo[s], -1, .0045)):
            pts = v[strips]; o = np.argsort(pts[:, 0]); pts = pts[o]
            n = 70 if sign > 0 else 40
            for q in range(n):
                t = q / (n - 1); f = t * (len(pts) - 1); i = min(int(f), len(pts) - 2); p = pts[i] * (1 - f + i) + pts[i + 1] * (f - i)
                k = np.argmin(((cen - p) ** 2).sum(1)); out = np.array([(p[0] - eyec[s][0]) * 14, -1.0, .15 * sign]); out /= np.linalg.norm(out)
                L = L0 * (.8 + .4 * nr.random()) * (.6 + .4 * math.sin(math.pi * min(max(t, .1), .95))); j = nr.normal(0, .08, 3)
                S.add([p, p + (out + j) * L * .5 + np.array([0, 0, sign * L * .08]), p + (out + j) * L * .85 + np.array([0, 0, sign * L * .5])], .00008, k, np.array([1/3, 1/3, 1/3]))

_vg = json.load(open(A + 'mesh_metadata/basemesh_vertex_groups.json'))
def _ids(g): return [i for a, b in _vg[g] for i in range(a, b + 1)]
_LASH = ({}, {})

def _init_lash(v):
    """inner edge of the lash helper strips = verts nearest the eyeball"""
    for s in 'lr':
        c = v[_ids(f'helper-{s}-eye')].mean(0)
        for d, (g, up) in zip(_LASH, ((f'helper-{s}-eyelashes-1', 1), (f'helper-{s}-eyelashes-2', 0))):
            i = np.array(_ids(g)); r = v[i, 1]; d[s] = i[np.argsort(-r)[:max(4, len(i) // 2)]]

def skin_masks(ob, p, W, bones, eyec, n, beard, dom):
    v0 = p; ez = eyec['l'][2]
    head = (dom == 'head')
    lipmask = np.zeros(len(p)); red = np.zeros(len(p)); bd = np.zeros(len(p)); sc = np.zeros(len(p))
    mc = MOUTH[0]
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    lip = np.sqrt((x / .0265) ** 2 + (np.where(z > mc[2], (z - mc[2]) / .0085, (z - mc[2]) / .0105)) ** 2)
    lipmask = (1 - sst(.75, 1.05, lip)) * head * (y < mc[1] + .02)
    red += .38 * np.exp(-((x) / .016) ** 2 - ((z - mc[2] - .036) / .016) ** 2) * (y < mc[1] + .01)     # nose
    red += .34 * np.exp(-((x - .042) / .02) ** 2 - ((z - mc[2] - .034) / .02) ** 2)                  # cheeks
    red += .55 * sst(.074, .084, x) * head * (np.abs(z - ez + .02) < .05)                                  # ears
    red += .35 * np.exp(-((x - .031) / .014) ** 2 - ((z - ez) / .010) ** 2) * head                        # eye sockets
    hand = np.isin(dom, [b for b in bones if b.split('_')[0] in ('thumb','index','middle','ring','pinky')]); red += .20 * hand
    if beard: bd = beard_density(p, eyec, mc, None, None) * (np.isin(dom, ['head', 'neck_01'])) * (y < mc[1] + .10) * (z < ez) * .8
    cy = mc[1] + .10
    side = sst(.046, .070, x) * sst(mc[1] + .050, mc[1] + .118, y); back = sst(cy, cy + .05, y)
    sc = np.maximum(side, back) * (1 - sst(ez + .05, ez + .085, z)) * sst(mc[2] - .005, mc[2] + .02, z) * head * (1 - sst(.074, .084, x)) * .36
    inner = head * (x < .034) * (np.abs(z - mc[2] + .002) < .020) * sst(.010, .014, y - mc[1] - (x / .03) ** 2 * .014)
    nail = np.zeros(len(p))
    for sd, sg in (('l', 1), ('r', -1)):
        J = lambda b: HB[f'{b}_{sd}']
        d_ = J('middle_01')[0] - J('hand')[0]; d_ /= np.linalg.norm(d_); la = J('index_01')[0] - J('pinky_01')[0]; pn = np.cross(d_, la) * sg; pn /= np.linalg.norm(pn)
        if pn @ np.array([-sg, 0, -.3]) < 0: pn = -pn
        for fi in ('thumb', 'index', 'middle', 'ring', 'pinky'):
            for k in (2, 3):
                h_, t_ = J(f'{fi}_0{k}'); ax = t_ - h_; Ln = np.linalg.norm(ax); ax = ax / Ln; m_ = np.isin(dom, [f'{fi}_01_{sd}', f'{fi}_02_{sd}', f'{fi}_03_{sd}']); r_ = p - h_; u_ = r_ @ ax; up = -pn if fi != 'thumb' else np.cross(ax, np.cross(-pn * .55 + la / np.linalg.norm(la) * .8, ax)); up = up - ax * (up @ ax); up /= np.linalg.norm(up); o_ = r_ - u_[:, None] * ax; dors = (o_ @ up) / (np.linalg.norm(o_, axis=1) + 1e-6)
                red += m_ * .42 * np.exp(-(u_ / .006) ** 2) * np.clip(dors, 0, 1)
                if k == 3: nail = np.maximum(nail, m_ * sst(.62, .80, dors) * sst(.38, .52, u_ / Ln) * (u_ / Ln < 1.25))
    for nme, a in (('nail', nail), ('inner', inner), ('lip', lipmask), ('red', red), ('beard', np.maximum(bd, sc))):
        ob.data.attributes.new(nme, 'FLOAT', 'POINT').data.foreach_set('value', a)
MOUTH = [None]
HB = {}
MOUTH_REST = (0., -.1618, 1.5796)

def skin_material(name):
    m, nt, b = nodes(name + 'Skin'); L = nt.links.new; N = nt.nodes.new
    def mix(fac, a, c, mode='MIX'):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode
        if hasattr(fac, 'links') or not isinstance(fac, (int, float)): L(fac, x.inputs[0])
        else: x.inputs[0].default_value = fac
        for s, q in ((6, a), (7, c)):
            if isinstance(q, tuple): x.inputs[s].default_value = (*q, 1)
            else: L(q, x.inputs[s])
        return x.outputs[2]
    tc = N('ShaderNodeTexCoord'); n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 28; n1.inputs['Detail'].default_value = 4; L(tc.outputs['Object'], n1.inputs['Vector'])
    # generated from undeformed coords so freckles stick to the skin
    at = link_attr(nt, 'rest'); L(at.outputs['Vector'], n1.inputs['Vector'])
    c = mix(n1.outputs[0], (.52, .315, .215), (.62, .40, .285))
    c = mix(link_attr(nt, 'red').outputs['Fac'], c, (.55, .20, .13)); 
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 420; L(at.outputs['Vector'], n2.inputs['Vector'])
    c = mix(link_attr(nt, 'beard').outputs['Fac'], c, (.17, .105, .078))
    c = mix(link_attr(nt, 'lip').outputs['Fac'], c, (.47, .22, .18))
    c = mix(link_attr(nt, 'inner').outputs['Fac'], c, (.045, .012, .010))
    nl = link_attr(nt, 'nail').outputs['Fac']; c = mix(nl, c, (.70, .46, .38)); ro = N('ShaderNodeMapRange'); L(nl, ro.inputs[0]); ro.inputs[3].default_value = .43; ro.inputs[4].default_value = .18
    L(c, b.inputs['Base Color'])
    setp(b, rough=.43, sss=.08, spec=.46); L(ro.outputs[0], b.inputs['Roughness']); b.inputs['Subsurface Radius'].default_value = (1, .32, .16); b.inputs['Subsurface Scale'].default_value = .0065
    vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900; L(at.outputs['Vector'], vo.inputs['Vector'])
    n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 160; n3.inputs['Detail'].default_value = 3; L(at.outputs['Vector'], n3.inputs['Vector'])
    ad = N('ShaderNodeMath'); ad.operation = 'ADD'; L(vo.outputs[0], ad.inputs[0]); L(n3.outputs[0], ad.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .22; bp.inputs['Distance'].default_value = .001; L(ad.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m

def fabric_material(name, col, wr):
    m, nt, b = nodes(name); L = nt.links.new; N = nt.nodes.new
    setp(b, color=col, rough=.92, sheen=.05, sheen_r=.6, spec=.16); tc = N('ShaderNodeTexCoord')
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4.6, 2.2, 2.0); mp.inputs['Rotation'].default_value = (.25, .4, .2); L(tc.outputs['Generated'], mp.inputs[0])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.5; n.inputs['Detail'].default_value = 1.0; n.inputs['Distortion'].default_value = 0; L(mp.outputs[0], n.inputs['Vector'])
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 2.1; n2.inputs['Detail'].default_value = 0; n2.inputs['Distortion'].default_value = 0; L(mp.outputs[0], n2.inputs['Vector'])
    a = N('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[1].default_value = .5; L(n2.outputs[0], a.inputs[0]); c = N('ShaderNodeMath'); c.operation = 'ABSOLUTE'; L(a.outputs[0], c.inputs[0])
    e = N('ShaderNodeMapRange'); e.interpolation_type = 'SMOOTHSTEP'; e.inputs[1].default_value = 0; e.inputs[2].default_value = .24; e.inputs[3].default_value = 1; e.inputs[4].default_value = 0; L(c.outputs[0], e.inputs[0])
    s = N('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = .13; L(e.outputs[0], s.inputs[0]); L(n.outputs[0], s.inputs[2])
    b1 = N('ShaderNodeBump'); b1.inputs['Strength'].default_value = .8 * wr; b1.inputs['Distance'].default_value = .022; L(s.outputs[0], b1.inputs['Height']); L(b1.outputs[0], b.inputs['Normal']); return m

def eye_mesh(r):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=r)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X'))
    for vt in bm.verts:                       # cornea bulge toward -Y
        a = math.acos(max(-1, min(1, -vt.co.y / r)))
        if a < .55: vt.co *= 1 + .045 * (math.cos(a / .55 * math.pi) * .5 + .5)
    me = bpy.data.meshes.new('eye'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return me

def eye_material(name, iris=((.15, .068, .026), (.055, .022, .009))):
    m, nt, b = nodes(name + 'Eye'); L = nt.links.new; N = nt.nodes.new
    tc = N('ShaderNodeTexCoord'); no = N('ShaderNodeVectorMath'); no.operation = 'NORMALIZE'; L(tc.outputs['Object'], no.inputs[0])
    sx = N('ShaderNodeSeparateXYZ'); L(no.outputs[0], sx.inputs[0]); mul = N('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = -1; L(sx.outputs[1], mul.inputs[0])
    ac = N('ShaderNodeMath'); ac.operation = 'ARCCOSINE'; L(mul.outputs[0], ac.inputs[0])
    r = N('ShaderNodeValToRGB'); L(ac.outputs[0], r.inputs[0]); cr = r.color_ramp
    cr.elements[0].position = 0; cr.elements[0].color = (.002, .002, .002, 1)
    cr.elements[1].position = 1; cr.elements[1].color = (.60, .50, .46, 1)
    for p, c in ((.185, (.002, .002, .002)), (.205, iris[0]), (.36, iris[1]), (.42, (.012, .006, .004)), (.47, (.78, .73, .70)), (.8, (.74, .65, .61))):
        e = cr.elements.new(p); e.color = (*c, 1)
    L(r.outputs[0], b.inputs['Base Color']); setp(b, rough=.25, coat=1.0, coat_r=.02, sss=.05, spec=.5)
    def node(t, *i, **k):
        q = N(t)
        for a, x in k.items(): setattr(q, a, x)
        for a, x in enumerate(i):
            if x is None: continue
            if hasattr(x, 'links'): L(x, q.inputs[a])
            else: q.inputs[a].default_value = x
        return q.outputs[0]
    g_ = N('ShaderNodeNewGeometry'); inc = node('ShaderNodeVectorMath', g_.outputs['Incoming'], (-1, -1, -1), operation='MULTIPLY'); rf = node('ShaderNodeVectorMath', inc, g_.outputs['Normal'], operation='REFLECT')
    cm = node('ShaderNodeVectorTransform', rf, vector_type='VECTOR', convert_from='WORLD', convert_to='CAMERA'); s_ = N('ShaderNodeSeparateXYZ'); L(cm, s_.inputs[0]); M = lambda op, a, b=None: node('ShaderNodeMath', a, b, operation=op)
    def box(o, c, w): return node('ShaderNodeMapRange', M('ABSOLUTE', M('SUBTRACT', o, c)), w * .75, w, 1., 0.)
    front = M('LESS_THAN', s_.outputs[2], 0.); main = M('MULTIPLY', box(s_.outputs[0], -.40, .27), box(s_.outputs[1], .44, .30)); fill = M('MULTIPLY', M('MULTIPLY', box(s_.outputs[0], .55, .14), box(s_.outputs[1], -.30, .20)), .10)
    cor = node('ShaderNodeMapRange', ac.outputs[0], .50, .62, 1., 0.); val = N('ShaderNodeValue'); val.name = val.label = 'catch'; val.outputs[0].default_value = 1.6
    L(M('MULTIPLY', M('MULTIPLY', M('MULTIPLY', M('ADD', main, fill), front), cor), val.outputs[0]), b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = (1, .97, .92, 1); return m

def glasses(out, name, v, eyec, ao, faces, grp):
    ex, ez = abs(eyec['l'][0]), eyec['l'][2]
    nose_y = min(v[i, 1] for i in range(13380) if abs(v[i, 0]) < .004 and abs(v[i, 2] - ez + .004) < .006)
    fy = min(eyec['l'][1] - .026, nose_y - .001)
    m, nt, b = nodes(name + 'Frame'); setp(b, color=(.010, .009, .009), rough=.22, coat=.6)
    mt, nt2, b2 = nodes(name + 'Temple'); setp(b2, color=(.30, .31, .32), rough=.35, metal=.6)
    lm = bpy.data.materials.new(name + 'Lens'); lm.use_nodes = True; nt = lm.node_tree; nt.nodes.clear(); N = nt.nodes.new
    tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.97, .98, .985, 1); gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .02; gl.inputs[0].default_value = (.7, .85, 1, 1)
    fr = N('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.35; mx = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial'); L = nt.links.new
    L(fr.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    objs = []
    def rim(sg):
        pts = []; hw, hh = .0262, .0190
        for k in range(48):
            a = 2 * math.pi * k / 48; c, s = math.cos(a), math.sin(a); p = 3.2
            x = hw * np.sign(c) * abs(c) ** (2 / p); z = hh * np.sign(s) * abs(s) ** (2 / p)
            x *= 1 + .06 * (z / hh);  z -= .002
            inn = x * sg < 0
            if inn and z < 0: x *= 1 - .19 * (-z / hh) ** 1.3 ; z *= 1 - .06 * abs(x) / hw
            pts.append(np.array([sg * (ex + .0005) + x * (1 if sg > 0 else 1) * 1.0, 0, ez - .002 + z]))
            pts[-1][1] = fy + (abs(pts[-1][0]) - ex) ** 2 * 3.0 + max(0, abs(pts[-1][0]) - .012) * .10
        return pts
    bv_ = BVHTree.FromPolygons([tuple(p) for p in v[:13380]], [f for f, g in zip(faces, grp) if g == 'body'])
    def clear(r):
        q = []
        for p in r:
            for dx, dz in ((0, 0), (.0016, 0), (-.0016, 0), (0, .0016), (0, -.0016)):
                hit = bv_.ray_cast(Vector((p[0] + dx, p[1] - .15, p[2] + dz)), Vector((0, 1, 0)))[0]
                if hit is not None: q.append(p[1] + .0040 - hit.y)
        return max(q)
    c0 = max(clear(rim(1)), clear(rim(-1))); fy -= min(.011, max(0, c0)); print('glasses forward by', round(c0, 4))
    def tube(pts, w, h, closed, mat, nme):
        V, F = [], []; n = len(pts)
        for i, p in enumerate(pts):
            a = pts[(i - 1) % n] if closed or i > 0 else pts[i]; q = pts[(i + 1) % n] if closed or i < n - 1 else pts[i]
            t = q - a; t = t / np.linalg.norm(t); u = np.cross(t, [0, 1, 0]); u = u / (np.linalg.norm(u) + 1e-9) if np.linalg.norm(u) > .2 else np.array([0, 0, 1.]); y = np.cross(u, t)
            V += [p + u * w * s1 + y * h * s2 for s1, s2 in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            F += [[i*4 + k, i*4 + (k+1) % 4, j*4 + (k+1) % 4, j*4 + k] for k in range(4)]
        if not closed: F += [[0,1,2,3], [(n-1)*4 + k for k in (3,2,1,0)]]
        ob = new_mesh(name + nme, V, F, mat); bv = ob.modifiers.new('b', 'BEVEL'); bv.width = .0006; bv.segments = 2; objs.append(ob)
    for sg in (1, -1):
        r = rim(sg); tube(r, .0013, .0019, True, m, 'Rim')
        c = np.mean(r, 0); lens = new_mesh(name + 'LensO', [*r, c], [[i, (i + 1) % 48, 48] for i in range(48)], lm); lens.visible_shadow = False; objs.append(lens)
        x1 = sg * (ex + .0278); hz = ez + .008; ear = np.array([sg * EARX[0], eyec['l'][1] + .078, ez + .004])
        y0 = fy + .0285 * .10 + .004
        tube([np.array([x1, y0, hz]), np.array([x1 + sg * .0035, y0 + .006, hz]), (np.array([x1 + sg * .004, y0 + .006, hz]) * .5 + ear * .5) + [sg * .004, 0, .001], ear, ear + [-sg * .003, .022, -.012]], .0021, .0011, False, mt, 'Temp')
    br = [np.array([x, fy + .002 - .0015 * math.cos(x / .010 * 1.2), ez + .0065 + .0022 * math.cos(x / .010 * 1.4)]) for x in np.linspace(-(ex - .0265), ex - .0265, 9)]
    tube(br, .0016, .0018, False, m, 'Bridge')
    bone = ao.data.bones['head']; inv = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
    for o_ in objs: o_.parent = ao; o_.parent_type = 'BONE'; o_.parent_bone = 'head'; o_.matrix_parent_inverse = inv
    out['glasses'] = objs
EARX = [.078]

_orig = build_human
def build(name='Man', **k):
    """two-pass: landmarks (mouth, lashes) depend on the morphed mesh"""
    global build_human
    mm = k.get('morphs')
    v0, f, g = load_base(); age = k.get('age', 0); mus, wei = .80, .62; M = 'macrodetails/'; spec = {}
    for ag, wa in (('young', 1 - age), ('old', age)):
        if wa <= 0: continue
        spec[M + f'caucasian-male-{ag}'] = wa
        for a, wm in (('averagemuscle', 1 - mus), ('maxmuscle', mus)):
            for w, wt in (('averageweight', 1 - wei), ('maxweight', wei)): spec[M + f'universal-male-{ag}-{a}-{w}'] = wa * wm * wt
    spec.update(mm or {}); v = morph(v0, spec); v[:, 2] -= v[_ids('joint-ground')].mean(0)[2]
    ec = {s: (v[_ids(f'helper-{s}-eye')].max(0) + v[_ids(f'helper-{s}-eye')].min(0)) / 2 for s in 'lr'}
    MOUTH[0] = mouth_center(v, ec); _init_lash(v)
    i = [q for q in range(13380) if abs(v[q, 2] - ec['l'][2]) < .012 and ec['l'][1] + .05 < v[q, 1] < ec['l'][1] + .085]; EARX[0] = float(np.percentile(np.abs(v[i, 0]), 60)) + .002
    print('eye', ec['l'], 'mouth', MOUTH[0], 'height', v[:13380, 2].max(), 'ear', EARX)
    out = _orig(name, **k); sk = out['skin']
    at = sk.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); co = np.zeros(len(sk.data.vertices) * 3); sk.data.vertices.foreach_get('co', co); at.data.foreach_set('vector', co)
    return out

HERO = {'head/head-round': .25, 'head/head-square': .25, 'head/head-fat-incr': .35, 'neck/neck-scale-horiz-incr': .5, 'neck/neck-scale-depth-incr': .4,
        'chin/chin-width-incr': .3, 'mouth/mouth-lowerlip-volume-incr': .4, 'mouth/mouth-upperlip-volume-incr': .25, 'nose/nose-width2-incr': .15,
        'nose/nose-point-down': .15, 'eyes/l-eye-scale-incr': .25, 'eyes/r-eye-scale-incr': .25, 'head/head-scale-vert-incr': .12,
        'expression/units/caucasian/eye-left-opened-up': .55, 'expression/units/caucasian/eye-right-opened-up': .55, 'torso/measure-shoulder-dist-decr': .45, 'arms/l-upperarm-shoulder-muscle-decr': .45, 'arms/r-upperarm-shoulder-muscle-decr': .45, 'torso/torso-scale-horiz-decr': .25, 'neck/neck-scale-vert-incr': .35}
