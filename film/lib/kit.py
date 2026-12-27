"""geometry kit + materials shared by all sets"""
import bpy, math, random, numpy as np
from mathutils import Vector, Matrix
from human import nodes, setp, new_mesh
from robot import Rigid, simple, shell_material, emissive
V = Vector; EM = {}
def link(o): bpy.context.collection.objects.link(o); return o
def empty(n, loc=(0, 0, 0), par=None): e = link(bpy.data.objects.new(n, None)); e.location = loc; e.parent = par; return e
def part(n, fn, par=None, loc=(0, 0, 0), angle=38): r = Rigid(); fn(r); o = r.build(n, None, angle); o.parent = par; o.location = loc; return o
def text(body, size, loc, m, rot=(90, 0, 0), par=None, align='CENTER', ext=.0004):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = ext; cu.materials.append(m); o = link(bpy.data.objects.new('t', cu)); o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; o.parent = par; return o
def noise_mat(name, c0, c1, scale=2, rough=(.4, .6), bump=0, bscale=None, detail=4, metal=0, stretch=(1, 1, 1), bdist=.004, coat=0, spec=.5):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, b = nodes(name); N = nt.nodes.new; L = nt.links.new; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L(tc.outputs['Object'], mp.inputs[0])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; L(mp.outputs[0], n.inputs[0]); r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7; r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color']); mr = N('ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value, mr.inputs[4].default_value = rough; L(n.outputs[0], mr.inputs[0]); L(mr.outputs[0], b.inputs['Roughness']); setp(b, metal=metal, coat=coat, spec=spec)
    if bump:
        q = n
        if bscale: q = N('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = bscale; q.inputs['Detail'].default_value = 3; L(mp.outputs[0], q.inputs[0])
        bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = bdist; L(q.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def img_mat(name, img, s=1.0, rough=.3, emit=True):
    m, nt, b = nodes(name); t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.extension = 'EXTEND'; setp(b, color=(0, 0, 0), rough=rough); nt.links.new(t.outputs[0], b.inputs['Emission Color'] if emit else b.inputs['Base Color']); b.inputs['Emission Strength'].default_value = s if emit else 0; return m
def glass(name='Glass', tint=(.93, .97, .98), refl=1.45, flat=None):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1); gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .015
    fr = N('ShaderNodeFresnel'); fr.inputs[0].default_value = refl; lp = N('ShaderNodeLightPath'); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(fr.outputs[0], mu.inputs[0]); L(lp.outputs['Is Camera Ray'], mu.inputs[1]); mx = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial'); L(mu.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    if flat is not None: nt.links.remove(mx.inputs[0].links[0]); mx.inputs[0].default_value = flat
    return m
def holo(name, col, s, a=.35):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new; tr = N('ShaderNodeBsdfTransparent'); em = N('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = s
    lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; mr = N('ShaderNodeMapRange'); mr.inputs[3].default_value = a * .35; mr.inputs[4].default_value = min(1, a * 2.6); L(lw.outputs[1], mr.inputs[0]); mx = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial'); L(mr.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m
M = {}
def mats():
    M.clear(); S = simple
    M.update(graph=S('Graphite', color=(.028, .030, .034), rough=.42, metal=.35), steel=S('JointMetal', color=(.35, .36, .38), rough=.28, metal=1), rub=S('Rubber', color=(.012, .012, .013), rough=.75), white=shell_material('PaintWhite', (.74, .74, .72), .35, .6), orange=shell_material('HAMUDIAccent', (.95, .30, .045), .38, 1.0),
        blue=S('PaintBlue', color=(.03, .10, .22), rough=.4), yellow=S('PaintYellow', color=(.80, .50, .04), rough=.45), black=S('BlackGloss', color=(.006, .006, .007), rough=.12, coat=.6), grey=S('PaintGrey', color=(.18, .19, .20), rough=.5), alu=S('Alu', color=(.62, .63, .65), rough=.32, metal=1), copper=S('Copper', color=(.75, .33, .16), rough=.25, metal=1), pcb=S('PCB', color=(.01, .12, .06), rough=.35),
        wood=noise_mat('Oak', (.20, .105, .05), (.36, .21, .115), 3, (.38, .55), .06, None, 5, stretch=(9, 1, 9), bdist=.001), walnut=noise_mat('Walnut', (.055, .028, .015), (.12, .062, .034), 3, (.32, .5), .1, None, 6, stretch=(1, 10, 10), bdist=.002),
        conc=noise_mat('Concrete', (.23, .235, .235), (.34, .34, .335), 1.1, (.55, .8), .2, 14, 7), floor=noise_mat('PolishedConcrete', (.105, .11, .115), (.165, .168, .17), .7, (.14, .30), 0, None, 7, spec=.5), plaster=noise_mat('Plaster', (.60, .59, .57), (.68, .67, .65), 2, (.8, .9), .1, 60, 3),
        paper=S('Paper', color=(.80, .79, .75), rough=.9), leather=noise_mat('Leather', (.15, .062, .028), (.24, .105, .048), 4, (.38, .5), .35, 90, 4, bdist=.002), fabric=noise_mat('FabricGrey', (.12, .125, .135), (.17, .175, .185), 30, (.9, 1), .3, 300, 3, bdist=.002), rug=noise_mat('Rug', (.42, .38, .32), (.56, .52, .46), 40, (.95, 1), .8, 160, 3, bdist=.01), green=noise_mat('Leaf', (.018, .06, .016), (.05, .13, .03), 6, (.4, .6)), soil=S('Soil', color=(.03, .02, .012), rough=.95),
        teal=emissive('GlowTeal', (.12, .65, 1.0), 5), amber=emissive('GlowAmber', (1.0, .50, .14), 6), warm=emissive('GlowWarm', (1.0, .72, .42), 7), led=emissive('LedWhite', (.88, .95, 1.0), 9), red=emissive('GlowRed', (1, .06, .03), 5), gl=emissive('GlowGreen', (.1, 1, .35), 4), glass=glass(), skin=S('Banana', color=(.85, .60, .05), rough=.5))
    return M

# ------------------------------------------------ hero props
def firefly(name='Firefly', holo_mat=None, parts=False):
    """palm-sized light drone: glowing core inside a gimbal ring with four ducted fans"""
    root = empty(name); W, G, O, D = (holo_mat,) * 4 if holo_mat else (M['white'], M['graph'], M['orange'], M['steel']); C = holo_mat or emissive('FireflyCore', (1.0, .62, .25), 14); P = {}
    def ring(r, R, w, h, m, n=48, c=(0, 0, 0)):
        prof = [(-w, -h * .6), (-w * .6, -h), (w * .6, -h), (w, -h * .6), (w, h * .6), (w * .6, h), (-w * .6, h), (-w, h * .6)]; v, f = [], []; k = len(prof)
        for i in range(n): a = 2 * math.pi * i / n; v += [(c[0] + (R + p) * math.cos(a), c[1] + (R + p) * math.sin(a), c[2] + q) for p, q in prof]
        for i in range(n): f += [[i*k + j, i*k + (j+1) % k, ((i+1) % n)*k + (j+1) % k, ((i+1) % n)*k + j] for j in range(k)]
        r.add(v, f, m, '')
    P['core'] = part(name + 'Core', lambda r: r.ball((0, 0, 0), .017, C, ''), root)
    P['cage'] = part(name + 'Cage', lambda r: [ring(r, .024, .0016, .0035, O)] + [r.limb((.0225 * math.cos(a), .0225 * math.sin(a), 0), (0, 0, s_ * .026), [(0, .0012), (1, .0012)], D, '', 8) for a in np.linspace(0, 2 * math.pi, 6)[:-1] for s_ in (1, -1)], root)
    P['ring'] = part(name + 'Ring', lambda r: [ring(r, .040, .0022, .0050, W)] + [r.box((.040 * math.cos(a), .040 * math.sin(a), .0056), (.006, .006, .0012), G, '', .0005, Matrix.Rotation(a, 3, 'Z')) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], root)
    rot = []
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; c = (.064 * math.cos(a), .064 * math.sin(a), 0); e = empty(f'{name}Fan{i}', c, root)
        P[f'duct{i}'] = part(f'{name}Duct{i}', lambda r: (ring(r, .0205, .0014, .0075, W), ring(r, .0206, .0016, .0012, O if i == 0 else G), r.cyl((0, 0, -.005), (0, 0, .003), .005, G, ''), *[r.limb((0, 0, -.004), (.020 * math.cos(b), .020 * math.sin(b), -.004), [(0, .0009), (1, .0009)], G, '', 6) for b in (0, 2.09, 4.19)]), e)
        bl = part(f'{name}Rotor{i}', lambda r: [r.box((.0095 * math.cos(b), .0095 * math.sin(b), .004), (.018, .0042, .0006), G if not holo_mat else holo_mat, '', 0, Matrix.Rotation(b, 3, 'Z') @ Matrix.Rotation(.35, 3, 'X')) for b in np.linspace(0, 2 * math.pi, 6)[:-1]], e); rot.append(bl); P[f'rotor{i}'] = bl
    return root, rot, P

def robot_arm(name, scale=1.0, col=None):
    """6-axis industrial arm -> dict of pivots; reach ~1.9 m at scale 1"""
    c = col or M['orange']; G, D, R = M['graph'], M['steel'], M['rub']; root = empty(name); 
    part(name + 'Base', lambda r: (r.loft([(0, .30, .30, 0, 0, 5), (.03, .30, .30, 0, 0, 5), (.05, .24, .24)], G, ''), r.cyl((0, 0, .05), (0, 0, .24), .20, c, ''), *[r.cyl((.25 * x, .25 * y, .02), (.25 * x, .25 * y, .05), .018, D, '') for x in (1, -1) for y in (1, -1)]), root)
    j1 = empty(name + 'J1', (0, 0, .24), root); part(name + 'P1', lambda r: (r.cyl((0, 0, 0), (0, 0, .10), .19, G, ''), r.loft([(.08, .17, .20), (.18, .15, .21), (.34, .11, .15, 0, .03), (.40, .06, .11, 0, .04)], c, ''), r.cyl((-.17, .06, .28), (.17, .06, .28), .115, D, ''), r.cyl((-.20, .06, .28), (-.16, .06, .28), .09, G, '')), j1)
    j2 = empty(name + 'J2', (0, .06, .28), j1)
    part(name + 'P2', lambda r: (r.limb((.12, 0, 0), (.12, 0, .80), [(-.10, .05), (-.06, .11), (.1, .115), (.5, .082), (.9, .090), (1.04, .085), (1.1, .04)], c, '', 28, 2.6, .55), r.cyl((.02, 0, .8), (.20, 0, .8), .082, G, ''), r.limb((.045, .05, .1), (.045, .05, .72), [(0, .022), (1, .022)], D, '', 12), r.limb((.19, -.03, .05), (.19, -.03, .75), [(0, .016), (.5, .024), (1, .016)], R, '', 10), text and None) and None, j2)
    j3 = empty(name + 'J3', (0, 0, .80), j2)
    part(name + 'P3', lambda r: (r.ball((0, 0, 0), .10, c, '', (1, 1, 1)), r.limb((0, 0, .02), (0, 0, .62), [(0, .095), (.12, .098), (.3, .072), (.85, .055), (1, .050)], c, '', 26), r.box((0, .10, -.02), (.13, .12, .13), G, '', .02), r.limb((.0, .10, .05), (.0, .062, .55), [(0, .02), (.5, .028), (1, .014)], R, '', 10)), j3)
    j4 = empty(name + 'J4', (0, 0, .64), j3); part(name + 'P4', lambda r: (r.cyl((-.055, 0, 0), (.055, 0, 0), .048, G, ''), r.cyl((0, 0, .02), (0, 0, .11), .038, D, ''), r.cyl((0, 0, .10), (0, 0, .125), .050, G, '')), j4)
    tool = empty(name + 'Tool', (0, 0, .125), j4)
    root.scale = (scale,) * 3; return dict(root=root, j1=j1, j2=j2, j3=j3, j4=j4, tool=tool, s=scale)
def gripper(par, w=.05):
    G, D, O = M['graph'], M['steel'], M['orange']; part('GripB', lambda r: r.box((0, 0, .03), (.12, .06, .06), G, '', .008), par); f = []
    for q in (1, -1): f.append(part('GripF', lambda r: (r.box((q * .006, 0, .045), (.016, .034, .09), D, '', .004), r.box((-q * .002, 0, .088), (.010, .030, .03), O, '', .003)), par, (q * w, 0, .055)))
    return f
def arm_solve(a, tgt, down=(0, 0, -1)):
    """returns j1..j4 angles so that the tool points along world -Z at tgt (arm local frame, unscaled root yaw assumed 0)"""
    s = a['s']; R = a['root']; p = (V(tgt) - V(R.location)) / s; rz = R.rotation_euler.z; p = Matrix.Rotation(-rz, 3, 'Z') @ p
    yaw = math.atan2(p.x, -p.y); r = math.hypot(p.x, p.y); wrist = V((r + .06, p.z - .24 - .28 + a.get('tl', .125) + .0)); L1, L2 = .80, .64; d = min(wrist.length, .999 * (L1 + L2)); al = math.atan2(wrist.x, wrist.y)
    c2 = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d); a2 = al - math.acos(max(-1, min(1, c2))); c3 = (L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2); a3 = math.pi - math.acos(max(-1, min(1, c3))); return yaw, a2, a3, math.pi - (a2 + a3)
def arm_anim(st, a, path):
    """path(t)->world tool target; bakes joint rotation"""
    from anim import animate
    for k, ax, i in (('j1', 2, 0), ('j2', 0, 1), ('j3', 0, 2), ('j4', 0, 3)): animate(a[k], 'rotation_euler', ax, lambda t, i=i: arm_solve(a, path(t))[i] * (1 if i else 1), st.dur)
def printer(name, loc, obj=0, rz=0):
    r0 = empty(name, loc); r0.rotation_euler.z = rz; G, W, A = M['graph'], M['white'], M['alu']
    def fr(r):
        for x in (1, -1):
            for y in (1, -1): r.box((x * .30, y * .28, .40), (.035, .035, .80), G, '', .004)
        for z in (.02, .78): r.box((0, 0, z), (.64, .60, .04), G, '', .006)
        r.box((0, .28, .4), (.58, .01, .74), W, '', .002); r.box((.305, 0, .4), (.008, .54, .74), W, '', .002); r.box((-.305, 0, .4), (.008, .54, .74), W, '', .002); r.box((0, 0, .165), (.44, .42, .014), M['black'], '', .003); r.box((0, -.302, .035), (.20, .012, .036), M['black'], '', .002); r.box((-.05, -.3095, .035), (.06, .002, .014), M['teal'], '', 0)
        r.box((0, -.06, .755), (.50, .03, .012), M['led'], '', 0); r.cyl((0, .33, .62), (.0, .40, .62), .10, M['orange'], '')
    part(name + 'F', fr, r0); gx = part(name + 'X', lambda r: (r.box((0, 0, 0), (.56, .022, .022), A, '', .003), r.box((.27, 0, 0), (.03, .05, .05), G, '', .004), r.box((-.27, 0, 0), (.03, .05, .05), G, '', .004)), r0, (0, 0, .45)); hd = part(name + 'H', lambda r: (r.box((0, -.02, 0), (.06, .06, .08), G, '', .006), r.box((0, -.052, .01), (.04, .008, .04), M['orange'], '', .002), r.limb((0, -.02, -.04), (0, -.02, -.065), [(0, .012), (.5, .008), (1, .002)], M['copper'], '', 12)), gx)
    r0['h'] = .30; ob = None
    def model(r):
        if obj == 0: r.loft([(z, .09 + .03 * math.sin(z * 26), .09 + .03 * math.sin(z * 26), .02 * math.sin(z * 15), 0, 2.2) for z in np.linspace(0, .20, 30)], M['orange'], '')
        elif obj == 1: [r.box((.07 * math.cos(a), .07 * math.sin(a), .07), (.03, .012, .14), M['white'], '', .003, Matrix.Rotation(a, 3, 'Z')) for a in np.linspace(0, 6.28, 13)[:-1]]; r.cyl((0, 0, 0), (0, 0, .15), .055, M['white'], '')
        else: r.limb((0, 0, 0), (0, 0, .22), [(0, .06), (.2, .05), (.5, .032), (.8, .042), (1, .05)], M['blue'], '')
    part(name + 'O', model, r0, (0, 0, .172)); return dict(root=r0, gx=gx, head=hd)
def monitor(loc, w, h, img_name, rz=0, tilt=0, stand=True, s=2.2):
    r0 = empty('Mon', loc); r0.rotation_euler = (tilt, 0, rz); part('MonB', lambda r: (r.box((0, .012, 0), (w + .016, .02, h + .016), M['black'], '', .004), r.box((0, .05, -h * .5 - .08), (.05, .02, .25), M['alu'], '', .004) if stand else 0, r.box((0, .03, -h * .5 - .2), (.24, .16, .012), M['alu'], '', .004) if stand else 0), r0)
    o = screen_quad(w, h, bpy.data.images[img_name], s); o.parent = r0; return r0
def screen_quad(w, h, img, s=2.2, name='Scr'):
    me = bpy.data.meshes.new(name); me.from_pydata([(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)], [], [[0, 1, 2, 3]]); uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; o = link(bpy.data.objects.new(name, me)); me.materials.append(img_mat(name + img.name, img, s, .15)); return o
def phone(name='Phone'):
    r0 = empty(name); part(name + 'B', lambda r: (r.box((0, 0, 0), (.074, .0085, .152), M['black'], '', .0035), r.box((.0155, .0055, .048), (.036, .004, .038), M['graph'], '', .0018), *[r.cyl((.0155 + x, .007, .048 + z), (.0155 + x, .0105, .048 + z), .0068, M['black'], '', 16) for x, z in ((-.009, .009), (-.009, -.009), (.0085, 0))]), r0); return r0
def mug(m=None, name='Mug'):
    r0 = empty(name); m = m or M['white']
    def f(r):
        r.loft([(0, .030, .030), (.004, .038, .038), (.05, .041, .041), (.092, .041, .041), (.095, .0395, .0395), (.092, .0375, .0375), (.075, .037, .037)], m, '', seg=36); r.loft([(.077, .0374, .0374), (.0785, .0373, .0373)], simple('Coffee', color=(.035, .014, .006), rough=.08), '', seg=36)
        pts = [(.040 + .030 * math.sin(a), 0, .048 + .028 * math.cos(a)) for a in np.linspace(.15, math.pi - .15, 12)]; [r.limb(p, q, [(0, .0052), (1, .0052)], m, '', 10) for p, q in zip(pts, pts[1:])]
    part(name + 'B', f, r0); return r0
def controller(c, name='Pad'):
    r0 = empty(name); part(name + 'B', lambda r: (r.loft([(-.012, .055, .028, 0, 0, 3), (0, .068, .036, 0, 0, 3), (.012, .060, .032, 0, 0, 3)], c, ''), *[r.limb((q * .050, .010, 0), (q * .066, .062, -.012), [(0, .020), (.5, .019), (.9, .015), (1, .008)], c, '') for q in (1, -1)], *[r.cyl((q * .026, .008, .012), (q * .026, .008, .022), .009, M['rub'], '') for q in (1, -1)], *[r.cyl((.042 + .008 * math.cos(a), -.010 + .008 * math.sin(a), .010), (.042 + .008 * math.cos(a), -.010 + .008 * math.sin(a), .0155), .004, m, '', 12) for a, m in ((0, M['red']), (1.57, M['gl']), (3.14, M['teal']), (4.71, M['amber']))], r.box((0, -.004, .0125), (.022, .010, .003), M['teal'], '', .001)), r0); return r0
def plant(loc, h=1.2, n=26, seed=1):
    rnd = random.Random(seed); r0 = empty('Plant', loc); part('Pot', lambda r: (r.loft([(0, .13, .13), (.02, .15, .15), (.30, .19, .19), (.32, .19, .19), (.32, .17, .17), (.27, .165, .165)], M['white'], ''), r.loft([(.26, .168, .168), (.27, .16, .16)], M['soil'], '')), r0)
    v, f = [], []
    for i in range(n):
        a = i * 2.399 + rnd.random() * .4; L = h * (.45 + .55 * rnd.random()); up = .55 + .6 * rnd.random(); w = .05 + .05 * rnd.random(); d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0)); b = len(v); N = 9
        for k in range(N + 1):
            t = k / N; p = d * L * (.10 + .62 * t ** 1.3) / 1.2 + V((0, 0, .28 + L * (up * t - .62 * t ** 2.6))); ww = w * (0.10 if t < .30 else math.sin(math.pi * min(1, (t - .28) / .72) ** .8)) + .003
            v += [p - s * ww, p + V((0, 0, -.18 * ww)), p + s * ww]
        for k in range(N): q = b + 3 * k; f += [[q, q+1, q+4, q+3], [q+1, q+2, q+5, q+4]]
    o = new_mesh('Leaves', v, f, M['green']); o.parent = r0; return r0
def books(loc, w, h, d, rz=0, seed=0):
    rnd = random.Random(seed); cols = [(.25, .05, .04), (.05, .12, .20), (.55, .50, .42), (.08, .16, .11), (.45, .28, .08), (.03, .03, .035), (.60, .58, .55)]
    def f(r):
        x = -w / 2
        while x < w / 2 - .02:
            t = .015 + rnd.random() * .035; hh = h * (.65 + .32 * rnd.random()); c = rnd.choice(cols); r.box((x + t / 2, 0, hh / 2), (t * .94, d * (.75 + .2 * rnd.random()), hh), simple('Bk%s' % (c,), color=c, rough=.7), '', .001); x += t
            if rnd.random() < .10: x += .05
    o = part('Books', f, None, loc); o.rotation_euler.z = rz; return o
