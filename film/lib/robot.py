"""HAMUDI: physical robot body (rigid shells skinned 1:1 to bones), screen face with expressive eyes. Also 'v0.1', the scrap robot from 2026."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from human import nodes, setp, new_mesh

def simple(name, **k):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, b = nodes(name); setp(b, **k); return m

def shell_material(name, col, rough=.32, wear=.5):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, b = nodes(name); N = nt.nodes.new; L = nt.links.new; setp(b, rough=rough, coat=.25, coat_r=.12)
    tc = N('ShaderNodeTexCoord'); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 6; L(tc.outputs['Object'], n.inputs[0])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .75
    r.color_ramp.elements[0].color = (*[c * (1 - .16 * wear) for c in col], 1); r.color_ramp.elements[1].color = (*col, 1); L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color'])
    mr = N('ShaderNodeMapRange'); mr.inputs[3].default_value = rough * .8; mr.inputs[4].default_value = min(1, rough * 1.5); L(n.outputs[0], mr.inputs[0]); L(mr.outputs[0], b.inputs['Roughness'])
    return m

def emissive(name, col, s):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, b = nodes(name); setp(b, color=(0, 0, 0), emit=col, emit_s=s, rough=.4); return m

class Rigid:
    def __init__(s): s.v=[]; s.f=[]; s.m=[]; s.b=[]; s.mats=[]
    def mat(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s, v, f, m, bone):
        o = len(s.v); s.v += [Vector(p) for p in v]; s.f += [[i + o for i in q] for q in f]; s.m += [s.mat(m)] * len(f); s.b += [bone] * len(v)
    def loft(s, rings, m, bone, M=None, seg=32, caps=True, smooth=False):
        """rings: (z, rx, ry, cx, cy, p) superellipse cross-sections"""
        M = M or Matrix(); V, F = [], []
        if smooth:
            from scipy.interpolate import PchipInterpolator
            full = np.array([(list(r[:3]) + (list(r[3:5]) if len(r) > 4 else [0, 0]) + [r[5] if len(r) > 5 else 2.6]) for r in rings]); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(full[:, :3], axis=0), axis=1))]
            uu = np.unique(np.concatenate([np.linspace(a, b, 5) for a, b in zip(u, u[1:])])); from scipy.interpolate import Akima1DInterpolator
            rings = [tuple(x) for x in Akima1DInterpolator(u, full)(uu)]
        for r in rings:
            z, rx, ry = r[:3]; cx, cy = (r[3], r[4]) if len(r) > 4 else (0, 0); p = r[5] if len(r) > 5 else 2.6
            for k in range(seg):
                a = 2 * math.pi * k / seg; c, q = math.cos(a), math.sin(a)
                V.append(M @ Vector((cx + rx * math.copysign(abs(c) ** (2 / p), c), cy + ry * math.copysign(abs(q) ** (2 / p), q), z)))
        n = len(rings)
        for i in range(n - 1):
            for k in range(seg): F.append([i*seg + k, i*seg + (k+1) % seg, (i+1)*seg + (k+1) % seg, (i+1)*seg + k])
        if caps: F.append(list(range(seg))[::-1]); F.append([(n-1)*seg + k for k in range(seg)])
        s.add(V, F, m, bone)
    def limb(s, a, b, prof, m, bone, seg=24, p=2.4, flat=1.0):
        """loft along a->b; prof=(t, r)"""
        a, b = Vector(a), Vector(b); d = b - a; M = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        s.loft([(t * d.length, r, r * flat, 0, 0, p) for t, r in prof], m, bone, M, seg)
    def ball(s, c, r, m, bone, sc=(1, 1, 1)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r)
        s.add([Vector(c) + Vector([q * k for q, k in zip(v.co, sc)]) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], m, bone); bm.free()
    def cyl(s, a, b, r, m, bone, seg=24, bev=.15):
        L = (Vector(b) - Vector(a)).length; e = min(r * bev, L * .3) / max(L, 1e-6); s.limb(a, b, [(0, r * (1 - bev)), (e, r), (1 - e, r), (1, r * (1 - bev))], m, bone, seg, 2.0)
    def box(s, c, sz, m, bone, bev=.01, M=None):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector([q * k for q, k in zip(v.co, sz)])
        if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=3, profile=.5, affect='EDGES')
        R = M or Matrix(); bm.verts.index_update()
        s.add([Vector(c) + R @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], m, bone); bm.free()
    def build(s, name, rig=None, angle=38):
        ob = new_mesh(name, s.v, s.f); me = ob.data
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.m); me.set_sharp_from_angle(angle=math.radians(angle)); me.update()
        if rig:
            g = {}
            for i, b in enumerate(s.b): g.setdefault(b, []).append(i)
            for b, ix in g.items(): ob.vertex_groups.new(name=b).add(ix, 1, 'REPLACE')
            md = ob.modifiers.new('arm', 'ARMATURE'); md.object = rig; ob.parent = rig
        return ob

FACE = dict(cz=1.500, hw=.128, hh=.092, y=-.1235)
def face_y(x, z, off=0):
    """front of the glass visor"""
    F = FACE; return F['y'] + .042 * (abs(x) / .15) ** 2.6 + .015 * (abs(z - F['cz']) / .11) ** 2.6 - off

def build_robot(name='HAMUDI', accent=(.95, .30, .045), shell=(.80, .775, .73), eye=(.30, .85, 1.0), hero=True, scale=1.0, eye_s=3.6):
    W = shell_material(name + 'Shell', shell); G = simple('Graphite', color=(.028, .030, .034), rough=.42, metal=.35); D = simple('JointMetal', color=(.35, .36, .38), rough=.28, metal=1)
    R = simple('Rubber', color=(.012, .012, .013), rough=.75); O = shell_material(name + 'Accent', accent, .38, 1.0); GL = simple('VisorGlass', color=(.004, .005, .007), rough=.06, coat=1, coat_r=.03, spec=.6)
    TE = emissive(name + 'Glow', eye, eye_s * .6)
    J = {'pelvis': ((0, .0, .86), (0, 0, .94)), 'spine_01': ((0, 0, .94), (0, 0, 1.02)), 'spine_02': ((0, 0, 1.02), (0, 0, 1.12)), 'spine_03': ((0, 0, 1.12), (0, 0, 1.30)),
         'neck_01': ((0, .005, 1.345), (0, 0, 1.40)), 'head': ((0, 0, 1.40), (0, 0, 1.62))}
    P = dict(pelvis='Root', spine_01='pelvis', spine_02='spine_01', spine_03='spine_02', neck_01='spine_03', head='neck_01')
    for s, q in (('l', 1), ('r', -1)):
        sh, el, wr = Vector((q * .205, 0, 1.275)), Vector((q * .36, .01, 1.055)), Vector((q * .485, -.03, .86))
        J[f'clavicle_{s}'] = ((q * .05, 0, 1.275), sh); J[f'upperarm_{s}'] = (sh, el); J[f'lowerarm_{s}'] = (el, wr); d = (wr - el).normalized()
        P[f'clavicle_{s}'] = 'spine_03'; P[f'upperarm_{s}'] = f'clavicle_{s}'; P[f'lowerarm_{s}'] = f'upperarm_{s}'; P[f'hand_{s}'] = f'lowerarm_{s}'
        J[f'hand_{s}'] = (wr, wr + d * .06)
        for fi, (nm, fy) in enumerate((('index', -.030), ('middle', -.004), ('ring', .022))):
            b0 = wr + d * .088 + Vector((0, fy, 0)); pr = f'hand_{s}'
            for k, l in enumerate((.036, .028, .024)):
                b1 = b0 + d * l; J[f'{nm}_0{k+1}_{s}'] = (b0, b1); P[f'{nm}_0{k+1}_{s}'] = pr; pr = f'{nm}_0{k+1}_{s}'; b0 = b1
        b0 = wr + d * .034 + Vector((0, -.034, 0)); pr = f'hand_{s}'; td = (d * .75 + Vector((-q * .15, -.65, 0))).normalized()
        for k, l in enumerate((.030, .028, .024)):
            b1 = b0 + td * l; J[f'thumb_0{k+1}_{s}'] = (b0, b1); P[f'thumb_0{k+1}_{s}'] = pr; pr = f'thumb_0{k+1}_{s}'; b0 = b1; td = (td + d * .25).normalized()
        hp, kn, an = Vector((q * .095, 0, .86)), Vector((q * .105, -.012, .475)), Vector((q * .108, .015, .085))
        J[f'thigh_{s}'] = (hp, kn); J[f'calf_{s}'] = (kn, an); J[f'foot_{s}'] = (an, an + Vector((0, -.12, -.06))); J[f'ball_{s}'] = (an + Vector((0, -.12, -.06)), an + Vector((0, -.18, -.06)))
        P[f'thigh_{s}'] = 'pelvis'; P[f'calf_{s}'] = f'thigh_{s}'; P[f'foot_{s}'] = f'calf_{s}'; P[f'ball_{s}'] = f'foot_{s}'
    arm = bpy.data.armatures.new(name + 'Rig'); ao = bpy.data.objects.new(name + 'Rig', arm); bpy.context.collection.objects.link(ao)
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    e = arm.edit_bones.new('Root'); e.head = (0, .05, 0); e.tail = (0, -.05, 0)
    for b, (h, t) in J.items(): e = arm.edit_bones.new(b); e.head = h; e.tail = t
    for b, p in P.items(): arm.edit_bones[b].parent = arm.edit_bones[p]
    arm.edit_bones['pelvis'].parent = arm.edit_bones['Root']; bpy.ops.object.mode_set(mode='OBJECT')
    B = Rigid()
    # pelvis + waist bellows
    B.loft([(.80, .060, .060), (.815, .105, .080), (.86, .128, .092), (.905, .120, .088), (.92, .100, .075)], W, 'pelvis', smooth=True); B.loft([(.775, .045, .045), (.80, .075, .06)], G, 'pelvis')
    for i, z in enumerate(np.linspace(.918, 1.02, 7)): B.loft([(z, .074, .058), (z + .004, .082, .066), (z + .010, .082, .066), (z + .014, .074, .058)], R, 'spine_01' if i < 4 else 'spine_02')
    # chest shell
    B.loft([(1.015, .085, .070), (1.03, .118, .092, 0, -.004), (1.08, .142, .108, 0, -.006), (1.16, .166, .120, 0, -.008), (1.235, .172, .118, 0, -.006, 2.8), (1.29, .155, .100, 0, 0, 2.7), (1.325, .115, .075, 0, .002), (1.338, .07, .055, 0, .004)], W, 'spine_03', seg=56, smooth=True)
    B.loft([(1.056, .1335, .1045, 0, -.0055), (1.0600, .1345, .1055, 0, -.0055)], G, 'spine_03', seg=48)       # panel line
    B.box((0, -.126, 1.205), (.118, .012, .066), G, 'spine_03', .005); B.box((-.030, -.1335, 1.205), (.040, .004, .040), GL, 'spine_03', .0015)
    for k in range(3): B.box((.022 + k * .015, -.133, 1.205), (.007, .004, .036 - .009 * k), TE if k == 0 else O, 'spine_03', .001)
    B.box((0, .118, 1.17), (.20, .055, .19), G, 'spine_03', .018); B.box((0, .146, 1.17), (.12, .02, .13), D, 'spine_03', .006)
    for k in range(5): B.box((0, .158, 1.125 + k * .022), (.10, .008, .008), R, 'spine_03', .002)
    # neck
    B.cyl((0, .004, 1.325), (0, .004, 1.36), .046, G, 'spine_03'); B.cyl((0, .002, 1.355), (0, 0, 1.41), .034, D, 'neck_01')
    for z in (1.366, 1.378, 1.390): B.cyl((0, 0, z), (0, 0, z + .006), .040, R, 'neck_01')
    # head
    c = FACE['cz']
    B.loft([(c-.112, .070, .060, 0, .004), (c-.104, .112, .088, 0, .002), (c-.080, .144, .108, 0, 0, 3.0), (c-.03, .160, .120, 0, 0, 3.2), (c+.03, .160, .121, 0, 0, 3.2), (c+.080, .145, .112, 0, .002, 3.0), (c+.106, .112, .090, 0, .004, 2.8), (c+.118, .070, .058, 0, .006), (c+.121, .02, .02, 0, .006)], W, 'head', seg=72, smooth=True)
    vx, vz, V, F = 40, 28, [], []
    for j in range(vz + 1):
        for i in range(vx + 1):
            u, w = i / vx * 2 - 1, j / vz * 2 - 1
            x = u * math.sqrt(max(0, 1 - w * w * .5 * abs(w))) ; z = w * math.sqrt(max(0, 1 - u * u * .5 * abs(u))); x *= .134; z = z * .088 + c - .002
            e_ = max(abs(u), abs(w)); V.append((x, face_y(x, z, .010) + (.020 if e_ > .999 else 0.004 * max(0, e_ - .85) / .15), z))
    for j in range(vz):
        for i in range(vx): a = j * (vx + 1) + i; F.append([a, a + 1, a + vx + 2, a + vx + 1])
    B.add(V, F, GL, 'head')
    for q in (1, -1):
        B.cyl((q * .150, .012, c), (q * .176, .012, c), .044, G, 'head'); B.cyl((q * .174, .012, c), (q * .181, .012, c), .034, W, 'head'); B.cyl((q * .1795, .012, c), (q * .183, .012, c), .018, TE, 'head')
    B.cyl((.166, .022, c + .03), (.170, .030, c + .155), .0045, D, 'head'); B.ball((.170, .030, c + .162), .0115, O, 'head')
    # arms
    for s, q in (('l', 1), ('r', -1)):
        sh, el = map(Vector, J[f'upperarm_{s}']); wr = Vector(J[f'lowerarm_{s}'][1]); HM = O if s == 'l' and hero else G; HS = O if s == 'l' and hero else W
        B.cyl((q * .15, 0, 1.268), (q * .19, 0, 1.275), .045, G, f'clavicle_{s}'); B.ball(sh, .062, W, f'upperarm_{s}', (1, 1, .98)); B.cyl(sh + Vector((q * .045, 0, .012)), sh + Vector((q * .066, 0, .012)), .030, G, f'upperarm_{s}')
        B.limb(sh, el, [(.12, .030), (.25, .036), (.86, .031), (1, .026)], G, f'upperarm_{s}'); B.limb(sh, el, [(.30, .038), (.34, .046), (.70, .043), (.76, .036)], W, f'upperarm_{s}')
        ax = Vector((0, .040, 0)); B.cyl(el - ax, el + ax, .034, D, f'lowerarm_{s}'); B.cyl(el - ax * 1.12, el - ax * .98, .022, HM, f'lowerarm_{s}'); B.cyl(el + ax * .98, el + ax * 1.12, .022, HM, f'lowerarm_{s}')
        B.limb(el, wr, [(.06, .030), (.16, .034), (.96, .025), (1, .022)], G, f'lowerarm_{s}'); B.limb(el, wr, [(.18, .040), (.24, .050), (.55, .047), (.80, .038), (.85, .032)], HS if s == 'l' and hero else W, f'lowerarm_{s}')
        d = (wr - el).normalized(); M = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        side = Vector((0, 1, 0)); nrm = d.cross(side).normalized(); M3 = Matrix((nrm, d.cross(nrm).normalized(), d)).transposed()
        B.ball(wr, .026, D, f'hand_{s}'); PM = Matrix.Translation(wr) @ M3.to_4x4()
        B.loft([(.012, .016, .024), (.026, .021, .036), (.075, .021, .042), (.092, .016, .040)], HM, f'hand_{s}', PM)
        for nm, n in (('index', 3), ('middle', 3), ('ring', 3), ('thumb', 3)):
            for k in range(n):
                h, t = map(Vector, J[f'{nm}_0{k+1}_{s}']); r = (.0125, .0115, .0105)[k]
                B.ball(h, r * .95, D, f'{nm}_0{k+1}_{s}'); B.limb(h, t, [(.12, r * .8), (.25, r), (.8, r * .95), (.98, r * .75)], HM if k < 2 else R, f'{nm}_0{k+1}_{s}', 14)
            B.ball(t, r * .85, R, f'{nm}_03_{s}')
        hp, kn = map(Vector, J[f'thigh_{s}']); an = Vector(J[f'calf_{s}'][1]); ax = Vector((.045, 0, 0))
        B.ball(hp, .058, G, f'thigh_{s}'); B.limb(hp, kn, [(.05, .046), (.9, .034), (1, .030)], G, f'thigh_{s}'); B.limb(hp, kn, [(.10, .058), (.18, .070), (.5, .064), (.80, .050), (.86, .042)], W, f'thigh_{s}')
        B.cyl(kn - ax, kn + ax, .042, D, f'calf_{s}'); B.cyl(kn + ax * q, kn + ax * q * 1.14, .026, O, f'calf_{s}')
        B.limb(kn, an, [(.05, .036), (.95, .026), (1, .024)], G, f'calf_{s}'); B.limb(kn, an, [(.13, .046), (.20, .058), (.42, .058), (.78, .040), (.84, .034)], W, f'calf_{s}')
        B.ball(an, .034, D, f'foot_{s}'); fx = an.x
        B.loft([(.0, .046, .112, fx, -.040, 3), (.012, .054, .122, fx, -.040, 3), (.022, .054, .122, fx, -.040, 3)], R, f'foot_{s}'); B.loft([(.022, .050, .116, fx, -.040, 3), (.045, .048, .108, fx, -.034, 3), (.066, .038, .070, fx, -.010, 2.6), (.082, .026, .040, fx, .004)], W, f'foot_{s}')
    body = B.build(name + 'Body', ao)
    out = {'rig': ao, 'body': body, 'eyes': robot_face(name, ao, eye, eye_s)}
    if hero:
        cu = bpy.data.curves.new(name + 'T', 'FONT'); cu.body = 'HAMUDI'; cu.size = .021; cu.align_x = 'CENTER'; cu.extrude = .0004
        t = bpy.data.objects.new(name + 'Label', cu); bpy.context.collection.objects.link(t); t.rotation_euler = (math.radians(90 - 8), 0, 0); t.location = (0, -.1292, 1.140); cu.materials.append(G)
        bpar(t, ao, 'spine_03')
    return out

def bpar(o, ao, bone):
    b = ao.data.bones[bone]; mw = o.matrix_basis.copy(); o.parent = ao; o.parent_type = 'BONE'; o.parent_bone = bone
    o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()

def robot_face(name, ao, col, s):
    """eyes + mouth as emissive decals hugging the visor; expressions are shape keys"""
    mat = emissive(name + 'Eye', col, s); c = FACE['cz']; n, m = 20, 14; obs = []
    def grid(fn):
        P = []
        for j in range(m + 1):
            for i in range(n + 1): x, z = fn(i / n * 2 - 1, j / m * 2 - 1); P.append((x, face_y(x, z, .0118), z))
        return P
    F = [[j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i] for j in range(m) for i in range(n)]
    def disc(u, w, a, b, p=.5): return a * u * math.sqrt(max(0, 1 - p * w * w)), b * w * math.sqrt(max(0, 1 - p * u * u))
    def mk(nme, base, keys):
        o = new_mesh(nme, grid(base), F, mat); o.shape_key_add(name='Basis'); B0 = np.array(grid(base))
        for k, fn in keys.items(): sk = o.shape_key_add(name=k); sk.value = 0; sk.slider_min = -1.5; sk.slider_max = 1.5; sk.data.foreach_set('co', np.array(grid(fn)).ravel())
        bpar(o, ao, 'head'); obs.append(o); return o
    for sd, q in (('L', 1), ('R', -1)):
        ex, ez, a, b = q * .052, c + .010, .0205, .0290
        base = lambda u, w: (ex + disc(u, w, a, b)[0], ez + disc(u, w, a, b)[1])
        def arc(u, w): return ex + a * 1.25 * u, ez - .012 + .026 * (1 - u * u) + .0065 * w * math.sqrt(max(.05, 1 - .8 * u * u))
        def blink(u, w): return ex + a * 1.12 * u, ez - .004 + .0022 * w * math.sqrt(max(.05, 1 - .8 * u * u))
        def sad(u, w): x, z = base(u, w); return x, z - max(0, w) * (.010 + .012 * (u * q + 1) / 2)
        def flat(u, w): x, z = base(u, w); return x, min(z, ez + .006)
        def angry(u, w): x, z = base(u, w); return x, z - max(0, w) * (.010 + .012 * (-u * q + 1) / 2)
        def wide(u, w): d = disc(u, w, a * 1.22, b * 1.2); return ex + d[0], ez + d[1]
        mk(f'{name}Eye{sd}', base, dict(happy=arc, blink=blink, sad=sad, flat=flat, angry=angry, wide=wide, lookx=lambda u, w: (base(u, w)[0] + .020, base(u, w)[1]), lookz=lambda u, w: (base(u, w)[0], base(u, w)[1] + .016)))
    mz = c - .046
    ln = lambda u, w: (.020 * u, mz + .0020 * w * math.sqrt(max(.05, 1 - .9 * u * u)))
    mk(f'{name}Mouth', ln, dict(smile=lambda u, w: (.027 * u, mz - .004 + .010 * u * u + .0022 * w * math.sqrt(max(.05, 1 - .9 * u * u))), open=lambda u, w: (disc(u, w, .016, .0125)[0], mz + disc(u, w, .016, .0125)[1]),
        lookx=lambda u, w: (ln(u, w)[0] + .014, ln(u, w)[1]), lookz=lambda u, w: (ln(u, w)[0], ln(u, w)[1] + .010)))
    return obs

def build_proto():
    """v0.1: cardboard, tape, one servo arm with an orange hand, tiny LCD face. Origin at base; ~0.34 m tall."""
    root = bpy.data.objects.new('Proto', None); bpy.context.collection.objects.link(root)
    def cardboard():
        if 'Cardboard' in bpy.data.materials: return bpy.data.materials['Cardboard']
        m, nt, b = nodes('Cardboard'); N = nt.nodes.new; L = nt.links.new; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (30, 30, 260); L(tc.outputs['Object'], mp.inputs[0])
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.2; n.inputs['Detail'].default_value = 5; L(mp.outputs[0], n.inputs[0]); r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.30, .175, .085, 1); r.color_ramp.elements[1].color = (.47, .30, .165, 1); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7
        L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color']); setp(b, rough=.9, spec=.15); bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .002; L(n.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); return m
    C = cardboard(); T = simple('Tape', color=(.42, .43, .45), rough=.4, metal=.3); G = simple('Graphite', color=(.028, .030, .034), rough=.42, metal=.35); O = shell_material('HAMUDIAccent', (.95, .30, .045), .38, 1.0); D = simple('JointMetal', color=(.35, .36, .38), rough=.28, metal=1)
    PCB = simple('PCB', color=(.01, .12, .06), rough=.35); SV = simple('Servo', color=(.02, .06, .30), rough=.35); K = simple('Rubber', color=(.012, .012, .013), rough=.75); Y = simple('Note', color=(.92, .74, .16), rough=.85); IN = simple('Ink', color=(.02, .03, .10), rough=.8)
    def emp(n, loc, par): e = bpy.data.objects.new(n, None); bpy.context.collection.objects.link(e); e.location = loc; e.parent = par; return e
    def part(nme, fn, par): r = Rigid(); fn(r); o = r.build(nme, None); o.parent = par; return o
    def text(b, sz, loc, par, m, rot=(90, 0, 0)):
        cu = bpy.data.curves.new('t' + b, 'FONT'); cu.body = b; cu.size = sz; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = .0003; cu.materials.append(m); o = bpy.data.objects.new('t' + b, cu); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; o.parent = par; return o
    bodyE = emp('ProtoBody', (0, 0, .0), root)
    def bd(r):
        r.box((0, 0, .125), (.17, .12, .15), C, '', .003); r.box((0, -.0605, .19), (.172, .002, .022), T, '', 0); r.box((.0855, 0, .12), (.002, .05, .14), T, '', 0)
        for q in (1, -1): r.box((q * .05, 0, .035), (.03, .03, .04), SV, '', .003); r.box((q * .05, -.018, .008), (.052, .10, .014), C, '', .002)
        r.box((-.035, -.063, .125), (.052, .006, .036), PCB, '', .001)
        for k in range(5): r.box((-.052 + k * .009, -.067, .125), (.005, .004, .012), G, '', 0)
        for k, m in enumerate((O, SV, PCB)): r.limb((-.02, -.066, .135 - k * .008), (.045, -.063, .10 + k * .012), [(0, .0014), (.5, .0014), (1, .0014)], m, '', 8)
        r.cyl((0, 0, .198), (0, 0, .222), .020, D, '')
    part('ProtoTorso', bd, bodyE)
    text('v0.1', .026, (.045, -.0618, .155), bodyE, IN, (90, 6, 0))
    head = emp('ProtoHead', (0, 0, .222), bodyE)
    def hd(r):
        r.box((0, 0, .055), (.145, .10, .105), C, '', .003); r.box((0, -.052, .058), (.108, .006, .066), G, '', .002); r.box((0, -.0552, .058), (.094, .002, .052), simple('LCD', color=(.03, .10, .13), rough=.25), '', 0)
        r.box((-.0735, 0, .06), (.002, .102, .02), T, '', 0); r.limb((.045, .01, .105), (.055, .012, .165), [(0, .0012), (1, .0012)], D, '', 8); r.ball((.055, .012, .168), .0065, O, '')
    part('ProtoHeadM', hd, head); E = emissive('ProtoLCD', (.35, .95, 1.0), 5)
    eyes = []
    for q in (1, -1):
        o = part('ProtoEye', lambda r: r.box((0, 0, 0), (.013, .0012, .020), E, '', 0), head); o.location = (q * .023, -.0568, .066); eyes.append(o)
    mth = part('ProtoMouth', lambda r: [r.box((x, 0, z), (.0055, .0012, .0055), E, '', 0) for x, z in ((-.0165, .0055), (-.011, 0), (-.0055, 0), (0, 0), (.0055, 0), (.011, 0), (.0165, .0055))], head); mth.location = (0, -.0568, .043)
    sh = emp('ProtoArm', (.090, 0, .165), bodyE)
    part('ProtoUp', lambda r: (r.box((.010, 0, 0), (.022, .026, .034), SV, '', .003), r.box((.024, 0, -.035), (.006, .018, .085), D, '', .002)), sh)
    el = emp('ProtoFore', (.030, 0, -.072), sh)
    part('ProtoFo', lambda r: (r.box((.006, 0, 0), (.018, .022, .022), SV, '', .003), r.box((.010, 0, -.035), (.006, .016, .065), D, '', .002), r.box((.010, 0, -.078), (.014, .034, .030), O, '', .005), *[r.box((.010, y, -.104), (.010, .008, .028), O, '', .003) for y in (-.012, 0, .012)], r.box((.010, -.024, -.082), (.010, .016, .009), O, '', .003)), el)
    note = emp('ProtoNote', (-.02, -.0635, .075), bodyE); 
    part('ProtoNoteM', lambda r: r.box((0, 0, 0), (.058, .0008, .050), Y, '', 0), note); text('one day.', .0135, (0, -.0007, 0), note, IN); note.rotation_euler = (math.radians(-6), math.radians(-5), 0)
    return dict(root=root, body=bodyE, head=head, arm=sh, fore=el, eyes=eyes, mouth=mth, note=note)
