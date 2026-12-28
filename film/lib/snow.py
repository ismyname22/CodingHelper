"""third-generation human: geometry of the CC-BY character "Snow" (Blender Studio) turned into the main character: bald, full beard, glasses, broad build, crew neck. Same skeleton names as toon.py.
Credit in the film: Snow Rig (CC) Blender Foundation | studio.blender.org"""
import bpy, bmesh, os, json, math, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
from mathutils import Vector, Matrix; from mathutils.bvhtree import BVHTree
import toon as T
from toon import ss, rigid
from pixar import hairmat
ASSETS = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets'); BASE = os.environ.get('SNOW_BASE', ASSETS + '/snowbase.blend'); A3 = lambda *a: np.array(a, float)
def co(m): v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def lap(m):
    n = len(m.vertices); e = np.empty(len(m.edges) * 2, int); m.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); a = sp.coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); return sp.diags(1 / np.maximum(np.asarray(a.sum(1)).ravel(), 1)) @ a - sp.eye(n), a
def fair(L, v, free):
    """smoothest surface through everything that is not free"""
    M = (L @ L).tocsc(); i = np.where(free)[0]; k = np.where(~free)[0]; A = M[:, i]; b = -(M[:, k] @ v[k]); o = v.copy(); S = sl.splu((A.T @ A + 1e-10 * sp.eye(len(i))).tocsc()); o[i] = S.solve(np.asarray(A.T @ b)); return o
def grow(a, s, n):
    for _ in range(n): s = s | (np.asarray(a @ s.astype(float)).ravel() > 0)
    return s
MAP = {'Hips': 'pelvis', 'Hip_Center': 'pelvis', 'Hips.L': 'pelvis', 'Hips.R': 'pelvis', 'Spine': 'spine_01', 'RibCage': 'spine_02', 'Chest': 'spine_03', 'Neck': 'neck_01'}
def bonemap(n):
    if not n.startswith('DEF-'): return None
    n = n[4:]; s = '_l' if n.endswith('.L') else '_r' if n.endswith('.R') else ''; b = n[:-2] if s else n
    if n in MAP: return MAP[n]
    for p, q in (('Shoulder', 'clavicle'), ('UpperArm', 'upperarm'), ('Forearm', 'lowerarm'), ('Wrist', 'hand'), ('Thigh', 'thigh'), ('Knee', 'calf'), ('Foot', 'foot'), ('Toes', 'ball')):
        if b.startswith(p): return q + s
    if b.startswith('Finger_'): f = b[7:].lower(); return 'hand' + s if 'carpal' in f else f'{f[:-1]}_0{f[-1]}{s}'
    return 'head'
def weights(o, B):
    W = np.zeros((len(o.data.vertices), len(B))); g = [bonemap(x.name) for x in o.vertex_groups]
    for i, v in enumerate(o.data.vertices):
        for e in v.groups:
            if e.group < len(g) and g[e.group]: W[i, B.index(g[e.group])] += e.weight
    s = W.sum(1); bad = s < 1e-4; W[~bad] /= s[~bad, None]; return W, bad
def scalp(o):
    """closes the back of the head and makes it a smooth round dome"""
    m = o.data; bm = bmesh.new(); bm.from_mesh(m); n0 = len(bm.verts); bm.verts.ensure_lookup_table(); E = [e for e in bm.edges if e.is_boundary and min(v.co.z for v in e.verts) > 1.50 and max(v.co.y for v in e.verts) > -.1065 and abs(sum(v.co.x for v in e.verts)) < .24]
    seen = {}; comp = []
    for e in E:
        if e in seen: continue
        st, c = [e], []
        while st:
            q = st.pop()
            if q in seen: continue
            seen[q] = 1; c.append(q); st += [x for v in q.verts for x in v.link_edges if x.is_boundary and x not in seen]
        comp.append(c)
    hole = max(comp, key=len); ring = {v.index for e in hole for v in e.verts}; uv = bm.loops.layers.uv['UVMap']; f0 = set(bm.faces); P = {}; [P.setdefault(v, []).append(e.other_vert(v)) for e in hole for v in e.verts]; a0 = max(P, key=lambda v: v.co.z - 2 * abs(v.co.x)); order = [a0]; prev = None
    while True:
        nx = [q for q in P[order[-1]] if q is not prev]; prev = order[-1]
        if not nx or nx[0] is a0: break
        order.append(nx[0])
    K = 9; ctr = Vector((0, .045, 1.70)); rows = [order]; N_ = len(order)
    for k in range(1, K): rows.append([bm.verts.new(v.co.lerp(ctr, k / K)) for v in order])
    c_ = bm.verts.new(ctr)
    for k in range(K - 1): [bm.faces.new((rows[k][i], rows[k][(i + 1) % N_], rows[k + 1][(i + 1) % N_], rows[k + 1][i])) for i in range(N_)]
    [bm.faces.new((rows[-1][i], rows[-1][(i + 1) % N_], c_)) for i in range(N_)]; bm.verts.index_update(); bm.verts.ensure_lookup_table(); RING = [v.index for v in order]
    print('HOLE', len(comp), [len(c) for c in comp], N_); new = [f for f in bm.faces if f not in f0]
    fr = min((v for v in bm.verts if v.index < n0), key=lambda v: (v.co - Vector((0, -.146, 1.713))).length); u0 = fr.link_loops[0][uv].uv.copy()
    for f in new:
        f.smooth = True
        for l in f.loops: l[uv].uv = u0 + Vector((l.vert.co.x, l.vert.co.y)) * .06
    for l in bm.verts.layers.shape.values():
        for v in bm.verts:
            if v.index >= n0: v[l] = v.co
    nk = [bm.verts.layers.shape.keys()]; g = o.vertex_groups.get('DEF-Head').index; d = bm.verts.layers.deform.active
    for v in bm.verts:
        if v.index >= n0: v[d].clear(); v[d][g] = 1.
    bm.normal_update(); q = [f for f in new if f.normal.dot(f.calc_center_median() - Vector((0, .0, 1.62))) < 0]; len(q) > len(new) / 2 and bmesh.ops.reverse_faces(bm, faces=new); bm.to_mesh(m); bm.free(); n = len(m.vertices); L, a = lap(m); v = co(m)
    # ellipsoid through forehead, temples and the back of the head
    old = np.arange(n) < n0; x, y, z = v.T; g = old & (z > 1.685) & (np.abs(x) < .100) & (y < .0) | old & (z > 1.60) & (y > .02) & (np.abs(x) < .095); P = np.concatenate([v[g]] + [A3(0, .000, 1.781)[None]] * 40 + [A3(0, .104, 1.675)[None]] * 40); M = np.stack([P[:, 0] ** 2, P[:, 1] ** 2, P[:, 1], P[:, 2] ** 2, P[:, 2]], 1); p = np.linalg.lstsq(M, np.ones(len(P)), rcond=None)[0]; cy, cz = -p[2] / 2 / p[1], -p[4] / 2 / p[3]; k = 1 + p[1] * cy ** 2 + p[3] * cz ** 2; ax = np.sqrt(k / p[[0, 1, 3]]); print('SKULL', np.round([cy, cz, *ax], 3)); c = A3(0, cy, cz)
    R = v[RING]; d0 = R - c; d0 /= np.linalg.norm(d0, axis=1, keepdims=True); pole = np.cross(R - R.mean(0), np.roll(R, -1, 0) - R.mean(0)).sum(0); pole /= np.linalg.norm(pole); pole = pole if pole[1] + pole[2] > 0 else -pole; print('POLE', pole.round(2)); w = v.copy(); rho = lambda d: 1 / np.sqrt(((d / ax) ** 2).sum(-1)); r0 = np.linalg.norm(R - c, axis=1)
    for h in range(1, K):
        t = h / K; th = np.arccos(np.clip(d0 @ pole, -1, 1)); e = d0 - (d0 @ pole)[:, None] * pole; e /= np.linalg.norm(e, axis=1, keepdims=True); a_ = th * (1 - t); d = np.cos(a_)[:, None] * pole + np.sin(a_)[:, None] * e; rr = rho(d) + (r0 - rho(d0)) * (1 - ss(0, .45, t)); w[n0 + (h - 1) * N_:n0 + h * N_] = c + d * rr[:, None]
    w[n - 1] = c + pole * rho(pole); s = np.zeros(n, bool); s[RING] = True; s = grow(a, s, 2); fx = np.zeros(n, bool); fx[n0 + 3 * N_:] = True; s = s & ~fx & ~((np.abs(v[:, 0]) > .101) & (v[:, 2] < 1.665) & old); w = fair(L, w, s); return w - v
def recolor(img, tgt, p, out, size=2048, fill=False):
    """keeps the painted detail, moves the average to another skin tone"""
    import cv2; a = cv2.imread(img)[..., ::-1].astype(np.float32) / 255; lin = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); mk = lin.sum(-1) > .02; av = REF.setdefault('av', np.median(lin[mk & (lin.sum(-1) > .12)] if fill else lin[mk], 0))
    if fill: d = cv2.GaussianBlur(cv2.dilate((lin.sum(-1) < .62 * av.sum()).astype(np.float32), np.ones((25, 25))), (0, 0), 14)[..., None]; lin = lin * (1 - d) + av * d
    r = np.asarray(tgt, np.float32) * np.power(np.maximum(lin, 1e-4) / av, p); r = np.clip(r, 0, 1); s = np.where(r <= .0031308, r * 12.92, 1.055 * r ** (1 / 2.4) - .055); s = (s * 255).astype(np.uint8)[..., ::-1]; s = cv2.resize(s, (size, size), interpolation=cv2.INTER_AREA) if s.shape[0] > size else s; cv2.imwrite(out, s)
REF = {}
def skin(name, tex, tgt, lip=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); im = bpy.data.images.load(tex.replace('<UDIM>', '1001')); im.source = 'TILED'; [im.tiles.new(k) for k in (1002, 1003)]; im.filepath = tex; t.image = im; col = t.outputs[0]; rn = nt.nodes.new('ShaderNodeTexImage'); ri = bpy.data.images.load(tex.replace('skin2', 'skin_roughness').replace('<UDIM>', '1001')); ri.source = 'TILED'; [ri.tiles.new(k) for k in (1002, 1003)]; ri.filepath = tex.replace('skin2', 'skin_roughness'); ri.colorspace_settings.name = 'Non-Color'; rn.image = ri; nt.links.new(rn.outputs[0], b.inputs['Roughness'])
    if lip: x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[0].default_value = .75; x.inputs[7].default_value = (*lip, 1); nt.links.new(col, x.inputs[6]); col = x.outputs[2]
    if not lip:
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'blush'; se = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(at.outputs['Color'], se.inputs[0])
        for k_, c_, f_ in ((0, (1.05, .52, .44), .85), (1, (.80, .83, .86), .55)): u = nt.nodes.new('ShaderNodeMath'); u.operation = 'MULTIPLY'; u.inputs[1].default_value = f_; nt.links.new(se.outputs[k_], u.inputs[0]); x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[7].default_value = (*c_, 1); nt.links.new(u.outputs[0], x.inputs[0]); nt.links.new(col, x.inputs[6]); col = x.outputs[2]
    nt.links.new(col, b.inputs['Base Color']); b.inputs['Subsurface Weight'].default_value = .55; b.inputs['Subsurface Radius'].default_value = (1., .38, .22); b.inputs['Subsurface Scale'].default_value = .011; b.inputs['Specular IOR Level'].default_value = .42
    no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 900; no.inputs['Detail'].default_value = 2; at = nt.nodes.new('ShaderNodeTexCoord'); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .22; bp.inputs['Distance'].default_value = .0009; nt.links.new(at.outputs['UV'], no.inputs['Vector']); nt.links.new(no.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal']); return m
def tint(src, name, mul, gam=1.):
    m = src.copy(); m.name = name; nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; l = b.inputs['Base Color'].links[0].from_socket; g = nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = gam; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.clamp_result = False; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*mul, 1); nt.links.new(l, g.inputs[0]); nt.links.new(g.outputs[0], x.inputs[6]); nt.links.new(x.outputs[2], b.inputs['Base Color']); return m
def deformer():
    """node group: strands follow the moving skin"""
    g = bpy.data.node_groups.get('OnSkin')
    if g: return g
    g = bpy.data.node_groups.new('OnSkin', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); a, b, c = g.nodes.new('NodeGroupInput'), g.nodes.new('GeometryNodeDeformCurvesOnSurface'), g.nodes.new('NodeGroupOutput'); g.links.new(a.outputs[0], b.inputs[0]); g.links.new(b.outputs[0], c.inputs[0]); return g
def beardmask(p):
    """p: coordinates of the unchanged base head. 1 inside the beard"""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; line = np.interp(y, [-.170, -.140, -.120, -.095, -.070, -.050, -.036], [1.560, 1.557, 1.556, 1.560, 1.577, 1.603, 1.640]); w = ss(0, .007, line - z) * ss(-.028, -.038, y) * ss(1.440, 1.462, z + .30 * np.maximum(0, -.04 - y)) * ss(1.425, 1.445, z)
    tash = ss(.050, .040, x) * ss(1.5615, 1.5575, z - .10 * np.maximum(0, x - .012)) * ss(1.548, 1.553, z + .30 * np.maximum(0, x - .018)); lip = ((x / .0405) ** 2 + ((z - 1.5345) / np.where(z > 1.5345, .0150, .0098)) ** 2); return np.clip(np.maximum(w, tash * (y < -.10)) * ss(.96, 1.22, lip), 0, 1)
def beard(name, o, base, mat, n=52000):
    """strands bound to the skin by texture coordinates"""
    rng = np.random.default_rng(4); m = o.data; m.calc_loop_triangles(); k = len(m.loop_triangles); tv = np.empty(k * 3, int); tl = np.empty(k * 3, int); m.loop_triangles.foreach_get('vertices', tv); m.loop_triangles.foreach_get('loops', tl); tv, tl = tv.reshape(-1, 3), tl.reshape(-1, 3); uv = np.empty(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); v = co(m); w = beardmask(base)
    def pick(n):
        A = v[tv]; ar = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) * w[tv].max(1); i = rng.choice(k, n * 2, p=ar / ar.sum()); u = rng.random((n * 2, 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]; b = np.stack([1 - u.sum(1), u[:, 0], u[:, 1]], 1); q = beardmask((base[tv[i]] * b[..., None]).sum(1)); ok = np.where(rng.random(n * 2) < q)[0][:n]; return i[ok], b[ok]
    i, b = pick(n); n = len(i); r = (v[tv[i]] * b[..., None]).sum(1); p0 = (base[tv[i]] * b[..., None]).sum(1); vn = np.empty(len(v) * 3); m.vertices.foreach_get('normal', vn); vn = vn.reshape(-1, 3); N = (vn[tv[i]] * b[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True); U = (uv[tl[i]] * b[..., None]).sum(1)
    x = np.abs(p0[:, 0]); chin = ss(.055, .0, x) * ss(1.525, 1.490, p0[:, 2]); up = ss(1.550, 1.620, p0[:, 2]); tash = ss(1.546, 1.553, p0[:, 2]) * ss(.050, .038, x) * (p0[:, 1] < -.10); L = (.0155 + .0125 * chin - .0095 * up - .0045 * tash) * rng.uniform(.7, 1.15, n)
    sd = np.clip(p0[:, 0] / .010, -1, 1)[:, None] * A3(1, 0, 0); dn = A3(0, -.12, -1) + sd * (1.15 * tash[:, None] - .15); dn = dn - N * (dn * N).sum(1, keepdims=True); dn /= np.linalg.norm(dn, axis=1, keepdims=True); from scipy.spatial import cKDTree
    ci, cb = pick(1500); c = (v[tv[ci]] * cb[..., None]).sum(1); _, q = cKDTree(c).query(r); off = c[q] - r; bend = rng.normal(0, .28, (len(c), 3))[q]; ph = rng.uniform(0, 6.28, len(c))[q]; amp = rng.uniform(.0005, .0016, len(c))[q]; K = 7; S = np.empty((n, K, 3)); p = r - N * .0012; S[:, 0] = p; X = np.cross(N, dn)
    for j in range(1, K): u = j / (K - 1); d = N * (.80 * (1 - u) ** 1.2 + .06) + dn * (.45 + .7 * u) + bend * u * .45; d /= np.linalg.norm(d, axis=1, keepdims=True); p = p + d * (L / (K - 1))[:, None]; S[:, j] = p + off * (.34 * u ** 1.3) + (X * np.sin(ph + u * 5)[:, None]) * (amp * u)[:, None]
    c = bpy.data.hair_curves.new(name + 'BeardHair'); c.add_curves([K] * n); c.attributes['position'].data.foreach_set('vector', S.astype(np.float32).ravel()); a = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.broadcast_to(np.interp(np.arange(K) / (K - 1), [0, .5, 1], [.00040, .00036, .00010]), (n, K)).astype(np.float32).ravel()); a = c.attributes.new('surface_uv_coordinate', 'FLOAT2', 'CURVE'); a.data.foreach_set('vector', U.astype(np.float32).ravel())
    c.materials.append(mat); h = bpy.data.objects.new(name + 'BeardHair', c); bpy.context.collection.objects.link(h); c.surface = o; c.surface_uv_map = m.uv_layers[0].name; o.add_rest_position_attribute = True; md = h.modifiers.new('skin', 'NODES'); md.node_group = deformer(); return h
SP = {'upperarm': 1.17, 'lowerarm': 1.14, 'thigh': 1.12, 'calf': 1.08}
def build(name='Man', shirt=None, pants=None, tone=(.62, .355, .235), **k):
    col = bpy.context.collection
    with bpy.data.libraries.load(BASE) as (a, b): b.collections = ['SnowBase']
    C = b.collections[0]; JJ = json.loads(C['joints']); O = {o.name.split('.')[0].replace('B-snow-', '').replace('B-snow_', ''): o for o in C.objects}; bpy.data.objects.remove(O.pop('hair_base'))
    for o in O.values(): col.objects.link(o)
    bpy.data.collections.remove(C); H = O['head']; dv = scalp(H); base = co(H.data); blush(H, base); catchlight(O['eye_dots'], (.041, -.101, 1.623), .0333 * .964 + .0006); y = O['eyes'].data.materials[0]; [setattr(n, 'image', bpy.data.images.load(eyeart(bpy.path.abspath(n.image.filepath)))) for n in y.node_tree.nodes if n.type == 'TEX_IMAGE' and 'eyes_diffuse' in n.image.filepath]
    # skeleton of the base in T pose with the film's names
    J = {}
    for n, (h, t) in JJ.items():
        b = bonemap(n); 
        if b and b != 'head': J.setdefault(b, []).append((A3(*h), A3(*t)))
    JT = {}
    for b, l in J.items(): JT[b] = (l[0][0], l[-1][1]) if b not in ('pelvis',) else (A3(0, -.01, .843), A3(0, -.01, .89))
    for s, q in (('l', 1), ('r', -1)): JT['upperarm_' + s] = (A3(q * .188, .004, 1.361), A3(q * .443, .025, 1.345)); JT['lowerarm_' + s] = (A3(q * .443, .025, 1.345), A3(q * .670, .009, 1.330)); JT['hand_' + s] = (A3(q * .670, .009, 1.330), A3(q * .735, .003, 1.327)); JT['thigh_' + s] = (A3(q * .082, -.006, .843), A3(q * .082, -.007, .490)); JT['calf_' + s] = (A3(q * .082, -.007, .490), A3(q * .083, .019, .081)); JT['clavicle_' + s] = (A3(q * .047, -.004, 1.344), A3(q * .188, .004, 1.361))
    JT['head'] = (A3(0, -.011, 1.500), A3(0, -.019, 1.814)); B = sorted(JT); ix = {b: i for i, b in enumerate(B)}
    cy = lambda z: np.interp(z, [.85, 1.0, 1.154, 1.40, 1.53], [-.01, -.03, -.045, .0, -.01])
    def warp(v, W):
        """broader build, everything given in the T pose of the base"""
        o = v.copy(); z = v[:, 2]; tw = sum(W[:, ix[b]] for b in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r')); yy = cy(z); o[:, 0] += tw * v[:, 0] * .17; fy = np.where(v[:, 1] < yy, .15 + .13 * np.exp(-((z - 1.00) / .11) ** 2), .11); o[:, 1] += tw * (v[:, 1] - yy) * fy
        for s, q in (('l', 1), ('r', -1)):
            arm = [b for b in B if b.endswith('_' + s) and b.split('_')[0] in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')]; aw = W[:, [ix[b] for b in arm]].sum(1); o[:, 0] += q * .032 * aw; hw = aw - W[:, ix['upperarm_' + s]] - W[:, ix['lowerarm_' + s]]; hc = JT['hand_' + s][0]; o += (hw * .09)[:, None] * (v - hc); lw = W[:, ix['thigh_' + s]] + W[:, ix['calf_' + s]]; o[:, 0] += q * .010 * (lw + W[:, ix['foot_' + s]] + W[:, ix['ball_' + s]])
            for b, f in SP.items(): i = ix[f'{b}_{s}']; h, t = JT[f'{b}_{s}']; a = (t - h) / np.linalg.norm(t - h); d = v - h; d = d - (d @ a)[:, None] * a; o += (W[:, i] * (f - 1))[:, None] * d
        for s in 'lr':          # slim wrists, fuller forearm muscle
            h, t = JT['lowerarm_' + s]; L = np.linalg.norm(t - h); a = (t - h) / L; d = v - h; u = (d @ a) / L; d = d - (d @ a)[:, None] * a; w = np.clip(W[:, ix['lowerarm_' + s]] + W[:, ix['hand_' + s]], 0, 1); o += (w * (-.17 * np.exp(-((u - .95) / .20) ** 2) + .05 * np.exp(-((u - .28) / .20) ** 2)))[:, None] * d
        i = ix['neck_01']; o[:, 0] += W[:, i] * v[:, 0] * .20; o[:, 1] += W[:, i] * (v[:, 1] - 0.) * .16; o += (W[:, ix['head']] * HS)[:, None] * (v - A3(0, -.01, 1.45)); return o * SC
    HS = .125; SC = .9990; JW = {}
    for b, (h, t) in JT.items(): W = np.zeros((2, len(B))); W[:, ix[b]] = 1; JW[b] = warp(np.stack([h, t]), W)
    for s in 'lr': JW['clavicle_' + s][1] = JW['upperarm_' + s][0]
    for a, b in (('spine_01', 'spine_02'), ('spine_02', 'spine_03'), ('spine_03', 'neck_01'), ('neck_01', 'head')): JW[a][1] = JW[b][0]
    WW = {}; vv = {}
    for n, f in (('eyes', .972), ('eye_corneas', .964)):
        v = co(O[n].data); q = np.sign(v[:, 0])[:, None] * A3(.041, 0, 0) + A3(0, -.101, 1.623); print('EYE', n, np.percentile(np.linalg.norm(v - q, axis=1), [0, 50, 100]).round(4)); O[n].data.vertices.foreach_set('co', (q + (v - q) * f).ravel())
    for n, o in O.items():
        W, bad = weights(o, B); v = co(o.data) + (dv if n == 'head' else 0)
        if n in ('eyes', 'eye_corneas', 'eye_dots'): W[:] = 0; W[:, ix['head']] = 1
        elif bad.any() or n in ('gums_lower', 'gums_upper', 'teeth_lower', 'teeth_upper', 'tongue', 'eyebrows'): W[bad if n in ('head', 'body', 'shirt', 'pants', 'shoes_base', 'shoes_parts', 'shoes_bottom') else slice(None)] = 0
        if n in ('gums_lower', 'gums_upper', 'teeth_lower', 'teeth_upper', 'tongue', 'eyebrows'): W[:, ix['head']] = 1
        elif n.startswith('shoes') and n != 'shoes_base': W[:] = 0; W[np.arange(len(v)), [ix[f"{'ball' if y < -.125 else 'foot'}_{'l' if x > 0 else 'r'}"] for x, y in v[:, :2]]] = 1
        elif bad.any(): from scipy.spatial import cKDTree; g = ~bad; W[bad] = W[g][cKDTree(v[g]).query(v[bad])[1]]
        if n == 'head':     # ears a little smaller
            ear = np.array([sum(e.weight for e in x.groups if 'Ear' in o.vertex_groups[e.group].name) for x in o.data.vertices]).clip(0, 1)
            for q in (1, -1): s = ear * (v[:, 0] * q > 0); v = v + (s * -.16)[:, None] * (v - A3(q * .096, -.030, 1.605))
            dk = np.stack([np.array([p.co for p in kb.data]) for kb in o.data.shape_keys.key_blocks[1:]]) - co(o.data)[None]; dv2 = v - co(o.data)
        WW[n] = W; vv[n] = warp(v, W)
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks: c = np.empty(len(v) * 3); kb.data.foreach_get('co', c); d = c.reshape(-1, 3) - co(o.data); kb.data.foreach_set('co', (vv[n] + d * ((1 + HS) * SC)).ravel())
        o.data.vertices.foreach_set('co', vv[n].ravel()); o.data.update()
    neckline(O, vv, SC)
    # T pose -> relaxed A pose (deformed once, stored as the new rest shape)
    def rig(nm, JP):
        arm = bpy.data.armatures.new(nm); ao = bpy.data.objects.new(nm, arm); col.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT'); e = arm.edit_bones.new('Root'); e.head = (0, .05, 0); e.tail = (0, -.05, 0); par = dict(pelvis='Root', spine_01='pelvis', spine_02='spine_01', spine_03='spine_02', neck_01='spine_03', head='neck_01')
        for s in 'lr':
            par |= {f'clavicle_{s}': 'spine_03', f'upperarm_{s}': f'clavicle_{s}', f'lowerarm_{s}': f'upperarm_{s}', f'hand_{s}': f'lowerarm_{s}', f'thigh_{s}': 'pelvis', f'calf_{s}': f'thigh_{s}', f'foot_{s}': f'calf_{s}', f'ball_{s}': f'foot_{s}'}
            for f in ('index', 'middle', 'ring', 'pinky', 'thumb'): par |= {f'{f}_01_{s}': f'hand_{s}', f'{f}_02_{s}': f'{f}_01_{s}', f'{f}_03_{s}': f'{f}_02_{s}'}
            if f'eye_{s}' in JP: par |= {f'eye_{s}': 'head'}
        for b, (h, t) in JP.items(): e = arm.edit_bones.new(b); e.head = h; e.tail = t
        for b, p in par.items(): arm.edit_bones[b].parent = arm.edit_bones[p]
        bpy.ops.object.mode_set(mode='OBJECT'); return ao
    t = rig('TmpT', JW); body = [n for n in ('body', 'shirt')]
    for n in body: groups(O[n], WW[n], B); m = O[n].modifiers.new('a', 'ARMATURE'); m.object = t; m.use_deform_preserve_volume = True; m = O[n].modifiers.new('c', 'CORRECTIVE_SMOOTH'); m.iterations = 8; m.factor = .5; m.use_only_smooth = False
    for s, q in (('l', 1), ('r', -1)):
        def turn(b, ax, deg): p = t.pose.bones[b]; R = t.data.bones[b].matrix_local.to_3x3(); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (R.transposed() @ Matrix.Rotation(math.radians(deg), 3, ax) @ R).to_quaternion()
        turn('clavicle_' + s, 'Y', q * 5); turn('upperarm_' + s, 'Y', q * 47); turn('lowerarm_' + s, 'Z', -q * 9)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); JA = {b: (np.array(t.pose.bones[b].head), np.array(t.pose.bones[b].tail)) for b in JW}
    for n in body:
        e = O[n].evaluated_get(dg); m = e.to_mesh(); v = co(m); e.to_mesh_clear(); vv[n] = v
    for n in body: O[n].modifiers.clear(); O[n].data.shape_keys and O[n].shape_key_clear(); O[n].data.vertices.foreach_set('co', vv[n].ravel()); O[n].data.update()
    bpy.data.objects.remove(t); ec = {}
    for s, q in (('l', 1), ('r', -1)): W = np.zeros((1, len(B))); W[:, ix['head']] = 1; ec[s] = warp(A3(q * .041, -.101, 1.623)[None], W)[0]; JA['eye_' + s] = (ec[s], ec[s] + A3(0, -.03, 0))
    ao = rig(name + 'Rig', JA); ao['toon'] = 1; ao['snow'] = 1; ao['eye_h'] = float(ec['l'][2])
    tx = ASSETS + '/snowtex/'; SK, UL, LL = (bpy.data.materials.get(x) for x in ('SnowSkin', 'SnowLipU', 'SnowLipL'))
    if not SK: SK = skin('SnowSkin', tx + 'skin2.<UDIM>.png', tone); UL = skin('SnowLipU', tx + 'skin2.<UDIM>.png', tone, (.39, .150, .118)); LL = skin('SnowLipL', tx + 'skin2.<UDIM>.png', tone, (.43, .160, .128))
    for n in ('head', 'body'):
        for i, x in enumerate(O[n].data.materials): O[n].data.materials[i] = {'upper': UL, 'lower': LL}.get(x.name.split('.')[1].split('_')[-2] if 'lip' in x.name else '', SK)
    if shirt: x = O['shirt'].data; x.materials[0] = tint(x.materials[0], name + 'Shirt', shirt)
    if pants: x = O['pants'].data; x.materials[0] = tint(x.materials[0], name + 'Pants', pants)
    Bk = B
    for n, o in O.items():
        o.name = name + ''.join(p.capitalize() for p in n.split('_')); o.data.name = o.name; o.parent = ao; o.modifiers.clear()
        if n in ('eyes', 'eye_corneas', 'eye_dots'): x = vv[n][:, 0]; o.vertex_groups.clear(); [o.vertex_groups.new(name=f'eye_{s}').add(np.where(x * q > 0)[0].tolist(), 1, 'REPLACE') for s, q in (('l', 1), ('r', -1))]
        else: groups(o, WW[n], Bk)
        m = o.modifiers.new('arm', 'ARMATURE'); m.object = ao; m.use_deform_preserve_volume = n in ('body', 'shirt', 'pants')
        if n in ('body', 'shirt', 'pants'): m = o.modifiers.new('smooth', 'CORRECTIVE_SMOOTH'); m.iterations = 6; m.factor = .5
        lv = 2 if n in ('head', 'body') else 0 if 'teeth' in n or 'gums' in n else 1
        if lv: m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 1; m.render_levels = lv; m.use_limit_surface = False
        o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    for n, c, w in (('teeth_lower', (.80, .74, .64), 0), ('teeth_upper', (.80, .74, .64), 0), ('gums_lower', None, .15), ('gums_upper', None, .15), ('tongue', None, .15)):          # full scattering turns small teeth green
        for sl in O[n].material_slots:
            for q in sl.material.node_tree.nodes:
                if q.type == 'BSDF_PRINCIPLED': q.inputs['Subsurface Weight'].default_value = w; q.inputs['Base Color'].default_value = (*c, 1) if c else q.inputs['Base Color'].default_value
    T.EX, T.EY, T.EZ = float(ec['l'][0]), float(ec['l'][1]), float(ec['l'][2]); hm = hairmat(name + 'Strand', .76, .32, .50); beard(name, O['head'], base, hm); bpy.data.objects[name + 'BeardHair'].parent = ao; specs(name, ao, ec); O['eyebrows'].data.materials[0] = BROW(); thin(O['eyebrows'], .70); return ao
def thin(o, k):
    """brows: less high, tapering to the temple"""
    v = co(o.data); x = np.abs(v[:, 0]); mid = np.array([v[(np.abs(x - q) < .010) & (v[:, 0] * sg > 0), 2].mean() for q, sg in zip(x, np.sign(v[:, 0]))]); u = (x - x.min()) / (x.max() - x.min()); d = (v[:, 2] - mid) * (k * (1 - .35 * ss(.45, 1, u)) - 1)
    for kb in o.data.shape_keys.key_blocks if o.data.shape_keys else []: c = np.empty(len(v) * 3); kb.data.foreach_get('co', c); c = c.reshape(-1, 3); c[:, 2] += d; kb.data.foreach_set('co', c.ravel())
    v[:, 2] += d; o.data.vertices.foreach_set('co', v.ravel()); o.data.update()
def BROW():
    m = bpy.data.materials.get('SnowBrow')
    if not m: m = bpy.data.materials.new('SnowBrow'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.040, .022, .014, 1); b.inputs['Roughness'].default_value = .6
    return m
def groups(o, W, B):
    o.vertex_groups.clear()
    for i, b in enumerate(B):
        w = np.round(W[:, i], 3); k = np.where(w > .002)[0]
        if len(k): g = o.vertex_groups.new(name=b); [g.add(k[w[k] == q].tolist(), float(q), 'REPLACE') for q in np.unique(w[k])]
def neckline(O, vv, SC):
    """V neck -> crew neck"""
    o = O['shirt']; m = o.data; L, a = lap(m); v = vv['shirt']; bm = bmesh.new(); bm.from_mesh(m); r = np.zeros(len(v), bool); r[[x.index for e in bm.edges if e.is_boundary for x in e.verts if x.co.z > 1.30 * SC and abs(x.co.x) < .20]] = True; bm.free(); i = np.where(r)[0]; tr = []
    for n in ('body', 'head'):
        x = O[n].data; x.calc_loop_triangles(); tr.append(BVHTree.FromPolygons([tuple(q) for q in vv[n]], [tuple(t.vertices) for t in x.loop_triangles]))
    c = A3(0, .008, 0); w = v.copy(); zz = 1.452 * SC
    def low(x, y):          # height of the skin under a point close to the neck
        h = [q[0].z for q in (t.ray_cast(Vector((x, y, zz)), Vector((0, 0, -1))) for t in tr) if q[0] is not None]; return max(h) if h else zz - .05
    for j in i:
        p = v[j] - c; ph = math.atan2(p[0], -p[1]); f = .5 + .5 * math.cos(ph); d = Vector((math.sin(ph), -math.cos(ph), 0)); hit = [h[3] for h in (t.ray_cast(Vector((c[0], c[1], zz)), d) for t in tr) if h[0] is not None and h[3] < .2]; R = (max(hit) if hit else .075) + .013 + .010 * f ** 2; x, y = c[0] + d.x * R, c[1] + d.y * R; w[j] = (x, y, low(x, y) + .009)
    for _ in range(6):          # even height along the ring
        z = w[i][:, 2]; ph = np.arctan2(w[i][:, 0], -w[i][:, 1] + c[1]); dd = np.abs((ph[:, None] - ph[None] + np.pi) % (2 * np.pi) - np.pi); k = np.exp(-(dd / .35) ** 2); w[i, 2] = np.maximum(z * .5 + .5 * (k @ z) / k.sum(1), z - .003)
    fr = grow(a, r, 10) & ~r & (v[:, 2] > 1.10 * SC); w = fair(L, w, fr)
    for _ in range(2):
        for j in np.where(fr | r)[0]:
            for t in tr:
                q, nn, _, d = t.find_nearest(Vector(w[j]))
                if q is not None and d < .05:
                    s = (Vector(w[j]) - q).dot(nn)
                    if s < .0065: w[j] = np.array(Vector(w[j]) + nn * (.0065 - s))
    vv['shirt'] = w; m.vertices.foreach_set('co', w.ravel()); m.update(); rp = w[i] - c; rph = np.arctan2(rp[:, 0], -rp[:, 1]); rR = np.hypot(rp[:, 0], rp[:, 1]); k = np.argsort(rph); m.calc_loop_triangles(); ts = BVHTree.FromPolygons([tuple(q) for q in w], [tuple(t.vertices) for t in m.loop_triangles])
    for n in ('body', 'head'):
        x = O[n].data; u = vv[n]; x.vertices.foreach_set('co', u.ravel()); x.update(); nn = np.empty(len(u) * 3); x.vertices.foreach_get('normal', nn); nn = nn.reshape(-1, 3); q = u - c; ph = np.arctan2(q[:, 0], -q[:, 1]); lim = np.interp(ph, rph[k], rR[k], period=2 * np.pi); mv = np.zeros(len(u))
        for j in np.where((u[:, 2] < 1.47 * SC) & (u[:, 2] > 1.0) & (np.hypot(q[:, 0], q[:, 1]) > lim + .003) & (np.abs(u[:, 0]) < .30))[0]:
            h = ts.find_nearest(Vector(u[j]))
            if h[0] is not None and h[3] < .03: mv[j] = -.012
        dl = nn * mv[:, None]; vv[n] = u + dl
        if x.shape_keys:
            for kb in x.shape_keys.key_blocks: z = np.empty(len(u) * 3); kb.data.foreach_get('co', z); kb.data.foreach_set('co', (z.reshape(-1, 3) + dl).ravel())
        x.vertices.foreach_set('co', vv[n].ravel()); x.update()
def specs(name, ao, ec):
    """black frames, grey temples, fitted to the ears"""
    bk = bpy.data.materials.get('SpecBlack') or T_mat('SpecBlack', (.012, .012, .014), .22); gr = bpy.data.materials.get('SpecGrey') or T_mat('SpecGrey', (.36, .37, .39), .35); EX, EY, EZ = ec['l']; fy = lambda x: -.1920 + 3.4 * x * x; hw, hh = .0365, .0295; cx = EX + .0035
    for q in (1, -1):
        P = []
        for t in np.linspace(0, 2 * math.pi, 60, endpoint=False):
            c, s = math.cos(t), math.sin(t); e = .62; x = cx + hw * math.copysign(abs(c) ** e, c); z = EZ - .003 + hh * math.copysign(abs(s) ** e, s); x += (.003 if c > 0 else -.001) * s; x += .006 * max(0, -s) * max(0, -c); P.append((q * x, fy(x), z))
        T.tube(f'{name}Rim{q}', P, [.0030] * 60, bk, ao, 'head', closed=True, flat=1.25); x0 = cx + hw + .002; T.tube(f'{name}Hinge{q}', [(q * x0, fy(x0), EZ + .013), (q * (x0 + .010), fy(x0) + .010, EZ + .014), (q * (x0 + .0165), fy(x0) + .034, EZ + .014)], [.0036, .0036, .0030], bk, ao, 'head')
        T.tube(f'{name}Temple{q}', [(q * (x0 + .0165), fy(x0) + .034, EZ + .014), (q * .1105, -.075, EZ + .013), (q * .1170, -.035, EZ + .012), (q * .1200, -.005, EZ + .006), (q * .1190, .012, EZ - .012)], [.0027] * 5, gr, ao, 'head')
    x1 = cx - hw; T.tube(name + 'Bridge', [(x, fy(x) - .001, EZ + .008 + .004 * (1 - (x / x1) ** 2)) for x in np.linspace(-x1, x1, 9)], [.0028] * 9, bk, ao, 'head')
def T_mat(n, c, r): m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return m
def textures(src, tone):
    d = ASSETS + '/snowtex/'; os.makedirs(d, exist_ok=True); import shutil, cv2
    for k in ('1001', '1002', '1003'): recolor(f'{src}/skin_diffuse.{k}.png', tone, .62, f'{d}skin2.{k}.png'); a = cv2.imread(f'{src}/skin_roughness.{k}.png'); cv2.imwrite(f'{d}skin_roughness.{k}.png', cv2.resize(a, (1024, 1024), interpolation=cv2.INTER_AREA))

def eyeart(path, cx=942, cy=1106, r=262, pupil=.40, a=(168, 104, 56), b=(92, 50, 24), name='eyes_brown'):
    """paints a warm brown iris with fibres, dark ring and a smaller pupil into the eye texture"""
    import cv2; im = cv2.imread(path)[..., ::-1].astype(np.float32); y, x = np.mgrid[:im.shape[0], :im.shape[1]]; d = np.hypot(x - cx, y - cy) / r; an = np.arctan2(y - cy, x - cx); rng = np.random.default_rng(3); fb = sum(rng.uniform(.4, 1) * np.sin(an * k + rng.uniform(0, 6.3) + 2.2 * d * rng.uniform(-1, 1)) for k in (23, 37, 51, 74, 95)) / 5
    t = np.clip((d - pupil) / (1 - pupil), 0, 1); c = A3(*a) * (1 - ss(.25, 1, t))[..., None] + A3(*b) * ss(.25, 1, t)[..., None]; c = c * (1 + .30 * fb * ss(0, .3, t))[..., None] * (1 + .45 * ss(-.2, .9, np.sin(an)) * ss(.0, .5, t) * (1 - ss(.75, 1, t)))[..., None]; c = c * (1 - .72 * ss(.84, 1.0, d))[..., None]; c = c * ss(pupil - .03, pupil + .05, d)[..., None] + 5 * (1 - ss(pupil - .03, pupil + .05, d))[..., None]; w = (1 - ss(.985, 1.05, d))[..., None]; scl = np.maximum(im, A3(236, 232, 228) * (1 - ss(1.4, 2.6, d))[..., None]); o = c * w + scl * (1 - w); out = f'{ASSETS}/snowtex/{name}.png'; cv2.imwrite(out, np.clip(o, 0, 255).astype(np.uint8)[..., ::-1]); return out
def catchlight(o, e, R, k=2.8, at=(-.0085, .0095)):
    """small highlight on the wet surface, upper left, same weight at every exposure"""
    v = co(o.data); w = v.copy()
    for q in (1, -1): i = v[:, 0] * q > 0; c = v[i].mean(0); x = at[0] + (v[i, 0] - c[0]) * k; z = at[1] + (v[i, 2] - c[2]) * k; w[i] = np.stack([q * e[0] + x, e[1] - np.sqrt(R * R - x * x - z * z), e[2] + z], 1)
    o.data.vertices.foreach_set('co', w.ravel()); o.data.update(); m = bpy.data.materials.get('CatchDot')
    if not m: m = bpy.data.materials.new('CatchDot'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new('ShaderNodeEmission'); b = nt.nodes.new('ShaderNodeOutputMaterial'); u = nt.nodes.new('ShaderNodeValue'); u.name = u.label = 'catch'; nt.links.new(u.outputs[0], a.inputs['Strength']); a.inputs['Color'].default_value = (.42, .41, .39, 1); nt.links.new(a.outputs[0], b.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m)
def blush(o, p):
    """redder nose, cheeks and ears, a hint of stubble on the scalp. p: base coordinates"""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; g = lambda c, r: np.exp(-(((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) / r ** 2)); r = .85 * g((0, -.168, 1.578), .020) + .75 * g((.058, -.120, 1.572), .024) + .80 * ss(.098, .112, x) + .30 * g((0, -.150, 1.74), .05); st = ss(1.60, 1.70, z + 1.1 * np.maximum(0, y + .02)) * ss(-.125, -.075, y - .35 * (z - 1.72)) * (x < .1005)
    a = o.data.attributes.new('blush', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.stack([np.clip(r, 0, 1), np.clip(st, 0, 1), r * 0, r * 0 + 1], 1).astype(np.float32).ravel())
# ------------------------------------------------------------------ the girl
def girl(name='Kid', tone=(.60, .33, .215), **k):
    """body, curls and proportions of pixar.build(child), head of the CC-BY character "Rain" (Blender Studio), made rounder and younger"""
    import pixar; ao = pixar.build(name, child=True, **k); col = bpy.context.collection
    for o in list(ao.children):
        if any(q in o.name for q in ('Head', 'Eye', 'Lid', 'Lash', 'Mouth', 'Cornea', 'Spark', 'Brow', 'Neck', 'Rim', 'Hinge', 'Temple', 'Bridge')): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(ASSETS + '/rainbase.blend') as (a, b): b.collections = ['RainBase']
    C = b.collections[0]; e = np.array(C['eye']); O = {o.name.split('.')[0].replace('R-', ''): o for o in C.objects}; [col.objects.link(o) for o in O.values()]; bpy.data.collections.remove(C); s = 1.24; EY = A3(0, -.098, 1.640); DZ = A3(0, 0, -.026)
    def young(v, brow=False):
        o = v - A3(0, e[1], e[2]); z = o[:, 2]; low = ss(.0, -.07, z) * ss(-.150, -.095, z); o[:, 0] *= 1 + .07 * low; o[:, 2] = np.where(z < 0, z * (1 - .10 * ss(0, -.06, z)), z); o[:, 1] += .012 * low * ss(-.0, -.05, o[:, 1]) * ss(.03, .0, np.abs(o[:, 0])); w = o * s + EY; nk = ss(1.485, 1.44, w[:, 2]); r = np.hypot(w[:, 0], w[:, 1] - .012); lim = np.minimum(r, .066) / np.maximum(r, 1e-6); w[:, 0] *= 1 + nk * (lim - 1); w[:, 1] = .012 + (w[:, 1] - .012) * (1 + nk * (lim - 1)); w[:, 2] -= nk * .035; return w
    catchlight(O['eye_dots'], tuple(e), .0385, 2.6, (-.010, .0105))
    for n, o in O.items():
        v = co(o.data); w = young(v); f = 1.
        if n in ('eyes', 'eye_cornea'): c = np.sign(v[:, 0])[:, None] * A3(e[0], 0, 0) + A3(0, e[1], e[2]); w = young(c + (v - c) * (.985 if n == 'eyes' else .98))
        if n == 'eyebrows': c = np.zeros_like(w); x = np.abs(w[:, 0]); m = np.stack([w[np.abs(x - q) < .012].mean(0) if (np.abs(x - q) < .012).any() else w[np.argmin(np.abs(x - q))] for q in x]); u_ = (x - x.min()) / (x.max() - x.min()); w[:, 2] = m[:, 2] + (w[:, 2] - m[:, 2]) * .50 * (.30 + .70 * ss(.0, .14, u_)) + .004
        for kb in (o.data.shape_keys.key_blocks if o.data.shape_keys else []): c = np.empty(len(v) * 3); kb.data.foreach_get('co', c); d = c.reshape(-1, 3) - v; kb.data.foreach_set('co', (T.childmap(w + d * s) + DZ).ravel()); kb.name = kb.name
        g = T.childmap(w) + DZ; o.data.vertices.foreach_set('co', g.ravel()); o.data.update(); o.vertex_groups.clear(); o.modifiers.clear(); o.name = name + n.title().replace('_', ''); o.parent = ao
        if n.startswith('eye_') or n == 'eyes': [o.vertex_groups.new(name=f'eye_{t}').add(np.where(g[:, 0] * q > 0)[0].tolist(), 1, 'REPLACE') for t, q in (('l', 1), ('r', -1))]
        elif n == 'head':
            h = ss(1.39, 1.47, w[:, 2]); a_, b_ = o.vertex_groups.new(name='head'), o.vertex_groups.new(name='neck_01'); [(a_.add([i], float(q), 'REPLACE'), b_.add([i], float(1 - q), 'REPLACE')) for i, q in enumerate(h)]
        else: o.vertex_groups.new(name='head').add(range(len(v)), 1, 'REPLACE')
        m = o.modifiers.new('arm', 'ARMATURE'); m.object = ao; m = o.modifiers.new('sub', 'SUBSURF'); m.levels = 1; m.render_levels = 1; o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
        if n == 'head':
            x_, y_, z_ = np.abs(w[:, 0]), w[:, 1], w[:, 2]; g_ = lambda c, r: np.exp(-(((x_ - c[0]) ** 2 + (y_ - c[1]) ** 2 + (z_ - c[2]) ** 2) / r ** 2)); r_ = .95 * g_((.066, -.110, 1.578), .030) + .6 * g_((0, -.150, 1.590), .018); at_ = o.data.attributes.new('blush', 'FLOAT_COLOR', 'POINT'); at_.data.foreach_set('color', np.stack([np.clip(r_, 0, 1), r_ * 0, r_ * 0, r_ * 0 + 1], 1).astype(np.float32).ravel())
        if n == 'head': cr = w[(w[:, 2] > 1.700)]; cr = cr[np.abs(cr[:, 0]) < .5]; lo, hi = cr.min(0), cr.max(0)
    # materials
    import cv2; t = ASSETS + '/snowtex/'; REF.clear(); recolor(t + 'rain_diffuse2.png', tone, .45, t + 'girl.png', fill=True); REF.clear(); m = bpy.data.materials.new('GirlSkin'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; x = nt.nodes.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(t + 'girl.png'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'blush'; se = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(at.outputs['Color'], se.inputs[0]); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .8; nt.links.new(se.outputs[0], mu.inputs[0]); mi = nt.nodes.new('ShaderNodeMix'); mi.data_type = 'RGBA'; mi.blend_type = 'MULTIPLY'; mi.inputs[7].default_value = (1.05, .56, .50, 1); nt.links.new(mu.outputs[0], mi.inputs[0]); nt.links.new(x.outputs[0], mi.inputs[6]); nt.links.new(mi.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .50; b.inputs['Subsurface Weight'].default_value = .55; b.inputs['Subsurface Radius'].default_value = (1, .38, .22); b.inputs['Subsurface Scale'].default_value = .010
    O['head'].data.materials.clear(); O['head'].data.materials.append(m); O['eyebrows'].data.materials[0] = BROW(); y = O['eyes'].data; me = y.materials[0]; y.materials[0] = tint(me, 'GirlEyes', (1., 1., 1.)) ; [setattr(n, 'image', bpy.data.images.load(eyeart(t + 'rain_eyes.png', 926, 1110, 240, .46, (178, 108, 56), (98, 52, 26), 'eyes_girl'))) for n in y.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE']
    bpy.data.objects.remove(O.pop('eye_cornea'))          # the lens shell only darkens the eye with the few light bounces of the film
    # curls fitted to the skull
    h = bpy.data.objects[name + 'Hair']; a = h.data.attributes['position']; c = np.empty(len(a.data) * 3, np.float32); a.data.foreach_get('vector', c); c = c.reshape(-1, 3); tb = T.childmap(A3([.166, .030, 1.590]))[0]; zz = T.childmap(A3([.166, .03, 1.60], [.166, .03, 1.565]))[:, 2]; wb = ss(zz[0], zz[1], c[:, 2]) * ss(tb[0] * .80, tb[0] * .92, np.abs(c[:, 0])); sg = np.sign(c[:, 0])[:, None]; TB = np.concatenate([sg * tb[0], sg * 0 + tb[1], sg * 0 + tb[2]], 1); c = c + wb[:, None] * ((c - TB) * -.20 + np.concatenate([sg * .010, sg * 0 + .020, sg * 0 + .006], 1)); k0 = T.childmap(A3([0, .016, 1.695], [.156, .016, 1.695], [0, .178, 1.695], [0, .016, 1.845])); ctr = np.array([0, (lo[1] + hi[1]) / 2, 1.700]); k1 = T.childmap(A3(ctr, [.118 * s / 1.24, ctr[1], 1.70], [0, hi[1], 1.70], [0, ctr[1], hi[2]])); f = np.array([(k1[1, 0]) / k0[1, 0], (k1[2, 1] - k1[0, 1]) / (k0[2, 1] - k0[0, 1]), (k1[3, 2] - k1[0, 2]) / (k0[3, 2] - k0[0, 2])]); print('HAIRFIT', f.round(3), (hi - lo).round(3)); a.data.foreach_set('vector', ((c - k0[0]) * f * 1.02 + k1[0] + DZ).astype(np.float32).ravel())
    print('KIDS', [o.name for o in ao.children])
    for o in ao.children:
        if o.type == 'MESH' and any(q in o.name for q in ('Hair', 'Curl', 'Tie', 'Cap', 'Band', 'Scrunch', 'Bow')): v = co(o.data); tie_ = 'Hair' not in o.name and 'Cap' not in o.name; o.data.vertices.foreach_set('co', ((v - k0[0]) * f * (1.02 if tie_ else 1.0) + k1[0] + DZ).ravel()); o.data.update()
    ec = T.childmap(np.array([[e[0] * s, -.098, 1.640]]))[0] + DZ; bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for t_, q in (('l', 1), ('r', -1)):
        for bn in ('eye', 'lidu', 'lidl'): eb = ao.data.edit_bones[f'{bn}_{t_}']; eb.head = (q * ec[0], ec[1], ec[2]); eb.tail = (q * ec[0], ec[1] - .03, ec[2])
    bpy.ops.object.mode_set(mode='OBJECT'); ao['snow'] = 1; ao['eye_h'] = float(ec[2]); roundspecs(name, ao, ec)
    cp = bpy.data.objects[name + 'Curls']; m = bpy.data.materials.new('KidScalp'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.012, .006, .004, 1); b.inputs['Roughness'].default_value = .75; cp.data.materials.clear(); cp.data.materials.append(m)
    for k_ in ('MAT-rain.teeth', 'MAT-rain.gums', 'MAT-rain.tongue'):
        for q in bpy.data.materials[k_].node_tree.nodes if k_ in bpy.data.materials else ():
            if q.type == 'BSDF_PRINCIPLED': q.inputs['Subsurface Weight'].default_value = .1
    return ao
def browneyes(m):
    nt = m.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; l = b.inputs['Base Color'].links[0].from_socket; sp = nt.nodes.new('ShaderNodeSeparateColor'); sp.mode = 'HSV'; nt.links.new(l, sp.inputs[0]); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .18; mr.inputs[2].default_value = .34; nt.links.new(sp.outputs[1], mr.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[0]); cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.008, .004, .002, 1); cr.color_ramp.elements[1].color = (.95, .47, .17, 1); cr.color_ramp.elements[1].position = .34; nt.links.new(sp.outputs[2], cr.inputs[0]); nt.links.new(l, mx.inputs[6]); nt.links.new(cr.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
def roundspecs(name, ao, ec):
    p = bpy.data.materials.get('SpecPurple') or T_mat('SpecPurple', (.30, .06, .36), .25); EX, EY, EZ = ec; r = .0385; cx = EX + .001; fy = lambda x: EY - .0660 + 3.2 * x * x
    for q in (1, -1):
        P = [(q * (cx + r * math.cos(t)), fy(cx + r * math.cos(t)), EZ - .003 + r * .97 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 56, endpoint=False)]; T.tube(f'{name}Rim{q}', P, [.0017] * 56, p, ao, 'head', closed=True); x0 = cx + r; T.tube(f'{name}Temple{q}', [(q * x0, fy(x0), EZ + .004), (q * (x0 + .010), fy(x0) + .030, EZ + .005), (q * (x0 + .013), fy(x0) + .075, EZ + .004), (q * (x0 + .014), fy(x0) + .108, EZ - .004)], [.0015] * 4, p, ao, 'head')
    x1 = cx - r; T.tube(name + 'Bridge', [(x, fy(x), EZ + .004 + .005 * (1 - (x / x1) ** 2)) for x in np.linspace(-x1, x1, 9)], [.0016] * 9, p, ao, 'head')
