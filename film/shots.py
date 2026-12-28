import bpy
"""AN ORDINARY TUESDAY: 30 segments x 10 s. usage: shots.py <id> [still f,f,f | seq]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/lib')
from looks import *; import looks, kit, json
VO = ASSETS + '/vo/'; S = {}; vo = lambda k: VO + k + '.wav'
def shot(id, dur, step=2, **k):
    def d(f): S[id] = dict(fn=f, dur=dur, step=step, **k); return f
    return d
def carry(st, o, act, side, off=(.085, .05, 0), rotf=(0, 0, 0), t0=None, t1=None, before=None, after=None):
    """prop follows the baked hand. off = (along fingers, out of palm, lateral)"""
    d, n, x = act.hf[side]; pal = d * off[0] + n * off[1] + x * off[2]; W = act.world['hand_' + side]
    def loc(t):
        i = min(len(W) - 1, int(round(t * FPS))); p, G = W[i]; h = p + G @ pal
        if t0 is not None and t < t0: return tuple(before)
        if t1 is not None and t > t1: k = ease((t - t1) / .5); return tuple(V(h).lerp(V(after), 1)) if after is not None else tuple(h)
        return tuple(h)
    animate(o, 'location', None, loc, st.dur)
    if callable(rotf): animate(o, 'rotation_euler', None, lambda t: tuple(math.radians(a) for a in rotf(t)), st.dur)
    else: o.rotation_euler = [math.radians(a) for a in rotf]
def mk(st, fn, *a, **k):
    kit.mats(); return fn(*a, **k)
def ff_anim(st, root, rot, path, tiltf=None, spin=46):
    animate(root, 'location', None, lambda t: tuple(path(t)), st.dur)
    def r(t): v = (V(path(t + .06)) - V(path(t - .06))) / .12; e = tiltf(t) if tiltf else (0, 0, 0); return (-v.y * .35 + e[0], v.x * .35 + e[1], .5 * t + e[2])
    animate(root, 'rotation_euler', None, r, st.dur)
    for i, b in enumerate(rot): animate(b, 'rotation_euler', 2, lambda t: (1 if i % 2 else -1) * spin * t, st.dur)
def follow_light(st, path, e, col=(1, .62, .28), r=.02, dz=-.03):
    l = st.point((0, 0, 0), e, col, r); animate(l, 'location', None, lambda t: tuple(V(path(t)) + V((0, 0, dz))), st.dur); return l
def sparks(st, src, t0, t1, n=90, seed=1, floor=.76):
    kit.mats(); m = emissive_('Spark', (1, .55, .16), 60); rnd = random.Random(seed)
    for i in range(n):
        o = bpy.data.objects.new('sp', spmesh(m)); st.sc.collection.objects.link(o); tb = rnd.uniform(t0, t1); v = V((rnd.gauss(0, 1.1), rnd.gauss(0, 1.1), rnd.uniform(.2, 2.6))); life = rnd.uniform(.25, .6)
        def loc(t, tb=tb, v=v, life=life):
            a = t - tb
            if a < 0 or a > life: return (0, 0, -30)
            p = V(src(tb)) + v * a + V((0, 0, -4.9 * a * a)); p.z = max(p.z, floor); return tuple(p)
        animate(o, 'location', None, loc, st.dur); 
def emissive_(n, c, s): return robot.emissive(n, c, s)
def spmesh(m):
    if 'spk' in bpy.data.meshes: return bpy.data.meshes['spk']
    me = bpy.data.meshes.new('spk'); r = .0035; me.from_pydata([(r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)], [], [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]); me.materials.append(m); return me
def proto_at(st, loc, rz=0):
    p = st.cast('Proto'); r = p['Proto']; r.location = loc; r.rotation_euler.z = math.radians(rz); return p
def proto_face(p, on, dur):
    for o in p['eyes'] + [p['ProtoMouth']]: o.scale = (1, 1, 1); animate(o, 'scale', None, lambda t, o=o: ((lambda k: (max(.02, k[0]), 1, max(.02, k[1])))(on(t))), dur)
def ambience(st, a, b): st.amb = (a, b)
DN, UP = (0, 0, -1), (0, 0, 1)
# ------------------------------------------------------------------------------ 2026
def selfie_pose(m, x, y, t0, t1, z=1.42, fwd=1, off=0):
    """raise the phone like in the original mirror photo"""
    m.hands('r', [(t0, None), (t1, (x + .085, y + .40, z), (-1, .05, .22), (0, -1, -.1))], curl=[(t0, .3), (t1, .38)], pole=(-.35, .5, -1))
@shot('01', 10, 1)
def s01(st):
    looks.room26(st); m = st.cast('Young'); x, y = -.34, -1.02
    m.set(pos=(x, y, 0), yaw=180, lean=2, look=[(0, (.5, -.3, .9)), (1.2, (.5, -.3, .9)), (2.2, (x, 1.0, 1.52))], shrugl=.0, crouch=.015, nod=[(6.5, 0), (8, 3), (9.5, 0)]); selfie_pose(m, x, y, .6, 2.3); m.expr(browIn=.25, frown=.10); p = proto_at(st, (.93, -.36, .757), 12)
    st.bake(); ph = mk(st, kit.phone); d, n, X = m.hf['r']; W = m.world['hand_r']
    def pl(t): p_, G = W[min(len(W) - 1, int(round(t * 24)))]; k = ease((t - .6) / 1.7); return tuple(p_ + G @ (d * .09 + n * .030) + V((0, 0, .035 * k)))
    animate(ph, 'location', None, pl, 10); animate(ph, 'rotation_euler', None, lambda t: ((lambda k: (math.radians(-80 * (1 - k) - 4), 0, math.radians(3)))(ease((t - .6) / 1.7))), 10)
    l = st.area((x, y + .34, 1.47), (x, y, 1.55),   .38, .12, (.65, .8, 1)); st.cam([(0, (.30, -2.38, 1.60), (.02, 0, 1.40), 33), (10, (.17, -2.05, 1.58), (-.10, 0, 1.44), 37)], fstop=2.2, focus=[(0, (x, 1.0, 1.55))]); st.expo = .35
@shot('02', 10, 1)
def s02(st):
    looks.room26(st); piv = bpy.data.objects.new('Piv', None); st.sc.collection.objects.link(piv); bx, by, bz = .90, -.40, .757; piv.location = (bx + .085, by, bz)
    p = proto_at(st, (-.085, 0, 0), 0); p['Proto'].parent = piv; piv.rotation_euler.z = math.radians(-6)
    def fall(t):
        wb = 3 * math.sin((t - 3.6) * 9) * ease((t - 3.4) / .5) * (1 - ease((t - 4.55) / .35)) if t > 3.4 else 0
        if t < 4.7: return wb
        if t < 6.85: a = (t - 4.7); q = min(90, wb + 191 * a ** 2.3); b = a - .72; return q if b < 0 else 90 - 9 * abs(math.sin(b * 14)) * math.exp(-b * 7)
        return 90 * (1 - ease((t - 6.85) / 1.2)) + (2.2 * math.sin((t - 8.05) * 14) * math.exp(-(t - 8.05) * 5) if t > 8.05 else 0)
    animate(piv, 'rotation_euler', 1, lambda t: math.radians(fall(t)), 10)
    arm = Track([(2.6, 0), (3.4, 132), (4.7, 132), (5.25, 8), (8.45, 8), (8.95, 132)]); wv = lambda t: 26 * math.sin(t * 13) * (ease((t - 3.2) / .3) * (1 - ease((t - 4.8) / .3)) + ease((t - 8.75) / .3))
    animate(p['ProtoArm'], 'rotation_euler', 1, lambda t: -math.radians(arm(t)), 10); animate(p['ProtoFore'], 'rotation_euler', 1, lambda t: -math.radians(12 + .12 * arm(t) + wv(t)), 10)
    proto_face(p, lambda t: ((1, 0) if t < 1.9 else (1, 1) if t < 5.35 else (1, .12) if t < 7.7 else (1, 1)), 10); animate(p['ProtoHead'], 'rotation_euler', 1, lambda t: math.radians(0 if t < 2 else 7 * math.sin(t * 1.4)), 10)
    m = st.cast('Young'); m.set(pos=(1.42, -.92, 0), yaw=203, lean=[(5.4, 6), (6.4, 30), (6.9, 30), (8.0, 14), (8.5, 14), (9.3, 4)], crouch=[(5.4, .02), (6.4, .16), (6.9, .16), (8.0, .04)], look=(bx, by, .95))
    def grip(t, up=0.):          # palm on top of the head, fingers over its back edge, thumb on the side: turns with the robot
        a = math.radians(fall(t)); u = V((math.sin(a), 0, math.cos(a))); ex = V((math.cos(a), 0, -math.sin(a))); d = (V((0, 1, 0)) - u * .30).normalized(); top = V((bx + .085, by, bz)) - ex * (.085 + .022) + u * .386; return tuple(top + u * (.036 + up) - d * .058 + V((0, -.004, 0))), tuple(d), tuple(-u - V((0, .30, 0)))
    ks = [(5.5, (1.55, -.75, 1.25), (-.3, .8, -.3), (-.6, 0, -1)), (6.35, *grip(6.4, .06))] + [(t, *grip(t + .055)) for t in np.arange(6.6, 8.31, .1)] + [(8.6, *grip(8.6, .10)), (9.0, (1.10, -.62, 1.42), (-.1, .9, .1), (-.1, .1, -1)), (9.4, (1.5, -.8, 1.45), (-.3, .8, -.2), (-.4, 0, -1))]
    st.norim = True; dim = Track([(5.4, 1), (6.2, .18), (8.4, .18), (9.4, 1)]); animate(st.mon.data, 'energy', 0, lambda t: 3.2 * dim(t), 10); m.hands('l', ks, curl=[(5.7, .12), (6.35, .20), (6.62, .40), (8.28, .40), (8.55, .14)], pole=(.6, .4, .2)); st.bake(); st.cam([(0, (.58, -1.52, 1.04), (.95, -.38, .935), 47), (10, (.64, -1.38, 1.01), (.96, -.38, .935), 48)], fstop=2.0, focus=[(0, (.9, -.46, .92))]); st.expo = .35
# ------------------------------------------------------------------------------ dawn
@shot('03a', 4.5, 1)
def s03a(st): looks.ext(st, 'dawn'); st.cam([(0, (6, 58, -39), (110, 190, -30), 24), (4.5, (24, 82, -33), (134, 214, -14), 24)], fstop=0, shake=.6)
@shot('03b', 5.5, 1)
def s03b(st): looks.ext(st, 'dawn'); st.cam([(0, (64, 86, 26), (4, 0, -8), 30), (5.5, (30, 46, 13), (-1, -2, 0), 32)], fstop=0, shake=.5)
@shot('04a', 5.5, 1)
def s04a(st):
    looks.lounge(st, 'dawn'); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-1.0, 3.0, 0), yaw=[(3.2, 180), (4.6, 100)], look=[(0, (1, 60, 3)), (3.0, (1, 60, 3)), (3.8, (.6, 2.5, 1.5))], twist=[(3, 0), (3.6, -14), (4.6, 0)]); m.hands('l', [(0, (-1.10, 3.05, 1.10), (.2, .1, 1), (.2, -1, 0))], curl=.4) if 0 else None
    h.walk([(3.1, .55), (1.4, 2.3), (.25, 2.75)], 0, 3.4, .52); h.set(look=(-1.0, 3.0, 1.55), yaw=[(3.0, 0), (3.6, 0)]); h.hands('r', [(0, (0, 0, 0), (0, 0, 0), (0, 0, 0))]); h.expr(smile=.9, happy=[(3.6, 0), (4.0, 1), (5, 1)]); h.say(vo('h1'), 2.7)
    st.h = h; tray(st, h, 'r'); st.bake(); g = mk(st, kit.mug, None, 'Mug'); carry(st, g, h, 'r', (.085, .052, 0)); st.cam([(0, (2.1, -1.7, 1.45), (-.5, 3, 1.15), 27), (5.5, (1.45, -1.0, 1.5), (-.45, 3, 1.25), 30)], fstop=2.8, focus=[(0, (-.6, 2.9, 1.4))])
def tray(st, h, side, fwd=.36, z=1.08, lat=.12):
    """hand carried in front of a walking body"""
    s_ = h.steps; ks = []
    for i in range(int(st.dur * 8) + 1):
        t = i / 8; u = max(0, min(1, (t - s_['t0']) / (s_['t1'] - s_['t0']))); d = s_['L'] * u; p = s_['at'](d); v = s_['dirn'](d); f = V((v[0], v[1], 0)); r = V((-f.y, f.x, 0)) * -1; sg = 1 if side == 'l' else -1
        ks.append((t, tuple(V((p[0], p[1], z + .008 * math.sin(t * 9))) + f * fwd + r * (-sg) * lat * 1), tuple((f * .9 + r * (sg) * .35)[:]), tuple((r * sg * 1.0)[:])))
    h.hands(side, ks, curl=.62)
def handover(m, h, t): pass
@shot('04b', 4.5, 1)
def s04b(st):
    looks.lounge(st, 'dawn'); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.80, 2.9, 0), yaw=96, look=[(0, (.45, 2.75, 1.10)), (1.4, (.25, 2.75, 1.52))], tilt=[(1, 0), (2, -5)], twist=0); h.set(pos=(.32, 2.80, 0), yaw=-88, look=(-.8, 2.9, 1.63), tilt=[(0, 0), (2, 7), (4, 4)], nod=[(2.8, 0), (3.2, 7), (3.6, 0), (3.9, 5), (4.3, 0)])
    h.hands('r', [(0, (-.03, 2.98, 1.14), (-1, .0, 0), (0, -1, .1))], curl=.55); h.expr(smile=1, happy=[(2.6, 0), (3, 1)]); m.expr(smile=[(1.0, .1), (2.2, .75)], browUp=[(.6, 0), (1.2, .9), (3, .3)]); m.say(vo('m1'), .9)
    m.hands('l', [(1.8, None), (3.6, (-.24, 3.02, 1.12), (.9, -.25, .05), (-.1, -.9, .15))], curl=[(2, .2), (3.8, .42)]); st.bake(); g = mk(st, kit.mug, None, 'Mug'); carry(st, g, h, 'r', (.085, .052, 0))
    st.area((-1.6, .6, 2.4), (-.4, 2.8, 1.4), 38, 1.4, (1, .85, .7)); st.cam([(0, (-.55, .72, 1.52), (-.28, 2.9, 1.37), 42), (4.5, (-.42, .84, 1.52), (-.28, 2.9, 1.39), 44)], fstop=2.2, focus=[(0, (-.6, 2.85, 1.5))])
def mouth_at(m, t):
    """mouth position + face axes of the baked human at time t"""
    W = m.world['head']; p, G = W[min(len(W) - 1, int(round(t * FPS)))]; q = V((0, human.MOUTH_REST[1], human.MOUTH_REST[2])) - m.H['head']; return p + G @ q, G @ V((0, -1, 0)), G @ V((0, 0, 1))
@shot('05a', 6, 1)
def s05a(st):
    looks.lounge(st, 'dawn'); m = st.cast('Man'); up_ = (.55, 1.80, 1.60); m.set(pos=(-.80, 2.9, 0), yaw=56, look=[(0, (.0, 2.1, 1.35)), (.5, up_), (2.95, up_), (3.30, (-.42, 2.52, 1.18)), (3.62, (-.42, 2.52, 1.18)), (4.10, (.62, 2.02, 1.50))], nod=[(.5, 0), (1.05, -7), (1.55, -7), (1.95, 0)], tilt=[(3.7, 0), (4.1, 5)])
    m.expr(browDn=[(2.25, 0), (2.6, .55), (3.6, .55), (4.0, 0)], browUpR=[(3.7, 0), (4.05, .75)], frown=[(2.3, 0), (2.65, .28), (3.8, .2), (4.9, .1), (5.4, 0)], press=[(2.3, 0), (2.6, .35), (3.5, .3), (3.8, 0)], smile=[(5.62, 0), (6.0, .4)], pucker=[(.65, 0), (.95, .45), (1.55, .45), (1.85, 0)], part=[(.7, 0), (.95, .25), (1.5, .25), (1.8, 0)]); m.blinks = [.35, 3.05, 5.2]; m.say(vo('m2'), 4.08)
    st.bake(); th = Track([(.55, 0), (1.05, 30), (1.5, 34), (1.95, 3)]); near = Track([(0, 0), (.95, 1), (1.6, 1), (2.15, .30), (3.0, .22), (3.5, .30), (4.4, .05), (6, 0)]); f0 = V((math.sin(math.radians(56)), -math.cos(math.radians(56)), 0)); rt = V((f0.y, -f0.x, 0)); rest = V((-.80, 2.9, 1.255)) + f0 * .30 + rt * .05; U = V((0, 0, 1)); pose = []
    for i in range(int(6 * FPS) + 1):
        t = i / FPS; lip, F, _ = mouth_at(m, t); F = (F * V((1, 1, 0))).normalized(); a = math.radians(th(t)); A = U * math.cos(a) - F * math.sin(a); P = F * math.cos(a) + U * math.sin(a); B = lip + F * .006 - U * .004 - A * .0945 + P * .040; k = near(t); pose.append((rest.lerp(B, k), A, P, F))
    def wrist(t): B, A, P, F = pose[min(len(pose) - 1, int(round(t * FPS)))]; r_ = V((F.y, -F.x, 0)); d = (-r_ * .60 + P * .22 + A * .70).normalized(); n = (-P * .85 - r_ * .50); n = (n - d * n.dot(d)).normalized(); return tuple(B + A * .027 - n * .058 - d * .080), tuple(d), tuple(n)
    m.hands('r', [(t, *wrist(t + .05)) for t in np.arange(0, 6.01, .125)], curl=.50, pole=(-.75, .15, -1)); st.bake(); g = mk(st, kit.mug, None, 'Mug'); g.rotation_mode = 'QUATERNION'
    W = m.world['hand_r']; d_, n_, _ = m.hf['r']
    def gp(t): i = min(len(pose) - 1, int(round(t * FPS))); p, G = W[i]; return tuple(p + G @ d_ * .080 + G @ n_ * .058 - pose[i][1] * .027)
    def gq(t): B, A, P, F = pose[min(len(pose) - 1, int(round(t * FPS)))]; r_ = V((F.y, -F.x, 0)); x = (-r_ * .80 - P * .60).normalized(); x = (x - A * x.dot(A)).normalized(); y = A.cross(x); return tuple(Matrix((x, y, A)).transposed().to_quaternion())
    animate(g, 'location', None, gp, 6); animate(g, 'rotation_quaternion', None, gq, 6); st.area((.6, .9, 2.0), (-.7, 2.8, 1.55), 24, .9, (1, .86, .72)); st.area((-1.7, 4.3, 2.3), (-.8, 2.9, 1.6), 26, .9, (1, .72, .55)); st.cam([(0, (.36, 1.62, 1.58), (-.64, 2.84, 1.51), 55), (6, (.28, 1.70, 1.58), (-.66, 2.84, 1.54), 60)], fstop=2.2, focus=[(0, (-.71, 2.80, 1.60))]); st.expo = .15
@shot('05b', 4, 1)
def s05b(st):
    looks.lounge(st, 'dawn'); h = st.cast('HAMUDI'); m = st.cast('Man'); m.set(pos=(-.95, 2.75, 0), yaw=95, look=(.4, 2.8, 1.5)); h.set(pos=(.32, 2.80, 0), yaw=-62, look=(-.8, 2.55, 1.60), tilt=[(.2, 0), (.8, 9), (2.0, 9), (2.8, -7)], nod=[(2.9, 0), (3.2, 5), (3.6, 0)], shrugl=[(1.6, 0), (2.1, 1), (2.8, 0)], shrugr=[(1.6, 0), (2.1, 1), (2.8, 0)])
    h.hands('l', [(1.3, None), (2.0, (.42, 2.35, 1.10), (-.5, -.5, .2), (0, 0, 1)), (3.0, (.42, 2.35, 1.10), (-.5, -.5, .2), (0, 0, 1)), (3.7, None)], curl=.12); h.hands('r', [(1.3, None), (2.0, (-.02, 2.98, 1.10), (-.8, 0, .2), (0, 0, 1)), (3.0, (-.02, 2.98, 1.10), (-.8, 0, .2), (0, 0, 1)), (3.7, None)], curl=.12)
    h.expr(smile=1, happy=[(2.9, 0), (3.2, 1)]); h.say(vo('h2'), .35); st.bake(); st.area((-.8, .9, 2.3), (.3, 2.8, 1.4), 30, 1.2, (1, .86, .72)); st.cam([(0, (-.72, 1.55, 1.52), (.30, 2.80, 1.40), 50), (4, (-.66, 1.62, 1.52), (.30, 2.80, 1.42), 53)], fstop=2.0, focus=[(0, (.28, 2.70, 1.5))])
# ------------------------------------------------------------------------------ lab, morning
def units(st, n, place):
    U = []
    for i in range(n): u = st.cast('Unit', seed=40 + i); place(i, u); U.append(u)
    return U
def lab_arms(st, seeds=(0, 1, 2), weld=None):
    R = {}
    for i in seeds:
        a = {k: bpy.data.objects[f'Arm{i}{q}'] for k, q in (('root', ''), ('j1', 'J1'), ('j2', 'J2'), ('j3', 'J3'), ('j4', 'J4'), ('tool', 'Tool'))}; a['s'] = 1.12; a['tl'] = .125 + .16; y = a['root'].location.y; ph = i * 1.3
        def path(t, y=y, ph=ph):
            u = ((t + ph) % 5) / 5; A, B = V((-7.4, y - .5, .98)), V((-4.45, y + .55, .72)); k = ease(u / .38) if u < .5 else 1 - ease((u - .5) / .38); p = A.lerp(B, k); p.z += .55 * math.sin(math.pi * k); return p
        if weld and i == weld: path = lambda t, y=y: V((-7.35, y + .30 * math.sin(t * .9), .93 + .01 * math.sin(t * 7)))
        kit.mats(); kit.gripper(a['tool']); kit.arm_anim(st, a, path); R[i] = path
    return R
def corridor(st):
    M = kit.mats(); kit.part('Corr', lambda r: (r.box((0, -20.6, -.05), (4.4, 7, .1), M['floor'], '', 0), r.box((-2.2, -20.6, 1.8), (.1, 7, 3.6), M['conc'], '', 0), r.box((2.2, -20.6, 1.8), (.1, 7, 3.6), M['conc'], '', 0), r.box((0, -20.6, 3.65), (4.4, 7, .1), M['graph'], '', 0), r.box((0, -24.1, 1.8), (4.4, .1, 3.6), M['graph'], '', 0), *[r.box((s * 2.13, -20.6, .12), (.02, 6.8, .03), M['warm'], '', 0) for s in (1, -1)])); a = st.area((0, -20.4, 3.55), (0, -20.4, 0), 20, 1.2, (1, .8, .58), sy=4); a.visible_glossy = False
@shot('06', 10, 1)
def s06(st):
    lev = lambda i, t: .015 + .985 * ease((t - 1.9 - i * .42) / .35) * (1 - .35 * math.exp(-((t - 2.25 - i * .42) / .06) ** 2)); looks.lab(st, 'dawn', level=lev); corridor(st); lab_arms(st)
    for s_, n in ((-1, 'DoorL'), (1, 'DoorR')): o = bpy.data.objects[n]; x0 = o.location.x; animate(o, 'location', 0, lambda t, s_=s_, x0=x0: x0 + s_ * 1.86 * ease((t - .5) / 1.8), 10)
    m = st.cast('Man'); h = st.cast('HAMUDI'); m.walk([(-.55, -19.3), (-.60, -10.6)], 1.7, 9.8, .66); h.walk([(.62, -19.45), (.70, -10.9)], 1.8, 9.9, .56); m.set(look=[(0, (0, -10, 1.8)), (5.0, (0, 0, 3)), (6, (-5, -5, 2.4)), (8, (.6, -9, 1.5))]); h.set(look=[(0, (0, -10, 1.6)), (6, (4, 0, 1.6))]); h.hands('l', [(6.0, None), (6.7, (1.15, -13.1, 1.68), (.1, .2, 1), (0, 1, 0)), (7.3, (1.05, -12.6, 1.72), (-.2, .2, 1), (0, 1, 0)), (7.9, (1.2, -12.1, 1.68), (.3, .2, 1), (0, 1, 0)), (8.6, None)], curl=.08)
    h.say(vo('h3'), 6.4); st.bake(); st.cam([(0, (.05, -23.0, 1.50), (0, -10, 1.70), 28), (2.6, (.05, -22.7, 1.52), (0, -10, 1.70), 27), (7.0, (.1, -18.6, 1.9), (0, -7, 1.75), 24), (10, (.5, -15.9, 2.9), (-.1, -5, 1.5), 22)], fstop=0, shake=.4); st.expo = .55
@shot('07a', 5, 1)
def s07a(st):
    looks.lab(st, 'dawn'); R = lab_arms(st, weld=1); M = kit.mats(); 
    for k in range(9): o = kit.part('Pt', lambda r: (r.box((0, 0, .10), (.34, .42, .14), M[['blue', 'white', 'orange'][k % 3]], '', .02), r.cyl((0, 0, .17), (0, 0, .22), .09, M['steel'], '')), None, (-7.4, 0, .75)); animate(o, 'location', 1, lambda t, k=k: -13.4 + (k * 1.45 + .32 * t) % 13, 5)
    sparks(st, R[1], .1, 4.9, 150, 3, .8); l = st.point((-7.3, -7, 1.05), 60, (.75, .85, 1), .03); animate(l.data, 'energy', 0, lambda t: 25 + 60 * abs(math.sin(t * 61) * math.sin(t * 37)), 5); u = units(st, 1, lambda i, u: u.walk([(-2.6, -13.5), (-2.6, -7.5)], 0, 5, .55)); crate(st, u[0]); st.cam([(0, (.9, -12.6, 1.35), (-7, -9.2, 1.35), 30), (5, (.4, -8.4, 1.45), (-7.2, -5.6, 1.4), 30)], fstop=2.8, focus=[(0, (-5.6, -7, 1.4))])
def crate(st, u):
    s_ = u.steps; M = kit.mats()
    for sd, sg in (('l', 1), ('r', -1)):
        ks = []
        for i in range(int(st.dur * 6) + 1): t = i / 6; uu = min(1, max(0, (t - s_['t0']) / (s_['t1'] - s_['t0']))); p = s_['at'](uu * s_['L']); v = s_['dirn'](uu * s_['L']); f = V((v[0], v[1], 0)); r = V((-f.y, f.x, 0)); ks.append((t, tuple(V((p[0], p[1], .98)) + f * .28 + r * sg * .205), tuple(f), tuple(-r * sg)))
        u.hands(sd, ks, curl=.12)
    st.bake(); o = kit.part('Crate', lambda r: (r.box((0, 0, 0), (.36, .32, .26), M['blue'], '', .02), r.box((0, 0, .11), (.38, .34, .03), M['graph'], '', .006)), None); W, X = u.world['hand_l'], u.world['hand_r']
    animate(o, 'location', None, lambda t: tuple((W[int(round(t * 24))][0] + X[int(round(t * 24))][0]) / 2 + V((math.sin(u.rig.rotation_euler.z), 0, 0)) * 0 + (W[int(round(t * 24))][1] @ u.hf['l'][0]) * .10), st.dur); 
    def rz(t): d = s_['dirn'](min(1, max(0, (t - s_['t0']) / (s_['t1'] - s_['t0']))) * s_['L']); return math.atan2(d[0], -d[1])
    animate(o, 'rotation_euler', 2, rz, st.dur); st.expo = .65
@shot('07b', 5, 1)
def s07b(st):
    looks.lab(st, 'dawn'); lab_arms(st); pr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); m.walk([(.35, -13.0), (.35, -6.8)], 0, 5, .66); h.walk([(1.12, -12.7), (1.12, -6.5)], 0, 5, .56); Y = lambda t: -12.7 + 1.24 * t; far = lambda t: (1.12 + 1.5, Y(t) + 2.6, 1.30)
    m.set(look=[(0, (1.0, -11.6, 1.5)), (1.6, (1.0, -9.6, 1.5)), (2.4, (3.2, -6.6, 1.2)), (3.5, (3.2, -5.4, 1.2)), (4.1, (1.05, -6.6, 1.5)), (5, (1.05, -5.4, 1.5))]); h.set(look=[(0, (.35, -12.6, 1.62)), (1.5, (.35, -9.9, 1.62)), (2.2, far(2.2)), (3.6, far(3.6)), (4.2, (.35, -6.6, 1.62)), (5, (.35, -5.5, 1.62))])
    h.hands('r', [(1.2, None)] + [(t, (1.66, Y(t) + .26, 1.18 + .02 * math.sin(t * 4)), (.80, .55, .20), (0, 0, -1)) for t in np.arange(2.1, 3.95, .1)] + [(4.8, None)], curl=[(1.2, .28), (2.0, .08), (3.8, .08), (4.6, .28)]); h.set(twist=[(1.3, 0), (2.2, -12), (3.8, -12), (4.7, 0)])
    m.expr(smile=[(0, .3), (2, .4), (3.0, .9)], browUp=[(1.9, 0), (2.5, .7), (3.4, .1)]); h.expr(smile=1, happy=[(4.0, 0), (4.3, 1), (5, 1)]); st.bake()
    for yy in (-11.4, -8.2): st.area((2.6, yy, 3.0), (.7, yy + .4, 1.2), 62, .7, (1, .78, .56))
    st.area((-2.6, -5.0, 2.6), (.6, -8, 1.2), 26, 1.4, (.62, .78, 1))
    q7 = lambda t: ease(t / 3.2); st.cam([(t, (-1.12 + .14 * q7(t), Y(t) + 2.66, 1.46), (.92 + .28 * q7(t), Y(t) + .02, 1.31), 39) for t in np.arange(0, 5.01, 1 / 24)], fstop=2.4, focus=lambda t: (.6, -13 + 1.24 * t, 1.45))
def pr(st):
    for i in range(7):
        gx, hd = bpy.data.objects.get(f'Pr{i}X'), bpy.data.objects.get(f'Pr{i}H')
        if gx: animate(hd, 'location', 0, lambda t, i=i: .13 * math.sin(t * 4.1 + i), st.dur); animate(gx, 'location', 1, lambda t, i=i: .12 * math.sin(t * 1.3 + i * 2), st.dur); gx.location.z = .44; st.expo = .65
@shot('08a', 3.5, 1)
def s08a(st):
    looks.lab(st, 'dawn'); M = kit.mats(); p = kit.printer('PX', (3.0, -8, .9), 9, 0); bpy.data.objects.remove(bpy.data.objects['PXO']); c = V((3.0, -8, 1.072)); 
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; cc = c + V((.078 * math.cos(a), .078 * math.sin(a), 0)); kit.part('Lay', lambda r: [r.loft([(j * .0032, .030, .030), (j * .0032 + .0015, .0312, .0312), (j * .0032 + .0030, .030, .030)], M['white'], '', M=Matrix.Translation(cc), seg=36, caps=(j == 11)) for j in range(12)])
    kit.part('LayC', lambda r: [r.loft([(j * .0032, .048, .048), (j * .0032 + .0015, .0492, .0492), (j * .0032 + .0030, .048, .048)], M['orange'], '', M=Matrix.Translation(c), seg=48, caps=(j == 11)) for j in range(12)])
    q = lambda t: V((.052 * math.cos(t * 3.2) , .052 * math.sin(t * 3.2), .108 + .066)); p['gx'].location.z = .172 + .0385 + .065; animate(p['gx'], 'location', 1, lambda t: q(t).y + .02, 3.5); animate(p['head'], 'location', 0, lambda t: q(t).x, 3.5); follow_light(st, lambda t: c + V((q(t).x, q(t).y, .055)), .12, (1, .45, .15), .004, 0); st.area((2.5, -8.6, 1.7), tuple(c), 9, .4, (1, .9, .8)); st.cam([(0, (2.80, -8.42, 1.27), tuple(c + V((0, 0, .035))), 62), (3.5, (2.93, -8.44, 1.24), tuple(c + V((0, 0, .035))), 66)], fstop=4, focus=[(0, tuple(c + V((0, -.03, .04))))], shake=.2)
@shot('08b', 3.5, 1)
def s08b(st):
    looks.lab(st, 'dawn'); M = kit.mats(); a = kit.robot_arm('AX', .62, M['white']); a['root'].location = (2.4, -6.6, .92); a['tl'] = .125 + .165; kit.part('Bn', lambda r: (r.box((2.6, -7.2, .88), (1.8, 1.7, .08), M['black'], '', .01), r.box((2.5, -7.45, .945), (.30, .30, .05), M['graph'], '', .01), *[r.cyl((2.5 + x, -7.45 + y, .96), (2.5 + x, -7.45 + y, 1.0), .008, M['orange'], '') for x in (.05, -.05) for y in (.05, -.05)]))
    f, rot, P = kit.firefly('FA'); f.location = (2.5, -7.45, 1.012); f.scale = (1.5,) * 3; core = P['core']; cg = P['cage']; e = kit.empty('CC'); 
    for o in (core, cg): o.parent = e; o.scale = (1.5,) * 3
    z = Track([(0, .24), (1.7, 0.0), (3.5, 0)]); lx = Track([(0, .10), (1.0, 0)]); tgt = lambda t: V((2.5 + lx(t), -7.45, 1.012 + z(t)))
    animate(e, 'location', None, lambda t: tuple(tgt(t)), 3.5); up = Track([(2.1, 0), (3.5, .26)]); gr = kit.gripper(a['tool'], .042); [animate(g, 'location', 0, lambda t, s_=s_: s_ * (.046 + .022 * ease((t - 1.75) / .3)), 3.5) for g, s_ in zip(gr, (1, -1))]; kit.arm_anim(st, a, lambda t: tgt(t) + V((0, 0, .02 + up(t))))
    b = core.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; b.default_value = .2; b.keyframe_insert('default_value', frame=44); b.default_value = 16; b.keyframe_insert('default_value', frame=52); l = st.point((2.5, -7.47, 1.07), 0, (1, .6, .25), .02); animate(l.data, 'energy', 0, lambda t: 2.2 * ease((t - 1.8) / .35), 3.5); st.area((1.8, -8.2, 1.8), (2.5, -7.4, 1), 10, .5, (1, .92, .85)); st.cam([(0, (2.12, -8.02, 1.20), (2.5, -7.43, 1.06), 48), (3.5, (2.22, -8.06, 1.15), (2.5, -7.43, 1.05), 54)], fstop=3.2, focus=[(0, (2.5, -7.5, 1.03))], shake=.2)
@shot('08c', 3, 1)
def s08c(st):
    looks.lab(st, 'dawn', key=.8); U = units(st, 4, lambda i, u: u.set(pos=(7.15, -1.2 + 1.45 * i, .12), yaw=-90, look=[(0, (4, -1.2 + 1.45 * i, .7)), (.7 + .28 * i, (4, -1.2 + 1.45 * i, .7)), (1.2 + .28 * i, (0, .2 + .7 * i, 1.6))])); 
    for i, u in enumerate(U): u.noblink = True; u.expr(blink=0, blinkL=[(.75 + .28 * i, 1), (.95 + .28 * i, 0)], blinkR=[(.75 + .28 * i, 1), (.95 + .28 * i, 0)], smile=[(1.2 + .28 * i, 0), (1.6 + .28 * i, .8)])
    st.bake(); st.cam([(0, (4.9, -2.1, 1.48), (7.05, .30, 1.50), 40), (3, (4.75, -1.75, 1.52), (7.05, .55, 1.52), 42)], fstop=4.0, focus=[(0, (7.0, .0, 1.6))]); st.expo = .65
@shot('09a', 6, 1)
def s09a(st):
    looks.lab(st, 'dawn'); 
    def pl(i, u):
        y = -3.2 + 1.02 * i; late = i == 3; u.set(pos=(2.5, y, 0), yaw=-90, look=(-.6, 0.0, 1.55)); a = 1.2 if not late else 3.3; f = 9 if late else 6; R_ = .24 if late else .10; H_ = lambda t: (2.38, y + (.40 if not late else .42) + R_ * math.sin((t - a) * f), 1.66 + (.04 if late else .0) * math.cos((t - a) * f))
        end = 3.6 if not late else 5.9; ks = [(a - .1, None)] + [(a + .45 + .10 * k, H_(a + .45 + .1 * k), (-.1, .9 * math.cos((a + .45 + .1 * k - a) * f) * R_ * 2, 1), (-1, 0, 0)) for k in range(int((end - a - .45) / .1))] + ([(end + .5, None)] if 'PIX' not in os.environ else [(end + .32 + .13 * i, (2.16, y + .27, 1.12), (-.7, 0, .5), (0, -1, 0)), (end + .85 + .13 * i, None)]); u.hands('r', ks, curl=.06); u.expr(smile=1, happy=[(a, 0), (a + .4, 1), (end, 1), (end + .4, 0)])
        if i == 4: u.set(tilt=[(3.9, 0), (4.05, 17), (4.5, 2), (4.62, 15), (5.2, 0)], turn=[(3.9, 0), (4.05, -14), (4.5, 0)], look=[(0, (-.6, 0, 1.55)), (4.6, (-.6, 0, 1.55)), (5.1, (2.3, y - 1.1, 1.5))]); u.expr(smile=[(3.9, 1), (4.1, 0)], happy=[(1.2, 0), (1.6, 1), (3.6, 1), (3.9, 0)], flat=[(4.6, 0), (5.0, 1)])
        if i == 2: u.set(look=[(0, (-.6, 0, 1.55)), (3.7, (-.6, 0, 1.55)), (4.4, (2.4, y + 1.0, 1.55))])
    units(st, 5, pl); m = st.cast('Man'); m.walk([(-.3, -4.6), (-.45, .6)], 0, 5.8, .64); m.set(look=[(0, (2.5, -2, 1.5)), (6, (2.5, 0, 1.5))]); m.hands('r', [(1.6, None), (2.2, (.18, -2.75, 1.48), (.2, .1, 1), (1, 0, 0)), (3.2, (.12, -2.0, 1.48), (.2, .1, 1), (1, 0, 0)), (3.9, None)], curl=.15); st.bake(); st.cam([(0, (-1.75, -4.3, 1.55), (2.3, -1.2, 1.30), 30), (6, (-1.55, -3.1, 1.52), (2.4, -.8, 1.35), 33)], fstop=2.8, focus=[(0, (2.4, -1.2, 1.5))]); st.expo = .65
@shot('09b', 4, 1)
def s09b(st):
    looks.lab(st, 'dawn'); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.42, .6, 0), yaw=22, look=[(0, (2.0, -2.0, 1.5)), (1.5, (2.0, -2.0, 1.5)), (2.1, (.35, .5, 1.52)), (3.2, (.3, .5, 1.52))], nod=[(2.6, 0), (3.0, 5), (3.4, 0)]); h.set(pos=(.45, .75, 0), yaw=8, look=[(0, (2.0, -2.0, 1.5)), (.6, (-.4, .6, 1.62))], lean=[(0, 0), (.6, 4)], tilt=[(.4, 0), (1, -8)]); h.expr(smile=1, happy=[(.9, 0), (1.2, 1), (2.6, 1), (3.0, 0)], wide=[(3.0, 0), (3.3, .8)]); h.say(vo('h4'), .5); m.say(vo('m3'), 2.3); m.expr(smile=[(0, .3), (1.6, .3), (2.4, .7)], browUpL=[(1.8, 0), (2.3, 1.1)], press=[(1.5, .2), (2.2, 0)]);  st.bake()
    st.area((-1.3, -1.6, 2.5), (0, .6, 1.4), 40, 1.3, (1, .9, .8)); st.cam([(0, (.10, -1.42, 1.52), (.02, .6, 1.42), 42), (4, (.08, -1.24, 1.52), (.02, .6, 1.44), 44)], fstop=2.2, focus=[(0, (0, .55, 1.5))])
# ------------------------------------------------------------------------------ workbench
def holo_ff(st, z=1.27, scale=3.1, explode=None, spin=.45):
    kit.mats(); hm = kit.holo('HoloBlue', (.10, .55, 1.0), 1.7, .20); hc = kit.holo('HoloCore', (1.0, .50, .16), 2.4, .34); f, rot, P = kit.firefly('Holo', hm); P['core'].data.materials.clear(); P['core'].data.materials.append(hc); f.location = (0, 4, z); f.scale = (scale,) * 3; animate(f, 'rotation_euler', 2, lambda t: spin * t, st.dur); f.rotation_euler.x = math.radians(14)
    animate(f, 'location', 2, lambda t: z + .012 * math.sin(t * 1.6), st.dur)
    for o in P.values(): o.visible_shadow = False
    ex = explode or (lambda t: 0)
    for i in range(4): e = bpy.data.objects[f'HoloFan{i}']; b = e.location.copy(); animate(e, 'location', None, lambda t, b=b: tuple(b * (1 + .85 * ex(t))), st.dur); animate(rot[i], 'location', 2, lambda t: .030 * ex(t), st.dur); animate(rot[i], 'rotation_euler', 2, lambda t: 3 * t, st.dur)
    animate(P['ring'], 'location', 2, lambda t: -.028 * ex(t), st.dur); animate(P['cage'], 'location', 2, lambda t: .034 * ex(t), st.dur)
    hp = kit.part('HRing', lambda r: [r.loft([(-.001, R, R), (.001, R, R)], hm, '', seg=72, caps=False) for R in (.25, .33, .335)], None, (0, 4, 1.0)); hp.visible_shadow = False; animate(hp, 'location', 2, lambda t: .98 + .10 * (.5 + .5 * math.sin(t * .8)), st.dur); l = st.point((0, 4, z), 17, (.16, .58, 1.0), .16); return f; st.expo = .65
@shot('10a', 6.4, 1)
def s10a(st):
    looks.lab(st, 'day', key=.55); holo_ff(st); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.60, 5.02, 0), yaw=16, lean=[(0, 6), (3, 10)], look=[(0, (0, 4, 1.27)), (4.3, (0, 4, 1.27)), (5.2, (.5, 4.8, 1.5))], crouch=.03); h.set(pos=(.68, 5.0, 0), yaw=-14, lean=7, look=[(0, (0, 4, 1.27)), (3.7, (0, 4, 1.27)), (4.1, (-.55, 4.9, 1.6)), (6, (-.55, 4.9, 1.6))], tilt=[(3.6, 0), (4.3, 9)])
    m.hands('r', [(0, (-.86, 4.52, .985), (.1, -1, -.05), (0, 0, -1))], curl=.12); m.hands('l', [(.2, (-.30, 4.55, 1.05), (.4, -1, .1), (.2, 0, -1)), (1.6, (-.22, 4.50, 1.26), (.5, -.8, .5), (.7, 0, .5)), (3.6, (-.16, 4.44, 1.30), (.6, -.8, .45), (.7, 0, .6)), (5, (-.35, 4.55, .985), (.4, -1, -.05), (0, 0, -1))], curl=[(0, .2), (1.6, .12), (5, .15)]); h.hands('r', [(0, (.40, 4.52, .985), (0, -1, -.05), (0, 0, -1))], curl=.1); h.hands('l', [(0, (.86, 4.52, .985), (0, -1, -.05), (0, 0, -1))], curl=.1)
    m.say(vo('m4'), .8); h.say(vo('h5'), 4.6); m.expr(smile=[(0, .2), (3, .45), (5.4, .2)], browUp=[(1, 0), (2, .5)]); h.expr(flat=[(4.2, 0), (4.5, .8)], smile=.4); st.bake(); st.area((-1.7, 2.7, 2.7), (0, 4.9, 1.4), 45, 1.2, (1, .9, .8)); st.cam([(0, (.34, 1.75, 1.58), (0, 4.7, 1.33), 38), (6.4, (.12, 2.15, 1.55), (0, 4.7, 1.36), 40)], fstop=2.8, focus=[(0, (0, 4.6, 1.5))])
@shot('10b', 3.6, 1)
def s10b(st):
    looks.lab(st, 'day', key=.5); holo_ff(st, 1.20, 2.5); m = st.cast('Man'); m.set(pos=(-.60, 5.02, 0), yaw=22, lean=9, look=[(0, (.55, 4.85, 1.52)), (1.7, (.55, 4.85, 1.52)), (2.5, (0, 4, 1.27))], tilt=[(0, 3), (1, -3)]); m.say(vo('m5'), .55); m.expr(smile=[(0, .25), (1.6, .45), (2.4, .9)], browUp=[(.4, 0), (.9, .8), (2, .1)], squint=.1); m.hands('r', [(0, (-.86, 4.52, .985), (.1, -1, -.05), (0, 0, -1))]); m.hands('l', [(0, (-.35, 4.55, .985), (.4, -1, -.05), (0, 0, -1))]); st.bake(); st.area((-1.7, 3.4, 2.2), (-.6, 4.9, 1.55), 20, .8, (1, .88, .76)); st.cam([(0, (.02, 3.42, 1.50), (-.50, 4.88, 1.52), 55), (3.6, (-.03, 3.52, 1.50), (-.51, 4.88, 1.53), 58)], fstop=1.8, focus=[(0, (-.53, 4.78, 1.58))])
@shot('11a', 5, 1)
def s11a(st):
    looks.lab(st, 'day', key=.55); ex = lambda t: ease((t - 1.0) / 1.5); holo_ff(st, 1.30, 3.2, ex); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.12, 5.12, 0), yaw=0, lean=10, look=(0, 4, 1.30)); h.set(pos=(.95, 5.0, 0), yaw=-25, lean=5, look=[(0, (0, 4, 1.24)), (2.6, (0, 4, 1.24)), (3.1, (-.1, 5, 1.6))], tilt=[(2.6, 0), (3.2, -8)])
    for sd, sg in (('l', 1), ('r', -1)): m.hands(sd, [(0, (-.05 + sg * .11, 4.62, 1.36), (-sg * .1, -.8, .55), (-sg, 0, 0)), (.9, (-.05 + sg * .10, 4.60, 1.38), (-sg * .1, -.8, .55), (-sg, 0, 0)), (2.5, (-.05 + sg * .42, 4.62, 1.44), (sg * .15, -.8, .6), (-sg, 0, 0)), (4.0, (-.05 + sg * .40, 4.62, 1.40), (sg * .1, -.8, .55), (-sg, 0, 0))], curl=[(0, .42), (.8, .42), (2.2, .10)])
    m.expr(smile=[(0, .2), (2.4, .6)], browUp=[(1, 0), (2, .5)]); h.expr(wide=[(1.2, 0), (1.8, 1), (3, .2)], smile=.6); h.say(vo('h6'), 3.3); st.bake(); st.area((-1.6, 2.6, 2.6), (0, 4.9, 1.4), 40, 1.2, (1, .9, .8)); st.cam([(0, (-.62, 2.55, 1.72), (.08, 4.5, 1.36), 38), (5, (-.15, 2.42, 1.66), (.12, 4.6, 1.38), 38)], fstop=2.8, focus=[(0, (0, 4.2, 1.45)), (2.8, (0, 4.2, 1.45)), (3.4, (.5, 4.8, 1.5))])
@shot('11b', 5, 1)
def s11b(st):
    looks.lab(st, 'day', key=.55); holo_ff(st, 1.19, 2.3, lambda t: .55); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.38, 5.10, 0), yaw=20, lean=6, look=[(0, (.5, 4.9, 1.5)), (.8, (0, 4, 1.24)), (3.4, (0, 4, 1.24)), (4.1, (.5, 4.9, 1.5))], shrugl=[(.6, 0), (1.0, .9), (1.7, 0)], shrugr=[(.6, 0), (1.0, .9), (1.7, 0)]); h.set(pos=(.55, 5.05, 0), yaw=-16, lean=5, look=[(0, (-.38, 5, 1.6)), (2.6, (-.38, 5, 1.6)), (3.4, (0, 4, 1.24))], nod=[(2.5, 0), (2.8, 8), (3.2, 0)], tilt=[(2, 0), (3, 6)])
    m.say(vo('m6'), .5); h.say(vo('h7'), 2.4); m.expr(smile=[(0, .3), (1.5, .35), (3.6, .9)], browUp=[(.4, 0), (.8, .8), (1.8, 0)]); h.expr(happy=[(2.3, 0), (2.7, 1)], smile=1); m.hands('r', [(0, (-.62, 4.56, .985), (.1, -1, -.05), (0, 0, -1))]); m.hands('l', [(0, (-.16, 4.60, .985), (.2, -1, -.05), (0, 0, -1))]); h.hands('r', [(0, (.36, 4.52, .985), (0, -1, -.05), (0, 0, -1))], curl=.1); st.bake(); st.area((-1.5, 2.9, 2.4), (0, 4.9, 1.45), 30, 1.0, (1, .9, .8)); st.cam([(0, (.05, 2.95, 1.50), (.08, 4.9, 1.46), 44), (5, (.09, 3.12, 1.50), (.08, 4.9, 1.47), 46)], fstop=2.2, focus=[(0, (.08, 4.85, 1.5))])
# ------------------------------------------------------------------------------ build + test
@shot('12a', 4, 1)
def s12a(st):
    looks.lab(st, 'day', key=.7); M = kit.mats(); R = lab_arms(st); paths = []; TB = V((-.6, -4.2, .95)); kit.part('Bn', lambda r: (r.box((-.6, -4.2, .88), (2.6, 1.5, .08), M['black'], '', .01), r.box((-.6, -4.2, .42), (2.0, 1.0, .84), M['graph'], '', .02), r.cyl((-.6, -4.2, .92), (-.6, -4.2, .985), .13, M['graph'], '', 40), *[r.box((-1.55 + i * .13, -4.5, .935), (.09, .09, .02), M['grey'], '', .004) for i in range(5)])); f, rot, P = kit.firefly('FA'); f.location = TB + V((0, 0, .065)); f.scale = (1.9,) * 3
    for k, (x, y, rz, c) in enumerate(((-1.75, -3.75, 0, 'orange'), (.55, -3.75, 0, 'white'), (-.6, -3.4, 0, 'orange'))):
        a = kit.robot_arm(f'AX{k}', .55, M[c]); a['root'].location = (x, y, .92); a['tl'] = .125 + .14; kit.gripper(a['tool'], .035); d = bpy.data.objects.get(f'FADuct{k}'); tgt0 = TB + V(((-.12, 0, .12), (.12, 0, .12), (0, .08, .15))[k]); far = TB + V(((-.75, -.25, .16), (.80, -.2, .16), (.15, .30, .42))[k])
        def pth(t, k=k, a0=tgt0, b0=far): u = ((t * .62 + k * .37) % 1); e = ease(u / .35) if u < .5 else 1 - ease((u - .5) / .35); p = b0.lerp(a0, e); p.z += .16 * math.sin(math.pi * e); return p
        kit.arm_anim(st, a, pth); paths.append(pth)
    sparks(st, lambda t: TB + V((.10, 0, .08)), 1.2, 3.6, 90, 6, .96); l = st.point(tuple(TB + V((.1, -.05, .14))), 0, (.75, .86, 1), .01); animate(l.data, 'energy', 0, lambda t: (7 * abs(math.sin(t * 71) * math.sin(t * 43)) if t > 1.2 else 0), 4); st.area((-1.9, -5.6, 2.3), tuple(TB), 24, .8, (1, .92, .84)); st.cam([(0, (-1.35, -5.75, 1.40), tuple(TB + V((0, 0, .13))), 42), (4, (-.35, -5.70, 1.30), tuple(TB + V((0, 0, .12))), 48)], fstop=2.8, focus=[(0, tuple(TB + V((0, -.05, .08))))], shake=.25)
@shot('12b', 3, 1)
def s12b(st):
    looks.lab(st, 'day', key=.55); M = kit.mats(); f, rot, P = kit.firefly('FA'); f.location = (0, 4, 1.0); f.scale = (1.6,) * 3; sp = lambda t: 60 * max(0, t - .4) ** 2 * .5
    for i, b in enumerate(rot): animate(b, 'rotation_euler', 2, lambda t, i=i: (1 if i % 2 else -1) * sp(t), 3)
    b = P['core'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for fr, v in ((1, .3), (14, .5), (20, 14), (24, 5), (34, 18)): b.default_value = v; b.keyframe_insert('default_value', frame=fr)
    l = st.point((0, 3.97, 1.05), 0, (1, .6, .25), .03); animate(l.data, 'energy', 0, lambda t: float(np.interp(t * 24, [1, 14, 20, 24, 34], [0, .05, 2.0, .8, 2.6])), 3); animate(f, 'location', 2, lambda t: 1.0 + .03 * ease((t - 1.9) / 1.0) + (.0015 * math.sin(t * 70) if t > .8 else 0), 3); st.area((-.7, 3.2, 1.8), (0, 4, 1), 7, .4, (.9, .95, 1)); st.cam([(0, (.34, 3.42, 1.19), (0, 4, 1.01), 60), (3, (.18, 3.36, 1.14), (0, 4, 1.02), 62)], fstop=3.5, focus=[(0, (0, 3.95, 1.01))], shake=.2)
def palmff(st, m, t1=9e9, scale=1.0): pass
@shot('12c', 3, 1)
def s12c(st):
    looks.lab(st, 'day', key=.4); f, rot, P = mk(st, kit.firefly, 'FA'); f.scale = (1.25,) * 3; m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.35, 5.0, 0), yaw=14, lean=4, look=(-.05, 4.55, 1.36)); h.set(pos=(.45, 5.1, 0), yaw=-22, lean=8, look=(-.05, 4.55, 1.36), tilt=5); m.hands('l', [(0, (-.17, 4.62, 1.27), (.55, -.9, .06), (0, 0, 1)), (3, (-.17, 4.62, 1.31), (.55, -.9, .06), (0, 0, 1))], curl=.14, pole=(.5, .6, -1)); m.expr(smile=[(0, .3), (2.2, .8)], browUp=.4, eyewide=.3); h.expr(wide=.8, smile=.8); st.bake(); W = m.world['hand_l']; d, n, x = m.hf['l']; pa = lambda t: W[max(0, min(72, int(round(t * 24))))][0] + W[max(0, min(72, int(round(t * 24))))][1] @ (d * .105 + n * .058); ff_anim(st, f, rot, lambda t: tuple(pa(t))); follow_light(st, pa, 3.0, dz=.05); st.area((-1.6, 3.3, 2.3), (0, 4.9, 1.5), 16, .9, (1, .9, .8)); st.cam([(0, (.16, 3.52, 1.47), (.0, 4.8, 1.45), 48), (3, (.13, 3.62, 1.47), (.0, 4.8, 1.46), 50)], fstop=2.0, focus=[(0, (-.15, 4.75, 1.5))])
def bonk(t):
    """erratic first flight ending on HAMUDI's head"""
    k = [(0, (-.05, 4.52, 1.36)), (1.6, (-.05, 4.52, 1.36)), (2.3, (0, 4.4, 1.62)), (2.8, (-.25, 4.35, 1.75)), (3.2, (-.75, 4.3, 1.95)), (3.6, (-.95, 4.7, 1.75)), (3.95, (-.55, 4.25, 1.45)), (4.3, (.10, 4.1, 1.95)), (4.65, (.95, 4.2, 2.05)), (4.95, (1.05, 4.6, 1.80)), (5.2, (.62, 4.97, 1.650)), (99, (.62, 4.97, 1.632))]
    from scipy.interpolate import PchipInterpolator
    T_ = np.array([a[0] for a in k]); X = np.array([a[1] for a in k]); return V(PchipInterpolator(T_, X)(min(t, 98)))
@shot('13a', 6, 1)
def s13a(st):
    looks.lab(st, 'day', key=.6); f, rot, P = mk(st, kit.firefly, 'FA'); f.scale = (1.35,) * 3; m = st.cast('Man'); h = st.cast('HAMUDI'); L_ = [(0.0, (-.05, 4.52, 1.36))] + [(t, tuple(bonk(t))) for t in np.arange(1.6, 5.1, .22)]; m.set(pos=(-.52, 5.0, 0), yaw=12, look=L_ + [(5.5, (.6, 5, 1.65))], crouch=[(0, .01), (3.2, .01), (3.6, .13), (4.2, .02)], lean=[(3.2, 2), (3.6, 14), (4.3, 2)]); h.set(pos=(.60, 5.0, 0), yaw=-8, look=L_ + [(5.2, (.6, 4, 1.8))], nod=[(5.12, 0), (5.25, 16), (5.7, -2), (6, 0)], tilt=[(5.12, 0), (5.25, 8), (5.8, 0)], crouch=[(5.12, .01), (5.27, .05), (5.7, .01)])
    m.hands('l', [(0, (-.17, 4.62, 1.25), (.5, -.9, .06), (0, 0, 1)), (1.7, (-.17, 4.62, 1.25), (.5, -.9, .06), (0, 0, 1)), (2.6, (-.12, 4.6, 1.10), (.5, -.9, .1), (0, 0, 1)), (3.15, (-.2, 4.62, 1.30), (.3, -.6, .8), (0, -1, 0)), (3.55, (-.40, 4.72, 1.62), (-.2, -.2, 1), (0, -1, .2)), (4.3, (-.2, 4.6, 1.25), (.5, -.7, .4), (0, -1, 0)), (6, (-.15, 4.6, 1.30), (.6, -.7, .4), (0, -.6, 1))], curl=[(0, .12), (3.2, .1)]); m.hands('r', [(3.0, None), (3.55, (-.72, 4.70, 1.64), (.2, -.2, 1), (0, -1, .2)), (4.4, (-.85, 4.62, 1.2), (0, -1, .4), (0, 0, -1)), (5.5, None)], curl=.1); m.say(vo('m7'), .4); m.expr(smile=[(0, .4), (2.8, .3), (3.2, 0), (5.3, 0), (5.8, .7)], open=[(3.0, 0), (3.3, .45), (5.1, .15), (5.35, .55), (6, .2)], browUp=[(2.6, 0), (3.2, 1.2)], eyewide=[(2.6, 0), (3.2, .9)]); h.expr(wide=[(2.6, .3), (3.4, 1), (5.15, 1), (5.25, 0)], flat=[(5.5, 0), (5.9, 1)], smile=[(0, 1), (3, 0)]); h.blinks = [5.25]
    st.bake(); on_head(st, h, f, rot, fly=bonk, land=5.18); follow_light(st, bonk, 3.2); st.area((-1.6, 2.7, 2.6), (0, 4.9, 1.4), 45, 1.2, (1, .9, .8)); st.cam([(0, (.20, 2.05, 1.58), (0, 4.8, 1.48), 36), (6, (.10, 2.25, 1.56), (.10, 4.8, 1.52), 38)], fstop=2.8, focus=[(0, (0, 4.75, 1.5))], shake=.6)
def on_head(st, h, f, rot, slip=99, base=None, fly=None, land=0):
    """drone lies on HAMUDI's head: rigid contact, crooked, rotors run out, slides a little at `slip`"""
    W = h.world['head']; f.rotation_mode = 'QUATERNION'; top = base or HEAD_TOP; sl = lambda t: ease((t - slip) / .22)
    def at(t): i = min(len(W) - 1, int(round(t * FPS))); return W[i]
    def loc(t): p, G = at(t); return tuple(p + G @ (V(top) - h.H['head'] + V((.012 * sl(t), -.020 * sl(t), -.0035 * sl(t)))))
    def q(t): p, G = at(t); return tuple((G @ (Matrix.Rotation(math.radians(-9 - 5 * sl(t)), 3, 'Y') @ Matrix.Rotation(math.radians(7 + 9 * sl(t)), 3, 'X') @ Matrix.Rotation(.5 + .12 * sl(t), 3, 'Z'))).to_quaternion())
    if fly:
        from mathutils import Euler, Quaternion; l1, q1 = loc, q; k = lambda t: ease((t - land + .22) / .22)
        def loc(t): return tuple(V(fly(t)).lerp(V(l1(t)), k(t)))
        def q(t): v = (V(fly(t + .06)) - V(fly(t - .06))) / .12; w = .35 if 1.9 < t < land else 0; return tuple(Euler((-v.y * .35 + w * math.sin(t * 17), v.x * .35 + w * math.cos(t * 13), .5 * t)).to_quaternion().slerp(Quaternion(q1(t)), k(t)))
    animate(f, 'location', None, loc, st.dur); animate(f, 'rotation_quaternion', None, q, st.dur)
    for i, b in enumerate(rot): animate(b, 'rotation_euler', 2, lambda t, i=i: (1 if i % 2 else -1) * (46 * t if t < land else 46 * land + 9 * (1 - math.exp(-(t - land) * 1.3)) + (1.2 * ease((t - slip - .1) / .35) if i == 1 else 0)), st.dur)
HEAD_TOP = (0, .004, 1.635)
@shot('13b', 4, 1)
def s13b(st):
    looks.lab(st, 'day', key=.6); f, rot, P = mk(st, kit.firefly, 'FA'); f.scale = (1.35,) * 3; h = st.cast('HAMUDI'); m = st.cast('Man'); m.set(pos=(-.40, 5.15, 0), yaw=40, look=(.6, 5, 1.65)); m.expr(smile=[(0, .3), (2.2, .4), (3, 1)], press=[(0, .6), (2.4, .4), (2.8, 0)], open=[(2.6, 0), (3, .3)]); h.set(pos=(.60, 5.0, 0), yaw=-10, look=[(0, (.50, 3, 1.55)), (1.18, (.50, 3, 1.55)), (1.36, (.54, 3.6, 1.95)), (1.62, (.54, 3.6, 1.95)), (1.80, (.50, 3, 1.55))], nod=[(2.62, 0), (2.8, 3), (3.1, 0)]); h.expr(flat=1, smile=0); h.blinks = [.35, 3.05]; h.say(vo('h8'), .6); st.bake(); on_head(st, h, f, rot, 1.42); l = st.point((.60, 4.95, 1.70), 1.6, (1, .6, .25), .03); l.visible_glossy = False; st.area((-.9, 3.1, 2.3), (.5, 5, 1.5), 26, .9, (1, .9, .8)); st.cam([(0, (.48, 3.42, 1.55), (.50, 5.0, 1.53), 52), (4, (.50, 3.60, 1.55), (.50, 5.0, 1.55), 54)], fstop=2.0, focus=[(0, (.6, 4.88, 1.52))])
def banana():
    M = kit.mats(); r0 = kit.empty('Ban'); pts = [V((.085 * math.cos(a) , 0, .085 * math.sin(a) - .060)) for a in np.linspace(.35, 2.55, 11)]; rad = [.006, .013, .0165, .018, .0185, .0185, .018, .017, .014, .008, .005]
    v, f = [], []; n = 10; pp = [V(np.array([np.interp(u, np.linspace(0, 1, 11), [p[k] for p in pts]) for k in range(3)])) for u in np.linspace(0, 1, 31)]; rr = np.interp(np.linspace(0, 1, 31), np.linspace(0, 1, 11), rad)
    for i, p in enumerate(pp):
        d = (pp[min(30, i + 1)] - pp[max(0, i - 1)]).normalized(); u_ = V((0, 1, 0)); w_ = d.cross(u_)
        for q in range(n): a = 2 * math.pi * q / n; c_ = 1 + .05 * math.cos(5 * a); v.append(p + (u_ * math.cos(a) + w_ * math.sin(a)) * rr[i] * c_)
    f = [[i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q] for i in range(30) for q in range(n)] + [list(range(n))[::-1], [30 * n + q for q in range(n)]]
    o = human.new_mesh('BanB', v, f, M['skin']); o.data.materials.append(M['walnut']); [setattr(p, 'material_index', 1) for i, p in enumerate(o.data.polygons) if i < 2 * n or i >= 28 * n]; o.parent = r0; return r0
@shot('14', 10, 1)
def s14(st):
    """asks for the driver without looking, gets a banana. It lies across his palm, so one end stays free for the robot to hold"""
    looks.lab(st, 'day', key=.75); f, rot, P = mk(st, kit.firefly, 'FA'); f.scale = (1.35,) * 3; f.location = (-.30, 4.45, 1.02); f.rotation_euler = (.5, .1, .3); m = st.cast('Man'); h = st.cast('HAMUDI'); w = (-.30, 4.45, 1.05); bn = (-.10, 4.58, 1.30)
    m.set(pos=(-.42, 5.05, 0), yaw=[(0, 6), (6.2, 6), (7.0, 16), (8.2, 16), (9, 8)], lean=[(0, 17), (4.2, 17), (5.0, 6), (9, 6)], look=[(0, w), (3.9, w), (4.5, bn), (6.0, bn), (6.6, (.60, 4.36, 1.50)), (8.2, (.60, 4.36, 1.50)), (8.8, bn)], nod=[(8.4, 0), (8.9, 5)])
    h.set(pos=(.58, 5.0, 0), yaw=[(0, -20), (4.2, -20), (5.2, -6)], look=[(0, w), (1.7, (.0, 4.62, 1.15)), (3.7, (.0, 4.62, 1.15)), (4.5, (-.42, 4.22, 1.50)), (10, (-.42, 4.22, 1.50))], tilt=[(4.6, 0), (5.4, 5), (6.6, 5), (7.4, 10)], lean=[(1.6, 2), (2.8, 9), (3.8, 2)]); h.eyes_only = Track([(3.6, .35), (4.6, .8)])
    wig = [(t, (-.45, 4.62 + .006 * math.sin(t * 11), 1.08 + .004 * math.cos(t * 9)), (.6, -.8, -.25), (.5, .3, -.8)) for t in np.arange(0, 10.1, .25)]; m.hands('r', wig, curl=.55)
    P0, D0 = (-.05, 4.72, 1.15), (.36, -.92, .05); m.hands('l', [(0, (-.17, 4.60, 1.06), (-.3, -.9, -.2), (-.6, 0, -.8)), (.9, (-.17, 4.60, 1.06), (-.3, -.9, -.2), (-.6, 0, -.8)), (1.6, P0, D0, (0, 0, 1)), (4.0, P0, D0, (0, 0, 1)), (4.8, (-.15, 4.70, 1.23), (.30, -.86, .30), (.12, .32, .94)), (10, (-.15, 4.70, 1.23), (.30, -.86, .30), (.12, .32, .94))], curl=[(0, .5), (.9, .5), (1.5, .08), (3.45, .08), (3.95, .62)], pole=(.5, .7, -.8))
    l_ = V((.93, .36, 0)); R0 = V(P0) + V(D0) * .085 + V((0, 0, .033)) + l_ * .195 + V((0, 0, .030)); A_ = tuple(-l_ + V((0, 0, -.03))); up = (0, 0, -1)
    h.hands('r', [(1.5, None), (2.15, (.34, 4.56, 1.15), (-.60, -.75, .15), up), (2.7, tuple(R0 + V((.11, -.05, .04))), A_, up), (3.1, tuple(R0), A_, up), (3.42, tuple(R0), A_, up), (3.72, tuple(R0 + l_ * .09 + V((0, -.02, .01))), A_, up), (4.0, tuple(R0 + V((.15, -.10, .02))), (-.75, -.62, 0), up), (4.35, (.35, 4.55, 1.12), (-.5, -.8, .05), up), (5.3, None)], curl=[(1.5, .3), (2.2, .42), (3.36, .42), (3.52, .30), (4.0, .22), (4.6, .25)], pole=(-.25, .30, -1)); m.say(vo('m8'), .8); m.say(vo('m9'), 4.9); h.say(vo('h9'), 6.8)
    m.expr(browDn=[(0, .35), (4.1, .3), (4.6, 0)], browUp=[(4.3, 0), (4.8, 1.0), (6.4, .4)], smile=[(7.6, 0), (8.6, .85)], press=[(4.4, 0), (4.7, .4), (4.9, 0)]); h.expr(smile=1, happy=[(7.7, 0), (8.1, 1)]); m.blinks = [1.9, 4.35, 4.75, 7.0, 8.6]; st.bake(); b = banana(); W1, W2 = h.world['hand_r'], m.world['hand_l']; d1, n1, _ = h.hf['r']; d2, n2, x2 = m.hf['l']; b.scale = (1.12,) * 3; b.rotation_mode = 'QUATERNION'
    def bl(t):
        i = min(240, int(round(t * 24))); (a, A), (c, C) = W1[i], W2[i]; u = ease((t - 3.1) / .3); X1 = A @ d1 * -1; X2 = C @ x2; X2 = X2 * (1 if X2.x > 0 else -1); Z1 = A @ n1 * -1; Z2 = C @ n2
        X = X1.lerp(X2, u).normalized(); Z = Z1.lerp(Z2, u); Z = (Z - X * Z.dot(X)).normalized(); return (a + A @ (d1 * .195 + n1 * .030)).lerp(c + C @ (d2 * .085 + n2 * .034), u) - Z * .012 * u, Matrix((X, Z.cross(X), Z)).transposed().to_quaternion()
    animate(b, 'location', None, lambda t: tuple(bl(t)[0]) if t > 1.55 else (0, 0, -20), 10); animate(b, 'rotation_quaternion', None, lambda t: tuple(bl(t)[1]), 10); setattr(st.point((-.30, 4.42, 1.10), .9, (1, .6, .25), .03), 'visible_glossy', False); st.area((-1.5, 2.8, 2.6), (0, 4.9, 1.3), 42, 1.2, (1, .92, .84)); st.cam([(0, (.32, 2.62, 1.55), (.02, 4.75, 1.33), 40), (10, (.20, 2.92, 1.53), (.02, 4.75, 1.37), 42)], fstop=2.5, focus=[(0, (-.1, 4.68, 1.35))])
def dance(t):
    k = ease(t / 2.0); a = 1.05 * (t - 1.4) if t > 1.4 else 0; e = ease((t - 1.4) / 2); r = .62 * e; return V((.02 + r * math.sin(a), 4.50 - .1 * k + .42 * e * (math.cos(a) - 1) * .8 + .15 * e, 1.34 + .45 * k + .13 * e * math.sin(a * 2.0)))
@shot('15a', 6, 1)
def s15a(st):
    looks.lab(st, 'dusk', key=.13); f, rot, P = mk(st, kit.firefly, 'FA'); f.scale = (1.35,) * 3; m = st.cast('Man'); h = st.cast('HAMUDI'); L_ = [(t, tuple(dance(t))) for t in np.arange(0, 6.1, .25)]; m.set(pos=(-.42, 5.05, 0), yaw=12, look=L_, lean=[(0, 5), (2, -1)]); h.set(pos=(.50, 5.1, 0), yaw=-14, look=L_, tilt=[(1, 0), (4, 6)]); m.hands('l', [(0, (-.08, 4.62, 1.23), (.4, -.9, .05), (0, 0, 1)), (1.5, (-.08, 4.60, 1.26), (.4, -.9, .05), (0, 0, 1)), (4, (-.12, 4.62, 1.12), (.4, -.9, .05), (0, 0, 1))], curl=.14, pole=(.5, .6, -1)); m.say(vo('m10'), 3.3); m.expr(smile=[(.5, .1), (3, .6), (6, .85)], browIn=[(1, 0), (2.5, .5)], eyewide=[(0, 0), (1, .35)], part=.2); h.expr(wide=[(.5, 0), (1.5, .9)], smile=[(0, .3), (2, 1)]); st.bake(); ff_anim(st, f, rot, dance); follow_light(st, dance, 26.0); st.area((-1.6, 2.6, 2.4), (0, 5, 1.4), 26, 1.6, (1, .80, .64)); st.cam([(0, (.32, 2.35, 1.50), (.03, 4.8, 1.45), 38), (6, (.02, 2.0, 1.42), (.03, 4.8, 1.55), 36)], fstop=2.0, focus=[(0, (0, 4.85, 1.5))]); st.expo = .5
@shot('15b', 4, 1)
def s15b(st):
    looks.lab(st, 'dusk', key=.11); f, rot, P = mk(st, kit.firefly, 'FA'); f.scale = (1.35,) * 3; h = st.cast('HAMUDI'); m = st.cast('Man'); g = lambda t: V((.10 + .22 * math.sin(t * .9), 4.32, 1.62 + .06 * math.sin(t * 1.7))); L_ = [(t, tuple(g(t))) for t in np.arange(0, 4.1, .25)]; h.set(pos=(.42, 5.0, 0), yaw=-20, look=L_, tilt=4); m.set(pos=(-.30, 5.15, 0), yaw=16, look=L_[:8] + [(2.6, (.4, 4.95, 1.52)), (4, (.4, 4.95, 1.52))]); m.expr(smile=[(0, .7), (3, 1)], browIn=.4); h.expr(wide=.6, smile=1, happy=[(2.7, 0), (3.1, 1)]); st.bake(); ff_anim(st, f, rot, g); follow_light(st, g, 12.0); st.area((-1.1, 3.0, 2.2), (0, 5, 1.5), 15, 1.2, (1, .80, .64)); st.cam([(0, (.10, 3.35, 1.55), (.06, 4.95, 1.54), 48), (4, (.13, 3.45, 1.55), (.06, 4.95, 1.54), 50)], fstop=1.8, focus=[(0, (.1, 4.92, 1.55))]); st.expo = .5
# ------------------------------------------------------------------------------ game night
def tv(st, mode='game', start=1):
    o = bpy.data.objects['TVScreen']; m = o.data.materials[0]; t = m.node_tree.nodes['Image Texture']
    if mode == 'game':
        im = bpy.data.images.load(f'{ASSETS}/screens/game/0001.png'); im.source = 'SEQUENCE'; t.image = im; u = t.image_user; u.frame_duration = 300; u.frame_start = 1; u.use_auto_refresh = True; dr = u.driver_add('frame_offset').driver; dr.expression = f'int(frame/2)+{start}-frame'
    l = st.area((0, -3.75, 1.42), (0, 1, 1.1), 30, 2.6, (1, .62, .55), sy=1.5); l.visible_glossy = False; animate(l.data, 'energy', 0, lambda t: 30 + 7 * math.sin(t * 7) * math.sin(t * 3.1), st.dur); animate(l.data, 'color', None, lambda t: (1, .62 + .12 * math.sin(t * 2.3), .55 + .2 * math.sin(t * 1.7)), st.dur)
def sit(a, x, y=.52, yaw=0, spread=.15, kneez=None):
    H = {'human': .455, 'robot': .43}[a.kind]; hz = a.hip0.z; a.set(pos=(x, y, 0), yaw=yaw, crouch=hz - .012 - .565 - (.03 if a.kind == 'human' else 0)); L = a.legL[0] ; 
    if a.kind == 'human': a.set(shrugl=-.5, shrugr=-.5)
    a.feet = {'l': (x + spread, y - L * .98, 0, 6), 'r': (x - spread, y - L * .98, 0, -6)}
def pads(st, a, x, y, col, z=.80, wob_=1.0, rx=None):
    K = {}
    def c(t): s_ = a.seed; return V((x + .02 * wob_ * math.sin(t * 2.3 + s_), y, z + .015 * wob_ * math.sin(t * 3.7 + s_)))
    for sd, sg in (('l', 1), ('r', -1)): a.hands(sd, [(t, tuple(c(t) + V((sg * .115, .045, -.02 + .012 * math.sin(t * 9 + sg + a.seed)))), (-sg * .30, -.95, .12), (-sg * .85, .1, .35)) for t in np.arange(0, st.dur + .1, .2)], curl=.8, pole=(sg * .7, .6, -.7))
    a.thumb = {q: Track(50.) for q in 'lr'}; a.padgrip = {q: Track(-35.) for q in 'lr'}; return c
def padobj(st, c, col, rollf=None): kit.mats(); p = kit.controller(kit.M[col], 'Pad' + col); animate(p, 'location', None, lambda t: tuple(c(t)), st.dur); animate(p, 'rotation_euler', None, lambda t: (math.radians(22), (rollf(t) if rollf else .12 * math.sin(t * 2.1)), 0), st.dur); return p
def couch(st, tm='night'): looks.lounge(st, tm, lamps=1.3, fill=1.0); noglare(); st.area((-1.5, -2.4, 2.5), (-.3, .5, 1.1), 26, 1.3, (1, .80, .66)); st.area((1.9, -2.2, 2.2), (.4, .5, 1.1), 11, 1.3, (.62, .70, 1)); [setattr(bpy.data.objects[n], 'hide_render', False) for n in ()]
@shot('16a', 5, 1)
def s16a(st):
    couch(st); tv(st, 'game', 60); m = st.cast('Man'); h = st.cast('HAMUDI'); sit(m, -.52); sit(h, .50); ln = [(0, 0), (.8, 12), (1.7, -10), (2.6, 13), (3.6, -8), (5, 9)]; m.set(side=ln, look=(0, -3.8, 1.4), lean=[(0, 6), (5, 14)]); h.set(side=[(t, -a * .35) for t, a in ln], look=(0, -3.8, 1.4), lean=4, tilt=[(0, 0), (2, 5), (4, -4)]); c1 = pads(st, m, -.52, .02, 'white'); c2 = pads(st, h, .50, .06, 'orange'); st.bake(); padobj(st, c1, 'white', lambda t: math.radians(Track(ln)(t) * 1.4)); padobj(st, c2, 'orange'); st.cam([(0, (.65, 3.35, 1.72), (-.05, -3.8, 1.18), 29), (5, (.25, 3.0, 1.66), (0, -3.8, 1.22), 31)], fstop=2.8, focus=[(0, (0, .6, 1.2)), (1.4, (0, .6, 1.2)), (2.4, (0, -3.8, 1.3))]); st.expo = .3
@shot('16b', 5, 1)
def s16b(st):
    couch(st); tv(st, 'game', 118); m = st.cast('Man'); h = st.cast('HAMUDI'); sit(m, -.52); sit(h, .50); ln = [(0, 6), (.6, -10), (1.4, 14), (2.2, 4), (5, 0)]; m.set(side=ln, look=[(0, (0, -3.8, 1.4)), (2.3, (0, -3.8, 1.4)), (2.7, (.5, .3, 1.15)), (4.4, (.5, .3, 1.15)), (4.8, (0, -3.8, 1.4))], lean=[(0, 14), (2.2, 16), (3, 4)]); h.set(side=[(0, 0), (1, -3), (3, 2)], look=[(0, (0, -3.8, 1.4)), (3.0, (0, -3.8, 1.4)), (3.5, (-.5, .35, 1.25))], lean=2); c1 = pads(st, m, -.52, .02, 'white'); c2 = pads(st, h, .50, .06, 'orange')
    m.say(vo('m11'), .5); m.say(vo('m12'), 2.6); m.expr(browDn=[(0, .4), (2.2, .3), (2.8, .7), (4.2, .3)], wide=[(0, .4), (1.6, .3), (2.2, 0)], eyewide=[(0, .4), (1.6, .4), (2.4, 0)], smile=[(3.6, 0), (4.6, .5)]); h.expr(smile=1, happy=[(3.4, 0), (3.8, 1)]); st.bake(); padobj(st, c1, 'white', lambda t: math.radians(Track(ln)(t) * 1.4)); padobj(st, c2, 'orange'); st.cam([(0, (.22, -2.05, 1.12), (-.02, .55, .98), 35), (5, (.10, -1.85, 1.12), (-.02, .55, 1.0), 36)], fstop=2.2, focus=[(0, (0, .42, 1.1))]); st.expo = .35
@shot('17a', 4, 1)
def s17a(st):
    couch(st); tv(st, 'game', 180); m = st.cast('Man'); h = st.cast('HAMUDI'); sit(m, -.52); sit(h, .50, yaw=-6); m.set(look=(.5, .3, 1.2), lean=5); h.set(look=[(0, (-.45, .30, 1.27)), (3.0, (-.45, .30, 1.27)), (3.5, (0, -3.8, 1.4))], tilt=[(0, 0), (.6, 10), (2.0, 4), (2.6, 10)], lean=[(0, 2), (1.2, 7)]); c1 = pads(st, m, -.52, .02, 'white', wob_=.4); c2 = pads(st, h, .50, .06, 'orange'); h.say(vo('h10'), .5); h.expr(smile=1, happy=[(2.7, 0), (3.1, 1)]); m.expr(browUp=.8, press=.5); st.bake(); padobj(st, c1, 'white'); padobj(st, c2, 'orange'); st.cam([(0, (.05, -1.05, 1.18), (.42, .5, 1.08), 47), (4, (.08, -.95, 1.18), (.42, .5, 1.10), 49)], fstop=2.0, focus=[(0, (.46, .36, 1.18))]); st.expo = .35
@shot('17b', 6, 1)
def s17b(st):
    couch(st); tv(st, 'game', 205); m = st.cast('Man'); h = st.cast('HAMUDI'); sit(m, -.52); sit(h, .50); m.set(look=[(0, (.5, .3, 1.2)), (.8, (0, -3.8, 1.4)), (6, (0, -3.8, 1.4))], lean=[(0, 5), (1.5, 10)], side=[(1.4, 0), (2.2, -7), (4.2, -11), (6, -8)]); c1 = pads(st, m, -.52, .02, 'white'); c2 = pads(st, h, .50, .06, 'orange', wob_=.5)
    m.thumb['l'] = Track([(.9, 50), (1.6, 26)]); m.padgrip['l'] = Track([(.9, -35), (1.6, 0)]); m.hands('l', [(.9, tuple(c1(.9) + V((.115, .045, -.02))), (-.45, -.85, .1), (-.85, .1, .35)), (1.7, (-.33, .06, 1.10), (-.12, -.10, 1), (-1, 0, 0)), (6, (-.36, .02, 1.09), (-.12, -.25, 1), (-1, 0, 0))], curl=[(.9, .5), (1.6, .03)], pole=(.6, .6, -.8)); h.set(look=[(0, (0, -3.8, 1.4)), (2.2, (0, -3.8, 1.4)), (2.9, (-.42, .1, 1.24)), (6, (-.42, .1, 1.24))], lean=[(2.2, 2), (3.4, 26), (6, 28)], side=[(2.4, 0), (3.6, -9), (6, -11)], twist=[(2.4, 0), (3.6, -20)], tilt=[(2.8, 0), (3.8, 12), (4.8, 15)]); h.expr(smile=1, wide=[(3, 0), (3.6, .8)], happy=[(4.6, 0), (5.0, 1)]); m.expr(press=[(1, 0), (1.6, .7), (4.6, .3)], squint=.3, smile=[(4.4, 0), (5.6, .8)]); st.bake(); padobj(st, c1, 'white'); padobj(st, c2, 'orange'); st.cam([(0, (.12, -1.95, 1.12), (0, .55, 1.0), 37), (6, (.02, -1.78, 1.12), (-.05, .55, 1.03), 39)], fstop=2.2, focus=[(0, (-.1, .35, 1.12))]); st.expo = .35
@shot('18', 10, 1)
def s18(st):
    couch(st); tv(st, 'win'); m = st.cast('Man'); h = st.cast('HAMUDI'); sit(m, -.62); bt = lambda t: 2 * math.pi * 1.0 * t; e = lambda t: ease(t / .4) * (1 - ease((t - 5.0) / .35)); wi = lambda t: ease((t - 8.55) / .25) * (1 - ease((t - 9.35) / .4))
    A = lambda t: 1 - ease((t - 1.8) / .6); B = lambda t: ease((t - 1.8) / .6) * (1 - ease((t - 3.35) / .55)); C = lambda t: ease((t - 3.35) / .55); st8 = lambda t: math.floor(t * 4) / 4 + ease((t * 4 % 1) / .45) / 4          # C moves in steps: the robot
    ts = np.arange(0, 10.01, .0625); hip = lambda t: math.sin(bt(t)) * A(t) + math.sin(2 * bt(t)) * .8 * B(t) + math.sin(bt(st8(t))) * .7 * C(t); bob = lambda t: (.5 + .5 * math.cos(2 * bt(t))) * (A(t) + B(t)) + .35 * C(t)
    h.set(pos=(.62, -.30, 0), yaw=[(t, (-6 + 17 * math.sin(bt(t) / 2) * A(t) - 24 * B(t) + 22 * math.sin(bt(st8(t)) / 2) * C(t)) * e(t) - 5 * (1 - e(t))) for t in ts], side=[(t, 10 * hip(t) * e(t) + 6 * math.sin((t - 8.55) * 15) * wi(t) + 1.2 * math.sin(t * 1.7) * (1 - e(t))) for t in ts], shift=[(t, .085 * hip(t) * e(t) + .05 * math.sin((t - 8.55) * 15) * wi(t) + .012 * math.sin(t * 1.3) * (1 - e(t))) for t in ts], crouch=[(t, .012 + .105 * bob(t) * e(t) + .03 * wi(t)) for t in ts], tilt=[(t, (9 * math.sin(bt(t) + .7) * (A(t) + B(t)) + 12 * math.sin(bt(st8(t))) * C(t)) * e(t) + 8 * ease((t - 7.0) / .6)) for t in ts], look=[(0, (0, -3, 1.5)), (2.0, (0, -3, 1.5)), (2.3, (-1.1, -1.35, 1.35)), (3.5, (-1.1, -1.35, 1.35)), (3.8, (0, -3, 1.5)), (5.05, (0, -3, 1.5)), (5.6, (-.6, .4, 1.2)), (8.4, (-.6, .4, 1.2))])
    def hnd(t, sg):
        a = V((.62 + sg * (.40 + .06 * math.sin(bt(t))), -.38, 1.60 + .20 * math.sin(bt(t) + (0 if sg > 0 else math.pi))))
        b = V((.62 + .30, -.32, .98)) if sg > 0 else V((.62 - .50, -.34 + .06 * math.sin(2 * bt(t)), 1.24 + .05 * math.sin(2 * bt(t))))
        u = math.sin(bt(st8(t))) * sg; c = V((.62 + sg * .40, -.52, 1.16 + .30 * u)); p = a * A(t) + b * B(t) + c * C(t) + V((sg * .20, -.14, 0)) * 4 * B(t) * (1 - B(t))      # swing out around the shoulder
        fr = V((.62 + sg * .36, -.44, 1.52 if sg < 0 else 1.18)); q = ease((t - 5.0) / .12); return tuple(p * (1 - q) + fr * q)
    def hd(t, sg):
        d = V((sg * .15, 0, 1)) * A(t) + (V((-sg * .3, -.2, -1)) if sg > 0 else V((-1, .25, .05))) * B(t) + V((0, -.35, 1 if math.sin(bt(st8(t))) * sg > 0 else -1)) * C(t); q = ease((t - 5.0) / .12); return tuple((d.normalized() if d.length > .05 else V((0, -1, 0))) * (1 - q) + V((sg * .1, -.25, 1)) * q)
    for sd, sg in (('l', 1), ('r', -1)): t1 = 6.0 if sg > 0 else 6.9; h.hands(sd, [(t, hnd(t, sg), hd(t, sg), (0, -1, .1)) for t in np.arange(0, t1, .0625)] + [(t1 + (.9 if sg > 0 else 1.5), None)], curl=[(0, .85), (1.9, .85), (2.2, .75), (3.6, .75), (3.8, .15), (5, .15), (6, .3), (7.4, .16)], point=[(2.0, 0), (2.2, 1 if sg < 0 else 0), (3.55, 1 if sg < 0 else 0), (3.75, 0)], pole=(sg * .75, 1.0, -.35))
    m.set(look=[(0, (0, -3.8, 1.5)), (1.2, (0, -3.8, 1.5)), (1.9, (.6, -.3, 1.5)), (6.6, (.6, -.3, 1.5)), (7.6, (.6, -.3, 1.5)), (8.4, (-.5, -.9, .7))], lean=[(0, 14), (1.2, 14), (2.2, -4), (2.45, -4), (2.75, -13), (3.6, -10), (10, -10)], nod=[(1.0, 0), (1.5, 12), (2.2, 0), (7.8, 0), (8.6, 8)]); c1 = pads(st, m, -.62, .10, 'white', z=.72, wob_=.1); m.say(vo('m13'), 5.2); h.say(vo('h11'), 6.7); m.expr(smile=[(0, 0), (2.2, .2), (3.6, .8), (6.4, .6), (8.4, .6), (9.2, 1)], browUp=[(2.2, 0), (2.5, .9), (3.5, .6), (3.9, 0)], browIn=[(0, .6), (2.4, .1), (4.6, .1), (5.2, .8), (7, .2)], blinkL=[(8.0, 0), (8.6, .75)], blinkR=[(8.0, 0), (8.6, .75)], open=[(0, .3), (1.2, 0)]); h.expr(happy=[(0, 1), (5.0, 1), (5.15, 0), (8.5, 0), (8.7, 1)], wide=[(5.0, 0), (5.15, 1), (6.4, .3), (7, 0)], smile=[(0, 1), (5.0, 1), (5.2, .15), (6.6, .4), (8.4, .5), (8.7, 1)]); st.bake(); padobj(st, c1, 'white', lambda t: 0); p = padobj(st, lambda t: V((1.05, -1.15, .405)), 'orange', lambda t: 0); st.area((-.5, -2.6, 2.6), (0, .3, 1.1), 14, 1.4, (1, .75, .65)); st.cam([(0, (.35, -3.15, 1.12), (.04, .4, .94), 30), (10, (.18, -2.85, 1.16), (.04, .4, 1.0), 33)], fstop=2.8, focus=[(0, (0, .1, 1.2))]); st.expo = .35
# ------------------------------------------------------------------------------ the glass case, night
CS = V((-5.6, 9, .94))
def kidart(st, loc, rz=0, rx=0, w=.15, frame=False):
    """the child's drawing (private picture in the assets folder; without it nothing is shown)"""
    f = ASSETS + '/screens/kidart.png'
    if not os.path.exists(f): return
    from robot import simple
    h = w * 4 / 3; m = simple('KidArt', color=(.9, .88, .82), rough=.9); nt = m.node_tree; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(f, check_existing=True); b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.links.new(tx.outputs[0], b.inputs['Base Color'])
    me = bpy.data.meshes.new('KidArt'); me.from_pydata([(-w/2, 0, 0), (w/2, 0, 0), (w/2, 0, h), (-w/2, 0, h)], [], [[0, 1, 2, 3]]); uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m); o = bpy.data.objects.new('KidArt', me); st.sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (math.radians(rx), 0, math.radians(rz))
    if frame:
        e = .009; fm = simple('KidArtFrame', color=(.16, .08, .04), rough=.5)
        for c, z_ in (((0, .004, -e / 2), (w + 2 * e, .010, e)), ((0, .004, h + e / 2), (w + 2 * e, .010, e)), ((-w / 2 - e / 2, .004, h / 2), (e, .010, h)), ((w / 2 + e / 2, .004, h / 2), (e, .010, h))): bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; q.name = 'KidArtF'; q.scale = z_; q.location = c; q.data.materials.append(fm); q.parent = o
    return o
def night_lab(st, k=.05, up=(3.4, 3.4), spot=6.5): looks.lab(st, 'night', key=k); p = proto_at(st, tuple(CS), 0); kidart(st, tuple(CS + V((.225, .10, .012))), -10, -8, .17, True); st.spot(tuple(CS + V((0, -.25, .60))), tuple(CS + V((0, -.02, .1))), spot, 95, (1, .74, .46), .05); [setattr(st.area(tuple(CS + V((x, -.30, .10))), tuple(CS + V((x, -1.0, .64))), e, .30, (1, .76, .50)), 'visible_glossy', False) for x, e in zip((-.24, .24), up)]; st.area((-8.2, 9.6, 3.0), (-5.5, 8, 1.5), 26, 1.4, (.50, .66, 1)); return p
PROTO = ('ProtoBody', 'ProtoTorso', 'tv0', 'ProtoHead', 'ProtoHeadM', 'ProtoEye', 'ProtoMouth', 'ProtoUp', 'ProtoFo', 'ProtoNoteM', 'tone day')
def clear(*names):
    """things the lens looks through or past: still light the scene, but are not drawn (glass in front of a face ruins the denoiser's guide layers)"""
    for o in bpy.data.objects:
        if o.name.split('.')[0] in names: o.visible_camera = False
def dim_near(t0, t1, k):
    """a hand raised a few centimetres from the showcase lamps would burn out: they come up only once it is lowered"""
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'AREA' and abs(o.location.y - (CS.y - .30)) < .01 and abs(abs(o.location.x - CS.x) - .24) < .01:
            e = o.data.energy; animate(o.data, 'energy', None, lambda t, e=e, q=(k if o.location.x > CS.x else .5 + k / 2): e * (q + (1 - q) * ease((t - t0) / (t1 - t0))), 5); print('DIM', o.name, e)
def noglare():
    """window pane without its few per cent of reflection, which only turns into coloured noise at night"""
    nt = bpy.data.objects['GGlass'].data.materials[0].node_tree
    for n in nt.nodes:
        if n.type == 'MIX_SHADER': [nt.links.remove(l) for l in list(n.inputs[0].links)]; n.inputs[0].default_value = 0
def no_posts():
    """two-shot through the showcase: its corner posts would cut the two of them in half, so they are left out"""
    import bmesh
    for o in bpy.data.objects:
        if o.name.split('.')[0] != 'Case' or o.type != 'MESH': continue
        bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world; seen = set(); kill = []
        for v in bm.verts:
            if v in seen: continue
            st_, isl = [v], []; seen.add(v)
            while st_:
                q = st_.pop(); isl.append(q)
                for e in q.link_edges:
                    w = e.other_vert(q)
                    if w not in seen: seen.add(w); st_.append(w)
            P = [M @ q.co for q in isl]; zs = [p.z for p in P]; xs = [p.x for p in P]
            if max(zs) - min(zs) > .8 and max(xs) - min(xs) < .08 and abs(abs(sum(xs) / len(xs) + 5.6) - .4) < .05: kill += isl
        print('POSTS', len(kill)); bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
@shot('19a', 6, 1)
def s19a(st):
    p = night_lab(st, .055); proto_face(p, lambda t: (1, 0), 6); m = st.cast('Man'); m.walk([(-2.2, 4.4), (-4.4, 6.6), (-5.45, 7.85)], 0, 5.3, .60, soft=.2); m.set(look=(-5.6, 9, 1.2)); st.bake(); st.area((-7.6, 6, 3.2), (-5, 8, 1.2), 5, 1.5, (.5, .66, 1)); st.cam([(0, (-6.85, 5.2, 1.60), (-5.15, 8.7, 1.32), 32), (6, (-6.60, 6.25, 1.48), (-5.40, 8.9, 1.30), 34)], fstop=2.2, focus=[(0, (-5.6, 8.9, 1.2))]); st.expo = .9
@shot('19b', 4, 1)
def s19b(st):
    """over the shoulder of the little robot: the man recognises it, breathes in, and only then smiles"""
    p = night_lab(st, up=(.9, 3.1)); clear('CaseGlass'); proto_face(p, lambda t: (1, 0), 4); m = st.cast('Man'); m.set(pos=(-5.50, 8.05, 0), yaw=172, look=[(0, tuple(CS + V((0, 0, .16)))), (1.6, tuple(CS + V((0, 0, .16)))), (2.6, tuple(CS + V((0, 0, .26))))], lean=[(0, 7), (1.0, 7), (2.4, 12)], tilt=[(0, 0), (1.2, 0), (2.4, 7)], breath=[(0, 1), (.9, 2.2), (2.2, 1)], shrugl=[(.5, 0), (1.3, .35), (2.3, 0)], shrugr=[(.5, 0), (1.3, .35), (2.3, 0)]); m.eyes_only = Track(.6)
    m.expr(smile=[(0, 0), (1.7, .05), (2.9, .95)], browIn=[(0, .1), (1.0, .55), (3.2, .4)], browUp=[(.6, 0), (1.3, .7), (2.8, .3)], part=[(.6, 0), (1.2, .35), (2.0, 0)], eyewide=[(.6, 0), (1.2, .35), (2.2, 0)]); m.blinks = [.45, 2.0]; st.bake(); st.area((-6.9, 8.3, 2.2), (-5.5, 8.1, 1.6), 8, .6, (.55, .7, 1)); st.cam([(0, (-5.96, 9.78, 1.27), (-5.46, 8.3, 1.45), 44), (4, (-5.91, 9.72, 1.28), (-5.45, 8.3, 1.46), 46.5)], fstop=1.8, focus=[(0, (-5.52, 8.2, 1.58))]); st.expo = .9
@shot('20', 10, 1)
def s20(st):
    """both seen from behind, the lit prototype between them: the same picture the sky will repeat in 26"""
    p = night_lab(st, spot=13); proto_face(p, lambda t: (1, 0), 10); c = CS + V((0, 0, .2)); m = st.cast('Man'); h = st.cast('HAMUDI')
    m.set(pos=(-6.16, 7.95, 0), yaw=[(0, 172), (4.6, 172), (5.4, 160), (7.4, 160), (8.2, 172)], look=[(0, tuple(c)), (4.4, tuple(c)), (5.0, (-5.0, 8.0, 1.50)), (7.4, (-5.0, 8.0, 1.50)), (8.0, tuple(c))], lean=5, nod=[(7.2, 0), (7.6, 6), (8, 0)])
    h.walk([(-3.3, 6.2), (-4.98, 7.92)], 0, 2.9, .5, soft=.35); h.set(yaw=[(2.0, 0), (2.9, 40), (4.6, 40), (5.4, 58), (8.4, 58), (9.2, 42)], look=[(0, tuple(c)), (4.2, tuple(c)), (5.4, (-6.1, 8.0, 1.6)), (8.6, (-6.1, 8.0, 1.6)), (9.2, tuple(c))], lean=[(2.4, 0), (3.4, 7)], tilt=[(2.8, 0), (3.6, -9), (6, 4)])
    h.say(vo('h12'), 2.9); m.say(vo('m14'), 5.0); m.expr(smile=[(0, .2), (5, .3), (6.5, .7), (9.5, .5)], browUp=[(5, 0), (5.6, .6), (6.6, 0)]); h.expr(wide=[(2.8, 0), (3.2, .5), (4.6, 0)], smile=[(0, .3), (6, .3), (8.8, 0)], sad=[(8.2, 0), (8.9, .45)]); st.bake()
    st.area((-8.0, 7.0, 2.6), (-6.1, 8, 1.4), 9, 1.2, (.55, .7, 1)); st.area((-3.4, 7.0, 2.5), (-5.1, 8, 1.3), 6, 1.2, (.55, .7, 1))
    st.cam([(0, (-5.60, 5.15, 1.44), (-5.58, 9, 1.28), 40), (10, (-5.58, 5.65, 1.42), (-5.58, 9, 1.26), 42)], fstop=4.0, focus=[(0, (-5.6, 8.6, 1.2))]); st.expo = .9
@shot('21a', 4, 1)
def s21a(st):
    p = night_lab(st); clear('CaseGlass'); proto_face(p, lambda t: (1, 0), 4); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-5.92, 8.02, 0), yaw=172, look=tuple(CS + V((0, 0, .2)))); h.set(pos=(-5.08, 7.98, 0), yaw=188, look=[(0, tuple(CS + V((0, 0, .02)))), (.6, tuple(CS + V((0, 0, .02)))), (1.3, (-5.9, 8.1, 1.62))], tilt=[(.6, 0), (1.6, 5), (2.3, 5), (3.1, -6)]); h.expr(sad=[(0, .45), (2.2, .5), (3.0, .3)], wide=[(2.2, 0), (2.9, .6)], smile=0); h.say(vo('h13'), 1.2); st.bake(); st.area((-3.9, 8.9, 2.3), (-5.2, 8, 1.5), 4.0, .8, (.55, .7, 1)); st.cam([(0, (-5.62, 9.32, 1.50), (-5.08, 8.0, 1.49), 50), (4, (-5.60, 9.24, 1.50), (-5.08, 8.0, 1.50), 53)], fstop=1.8, focus=[(0, (-5.10, 8.1, 1.51))]); st.expo = .9
@shot('21b', 6, 1)
def s21b(st):
    p = night_lab(st, up=(1.4, 3.6)); clear('CaseGlass'); proto_face(p, lambda t: (1, 0), 6); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-5.92, 8.02, 0), yaw=164, look=[(0, (-5.25, 8.50, 1.52)), (.9, (-5.25, 8.50, 1.52)), (1.6, tuple(CS + V((0, 0, .30)))), (3.6, tuple(CS + V((0, 0, .30)))), (4.4, (-5.25, 8.50, 1.52))], tilt=[(3.6, 0), (4.8, 5)]); h.set(pos=(-5.08, 7.98, 0), yaw=188, look=(-5.9, 8.1, 1.62)); m.say(vo('m15'), 1.7); m.expr(smile=[(0, .10), (2.2, .10), (3.6, .25), (5.2, .95)], browIn=[(1, .2), (2.8, .7), (5, .5)], browUp=[(1.7, 0), (2.05, .8), (2.6, .1), (2.85, .1), (3.15, 1.15), (3.7, .3), (4.3, .1), (5, .5)]); m.blinks = [1.5, 4.1]; m.eyes_only = Track([(1.2, .35), (1.8, .7), (3.8, .7), (4.4, .35)]); st.bake(); st.area((-6.95, 8.5, 2.2), (-5.9, 8, 1.6), 8, .6, (.55, .7, 1)); st.cam([(0, (-5.42, 9.28, 1.56), (-5.90, 8.08, 1.57), 54), (6, (-5.46, 9.12, 1.57), (-5.90, 8.08, 1.585), 58)], fstop=1.8, focus=[(0, (-5.86, 8.17, 1.61))]); st.expo = .9
@shot('22a', 5, 1)
def s22a(st):
    p = night_lab(st); proto_face(p, lambda t: (1, 1) if t > 3.45 or 3.2 < t < 3.3 else (1, 0), 5); l = st.point(tuple(CS + V((0, -.16, .28))), 0, (.35, .9, 1), .03); animate(l.data, 'energy', 0, lambda t: .30 if t > 3.45 or 3.2 < t < 3.3 else 0, 5); l.visible_glossy = False; up_ = lambda t: .38 * ease((t - 3.62) / .22) + .62 * ease((t - 3.98) / .30); animate(p['ProtoArm'], 'rotation_euler', 1, lambda t: math.radians(-78 * up_(t)), 5); animate(p['ProtoFore'], 'rotation_euler', 1, lambda t: -math.radians(12 + 50 * up_(t) + 16 * ease((t - 4.2) / .1) * math.sin((t - 4.25) * 12)), 5); h = st.cast('HAMUDI'); h.set(pos=(-5.62, 8.02, 0), yaw=180, look=tuple(CS + V((0, 0, .2))), lean=6); h.hands('l', [(0, (-5.62, 8.40, 1.02), (0, .5, .8), (0, 1, .1)), (2.0, (-5.42, 8.525, 1.115), (0, .02, 1), (0, 1, 0)), (5, (-5.42, 8.525, 1.115), (0, .02, 1), (0, 1, 0))], curl=[(0, .3), (1.8, .03)], pole=(.8, .4, -1)); 
    h.hand['l'] = [(a, (b[0] + (0 if a else -.0), b[1], b[2]), c, d) for a, b, c, d in h.hand['l']]; st.bake(); st.area((-6.6, 8.2, 1.9), (-5.5, 8.6, 1.2), 2.4, .5, (.6, .74, 1)); st.cam([(0, (-5.98, 8.02, 1.40), (-5.52, 8.75, 1.18), 48), (5, (-5.90, 8.06, 1.36), (-5.50, 8.75, 1.18), 52)], fstop=2.2, focus=[(0, (-5.45, 8.6, 1.18)), (1.5, (-5.45, 8.6, 1.18)), (2.5, (-5.56, 8.93, 1.18))]); st.expo = .9
@shot('22b', 5, 1)
def s22b(st):
    """the faces of the two, lit by the smile that has just come on"""
    p = night_lab(st, up=(1.6, 3.0)); clear('CaseGlass', *PROTO); c = CS + V((0, 0, .2)); proto_face(p, lambda t: (1, 1), 5); l = st.point(tuple(CS + V((0, -.16, .28))), .8, (.35, .9, 1), .05); l.visible_glossy = False; h = st.cast('HAMUDI'); m = st.cast('Man')
    m.set(pos=(-5.99, 7.9, 0), yaw=[(0, 170), (1.6, 170), (2.4, 162)], look=[(0, tuple(c)), (1.7, tuple(c)), (2.3, (-5.48, 8.42, 1.5))], tilt=[(2, 0), (3, 4)]); m.expr(smile=[(0, .35), (1.2, .6), (3.2, 1)], browUp=[(.2, .5), (1.2, .1)], eyewide=[(.2, .4), (1.0, 0)])
    h.set(pos=(-5.36, 8.02, 0), yaw=184, look=[(0, tuple(c)), (2.3, tuple(c)), (3.2, (-5.95, 8.3, 1.62))], lean=[(0, 6), (1.2, 11), (2.6, 8)], tilt=[(.3, 0), (1.1, 9), (2.6, 9), (3.2, -5)]); h.expr(wide=[(0, 1), (1.0, .8), (1.7, .2)], smile=[(0, .55), (1.0, 1)], happy=[(1.9, 0), (2.2, 1), (2.5, 1), (2.7, 0), (3.3, 0), (3.6, 1)]); h.blinks = [.9]; h.hands('l', [(0, (-5.42, 8.525, 1.145), (0, .02, 1), (0, 1, 0)), (.5, (-5.42, 8.525, 1.145), (0, .02, 1), (0, 1, 0)), (1.7, None)], curl=[(0, .03), (.5, .03), (1.5, .28)], pole=(.8, .4, -1)); st.bake()
    dim_near(.7, 1.9, .10)
    st.area((-3.9, 8.9, 2.3), (-5.4, 8, 1.5), 3.2, .8, (.55, .7, 1)); st.cam([(0, (-5.63, 9.75, 1.42), (-5.64, 8.3, 1.44), 42), (5, (-5.62, 9.58, 1.44), (-5.64, 8.3, 1.46), 44)], fstop=2.2, focus=[(0, (-5.6, 8.15, 1.5))]); st.expo = .9
# ------------------------------------------------------------------------------ terrace
def terr(st, tm='dusk', h=.7): looks.ext(st, tm, h)
DZ = -.09
def tab():
    M = kit.mats(); r0 = kit.empty('Tab'); kit.part('TabB', lambda r: (r.box((0, 0, 0), (.22, .012, .15), M['black'], '', .005), r.box((0, -.0068, 0), (.205, .001, .135), robot.simple('TabS', color=(.01, .02, .03), rough=.1), '', 0), r.cyl((0, -.0070, 0), (0, -.0082, 0), .034, robot.emissive('BtnO', (1, .42, .08), 1.6), '', 32)), r0); return r0
@shot('23a', 6, 1)
def s23a(st):
    terr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.50, 10.35, DZ), yaw=[(0, 186), (6, 176)], look=[(0, (-40, 200, 10)), (3.6, (-40, 200, 10)), (4.3, (.5, 10.6, 1.4))]); h.set(pos=(.52, 10.30, DZ), yaw=176, look=[(0, (-30, 200, 6)), (1.0, (-30, 200, 6)), (1.6, (-.5, 10.5, 1.55)), (3.0, (-.5, 10.5, 1.55)), (3.6, (-20, 100, 0))]); h.say(vo('h14'), 1.2); h.expr(smile=1); m.say(vo('m16'), 4.3); m.hands('l', [(0, (-.72, 11.02, .925), (.2, 1, 0), (0, 0, -1))], curl=.35); st.bake(); st.cam([(0, (1.35, 6.4, 1.40), (-1.2, 22, 2.2), 27), (6, (.75, 7.2, 1.36), (-1.0, 22, 2.3), 29)], fstop=4, focus=[(0, (0, 10.3, 1.4))])
@shot('23b', 4, 1)
def s23b(st):
    terr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.50, 10.35, DZ), yaw=120, look=(.45, 10.5, 1.42)); h.set(pos=(.42, 10.40, DZ), yaw=-128 + 180 + 190, look=[(0, (-.25, 10.75, 1.12)), (1.0, (-.25, 10.75, 1.12)), (1.5, (-.5, 10.45, 1.55)), (4, (-.5, 10.45, 1.55))], tilt=[(1, 0), (2.0, 8)]); m.hands('r', [(0, (-.17, 10.60, 1.10), (.6, .6, .2), (.2, 0, 1))], curl=.35); h.hands('l', [(1.6, None), (2.4, (.22, 10.72, 1.20), (-.2, -.3, 1), (-.3, -.7, 0))], curl=.1, point=0); h.say(vo('h15'), 1.6); h.expr(wide=[(.9, 0), (1.3, 1)], smile=[(0, .8), (1.2, 0), (2.6, 1)]); m.expr(smile=.8); st.bake(); t = tab(); carry(st, t, m, 'r', (.10, .03, 0), (-60, 0, 60)); st.area((1.5, 12.0, 2.4), (.2, 10.4, 1.4), 16, 1.0, (1, .62, .42)); st.cam([(0, (-.98, 11.42, 1.45), (.36, 10.42, 1.38), 48), (4, (-.90, 11.36, 1.45), (.36, 10.42, 1.40), 51)], fstop=2.0, focus=[(0, (.36, 10.48, 1.45))])
@shot('24a', 4, 1)
def s24a(st):
    terr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.42, 10.25, DZ), yaw=160, look=(.0, 10.7, 1.1), lean=5); h.set(pos=(.48, 10.25, DZ), yaw=200, look=[(0, (.02, 10.7, 1.1)), (2.7, (.02, 10.7, 1.1)), (3.2, (0, 14, 3))], lean=7); B = V((.02, 10.66, 1.10)); m.hands('r', [(0, (-.02, 10.52, 1.030), (.35, .9, -.06), (0, 0, 1))], curl=.0, pole=(-.6, .5, -1)); h.hands('l', [(0, (.30, 10.55, 1.42), (-.6, .3, -.6), (-.3, .2, -.9)), (1.6, (.125, 10.59, 1.30), (-.45, .35, -.75), (-.6, 0, -.5)), (2.1, (.110, 10.602, 1.250), (-.45, .35, -.75), (-.6, 0, -.5)), (2.45, (.125, 10.59, 1.30), (-.45, .35, -.75), (-.6, 0, -.5)), (4, (.30, 10.5, 1.40), (-.5, .4, -.3), (-.5, 0, -.8))], curl=.5, point=1, pole=(.7, .3, -.6)); st.bake(); t = tab(); t.location = tuple(B); t.rotation_euler = (math.radians(-82), 0, math.radians(0)); W = m.world['hand_r']; animate(t, 'location', None, lambda q: tuple(B + (W[min(96, int(round(q * 24)))][0] - W[0][0])), 4); l = st.point(tuple(B + V((0, 0, .08))), 0, (1, .5, .15), .03); animate(l.data, 'energy', 0, lambda q: .25 + 2.4 * ease((q - 2.05) / .12) * (1 - .6 * ease((q - 2.3) / 1)), 4); st.area((1.3, 12.0, 2.3), (0, 10.5, 1.1), 13, .9, (1, .62, .42)); st.cam([(0, (-.38, 11.42, 1.62), (.05, 10.60, 1.13), 48), (4, (-.30, 11.36, 1.56), (.06, 10.60, 1.15), 52)], fstop=2.5, focus=[(0, (.05, 10.64, 1.12))], shake=.25)
def ff_deck(st, n=26, t0=0):
    kit.mats(); import swarm
    for i in range(n):
        f, rot, P = kit.firefly(f'D{i}'); f.scale = (1.5,) * 3
@shot('24b', 6, 1, swarm=dict(t0=0))
def s24b(st):
    terr(st, 'dusk', .5); m = st.cast('Man'); h = st.cast('HAMUDI'); u = lambda t: (-2 + t * .5, 9 + t * 3.2, 1.2 + 1.55 * t ** 1.1); m.set(pos=(-.55, 10.05, DZ), yaw=176, look=[(0, (-.5, 8.5, .4)), (1, (-.5, 12, 2)), (6, (-2, 30, 14))]); h.set(pos=(.50, 10.0, DZ), yaw=184, look=[(0, (.0, 8.5, .4)), (1, (0, 12, 2)), (6, (-2, 30, 13))]); st.bake(); l = st.point((0, 7.5, .6), 0, (1, .62, .28), .6); animate(l.data, 'energy', 0, lambda t: 6 * ease((t - .2) / .8) + 260 * ease((t - 2.4) / 2.6), 6); animate(l, 'location', None, lambda t: (0, 7.6 + .25 * t, .5 + 2.2 * ease((t - 2.4) / 3.6)), 6); st.cam([(0, (.55, 4.9, 1.25), (-.6, 14, 2.0), 25), (6, (.30, 5.2, 1.10), (-1.2, 14, 4.6), 23)], fstop=0)
@shot('25', 10, 1, swarm=dict(t0=6))
def s25(st):
    terr(st, 'dusk', 1.0); l = st.point((0, 11, 5), 2600, (1, .62, .28), 2.0); st.cam([(0, (74, 118, 2), (0, 40, 6), 26), (10, (92, 176, 34), (-4, 70, 16), 26)], fstop=0, shake=.4)
@shot('26', 10, 1, swarm=dict(t0=16, form=(-.5, 4.3)))
def s26(st):
    terr(st, 'dusk', .35); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-1.02, 10.25, DZ), yaw=182, look=[(0, (-6, 150, 22)), (3.2, (-6, 150, 52)), (6.95, (-6, 150, 52)), (7.75, (.85, 10.2, 1.45)), (8.6, (.85, 10.2, 1.45)), (9.5, (-6, 150, 52))], side=[(0, 2), (3, -2), (6.5, -1), (8, 3)], shift=[(0, .02), (4, -.025), (8, .02)], breath=1.6); h.set(pos=(.98, 10.2, DZ), yaw=184, look=[(0, (-6, 150, 22)), (3.2, (-6, 150, 52))], tilt=[(4, 0), (5.6, 7), (8, -6), (9.6, 7)], side=[(5.8, 0), (6.9, 4), (8.2, -3), (9.6, 4)], lean=[(6, 0), (7, -3)]); h.hands('l', [(5.8, None), (6.7, (.50 + .10, 10.44, 1.66), (.25, .1, 1), (0, 1, 0))] + [(7.0 + .3125 * i, (.50 + (.14 if i % 2 else -.05), 10.44, 1.67 if i % 2 else 1.63), (.55 if i % 2 else -.35, .1, 1), (0, 1, 0)) for i in range(11)], curl=.06); st.bake(); l = st.point((-6, 150, 38), 90000, (1, .66, .34), 12); l.visible_glossy = False; a = st.area((-1, 14, 6), (0, 10, 1.4), 70, 4, (1, .66, .34)); st.cam([(0, (.45, 6.3, 1.02), (-2.0, 60, 15.5), 25), (10, (.20, 7.0, 1.05), (-2.2, 60, 18.0), 27)], fstop=0)
def refl(st, c, n=170, seed=2):
    """real emissive dots behind the camera so visor + glasses truly reflect the swarm picture"""
    import swarm; P, b, hot = swarm.state(40, 1, 2.0); m = emissive_('RF', (1, .62, .28), 26); idx = np.random.default_rng(seed).choice(4000, n * 4, replace=False); v, f = [], []; me0 = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; F0 = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
    for i in idx: o = len(v); q = V(c) + (V(P[i]) - V(tuple(swarm.C))) * .035; v += [tuple(q + V(k) * .022) for k in me0]; f += [[a + o for a in t] for t in F0]
    o = human.new_mesh('Refl', v, f, m, False); return o
def pane(st, src, cam, y=3.72, e=2.2):
    """the light figure as the window behind shows it: drawn on the pane itself, because a real 5 % reflection is only noise at our sample count"""
    import swarm; P, b, hot = swarm.state(40, 1, 2.0); cam = V(cam); idx = np.random.default_rng(4).choice(4000, 2600, replace=False); clear('HouseGl'); src.visible_glossy = True; F0 = [[0, 1, 2, 3]]
    for key, col, w in ((0, (1, .62, .28), 1), (1, (.42, .86, 1), 1.6), (2, (1, .42, .16), 1.3)):
        v, f = [], []
        for i in idx:
            if int(hot[i]) != key: continue
            q = V((-.7, 14.2, 2.15)) + (V(P[i]) - V(tuple(swarm.C))) * .035; q.y = 2 * 3.9 - q.y; k = (y - cam.y) / (q.y - cam.y); q = cam + (q - cam) * k; r = .010; o = len(v); v += [(q.x - r, y, q.z), (q.x, y, q.z - r), (q.x + r, y, q.z), (q.x, y, q.z + r)]; f.append([o, o + 1, o + 2, o + 3])
        if v: human.new_mesh(f'Pane{key}', v, f, emissive_(f'PN{key}', col, e * w), False)
@shot('27a', 5, 1, swarm=None)
def s27a(st):
    terr(st, 'dusk', .4); h = st.cast('HAMUDI'); h.set(pos=(.50, 10.2, DZ), yaw=182, look=[(0, (-.2, 16, 2.6)), (5, (-.2, 16, 2.7))], tilt=[(0, 0), (2.2, 7)]); m = st.cast('Man'); m.set(pos=(-.55, 10.05, DZ), yaw=182, look=[(0, (-1, 16, 2.6)), (3.2, (-1, 16, 2.6)), (4.0, (.5, 10.4, 1.45))]); m.expr(smile=.8); h.expr(wide=[(0, .6), (1.2, 1), (3.4, .4)], smile=[(1.4, 0), (3.6, 1)]); h.blinks = [1.0, 3.3]; h.say(vo('h16'), 1.7); st.bake(); refl(st, (.35, 14.2, 2.15)); l = st.area((.0, 13.8, 2.4), (.2, 10.2, 1.4), 40, 1.8, (1, .66, .34)); l.visible_glossy = False; st.cam([(0, (.02, 11.62, 1.40), (.42, 10.2, 1.41), 50), (5, (.05, 11.52, 1.40), (.42, 10.2, 1.42), 53)], fstop=1.8, focus=[(0, (.46, 10.32, 1.43))])
@shot('27b', 5, 1, swarm=None)
def s27b(st):
    terr(st, 'dusk', .4); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.55, 10.2, DZ), yaw=176, look=[(0, (-1.2, 16, 2.6)), (.9, (-1.2, 16, 2.6)), (1.6, (.45, 10.45, 1.43)), (3.4, (.45, 10.45, 1.43)), (4.2, (-1.2, 16, 2.6))]); h.set(pos=(.50, 10.0, DZ), yaw=182, look=(-.2, 16, 2.6)); h.expr(smile=1, happy=1); m.say(vo('m17'), 1.4); m.expr(smile=[(0, .5), (2.8, .9)], browIn=[(0, .45), (3, .7)], eyewide=.15); m.blinks = [.7, 3.6]; st.bake(); r_ = refl(st, (-.7, 14.2, 2.15)); pane(st, r_, (-.12, 11.62, 1.46)); led = bpy.data.materials['LedWhite'].node_tree.nodes; [setattr(n.inputs['Emission Strength'], 'default_value', 2.2) for n in led if 'Emission Strength' in n.inputs]; [setattr(n.inputs['Strength'], 'default_value', 2.2) for n in led if n.type == 'EMISSION']; l = st.area((-.6, 13.8, 2.4), (-.5, 10.2, 1.5), 40, 1.8, (1, .66, .34)); l.visible_glossy = False; st.cam([(0, (-.10, 11.68, 1.46), (-.46, 10.2, 1.47), 50), (5, (-.14, 11.56, 1.46), (-.46, 10.2, 1.48), 53)], fstop=1.8, focus=[(0, (-.52, 10.34, 1.52))])
@shot('28', 10, 1, swarm=dict(t0=40, stars=1))
def s28(st):
    terr(st, 'night', .35); m = st.cast('Man'); h = st.cast('HAMUDI')
    for o in bpy.data.objects:
        if o.name == 'Stack.004': o.hide_render = True      # sea stack that read as a second person beside him
    for a, x in ((m, -3.86), (h, -2.95)): a.set(pos=(x, 9.62, DZ), yaw=180, crouch=a.hip0.z - .012 - (.40 + .09 + (.06 if a.kind == 'human' else .075))); a.feet = {'l': (x - .13, 10.10, DZ, 186), 'r': (x + .13, 10.10, DZ, 174)}
    m.set(look=[(0, (-10, 100, 30)), (2.6, (-10, 100, 30)), (6.6, (-10, 100, 40)), (7.3, (-3.0, 9.9, 1.02)), (10, (-3.0, 9.9, 1.02))], lean=[(0, 8), (4, 4)]); h.set(look=[(0, (-10, 100, 30)), (.3, (-10, 100, 30)), (.9, (-3.85, 9.8, 1.12)), (2.8, (-3.85, 9.8, 1.12)), (3.6, (-10, 100, 35)), (8.2, (-10, 100, 35)), (8.9, (-3.85, 9.8, 1.12))], lean=5, tilt=[(8.6, 0), (9.4, -9)], side=[(8.8, 0), (10, 5)])
    m.hands('r', [(0, (-3.62, 9.96, .53), (-.5, .9, -.1), (0, 0, -1))], curl=.2); m.hands('l', [(0, (-4.10, 9.96, .53), (.5, .9, -.1), (0, 0, -1))], curl=.2); h.hands('r', [(0, (-2.78, 9.98, .50), (-.3, .9, -.1), (0, 0, -1))], curl=.15); h.hands('l', [(0, (-3.13, 9.98, .50), (.3, .9, -.1), (0, 0, -1))], curl=.15); h.say(vo('h17'), .6); m.say(vo('m18'), 3.0); m.say(vo('m19'), 7.4); h.expr(smile=1, happy=[(9.0, 0), (9.4, 1)]); m.expr(smile=[(3, .2), (8.4, .9)], browIn=[(6.6, 0), (7.6, .5)]); st.bake(); st.area((-6.0, 13.2, 3.0), (-3.4, 9.6, .9), 16, 2.0, (1, .66, .36)); st.area((-3.4, 6.2, 2.7), (-3.4, 9.6, .8), 11, 2.0, (.5, .65, 1)); st.cam([(0, (-1.55, 7.05, 1.10), (-4.6, 13.2, 1.55), 30), (10, (-2.05, 7.35, 1.05), (-4.5, 13.2, 1.62), 32)], fstop=0); st.expo = .5
# ------------------------------------------------------------------------------ the second photo
def selfie2(st, dur, t_up=2.2):
    looks.lounge(st, 'night', lamps=1.5, fill=1.0); m = st.cast('Man'); h = st.cast('HAMUDI'); X, Y = -3.92, -1.50; vx = -4.992 - (X + 4.992)     # facing -x toward the west mirror
    m.set(pos=(X, Y, 0), yaw=-90, look=[(0, (-4.99, -1.2, 1.2)), (1.2, (vx, Y, 1.56))]); m.hands('r', [(.2, None), (t_up, (X - .42, Y + .085, 1.27), (-.05, -1, .22), (1, 0, -.1))], curl=.38, pole=(-.35, .5, -1)); return m, h, X, Y, vx
def phone_at(st, m, X, Y, t_up):
    ph = mk(st, kit.phone); d, n, _ = m.hf['r']; W = m.world['hand_r']; N_ = len(W) - 1
    animate(ph, 'location', None, lambda t: tuple(W[min(N_, int(round(t * 24)))][0] + W[min(N_, int(round(t * 24)))][1] @ (d * .09 + n * .030) + V((0, 0, .035 * ease((t - .2) / (t_up - .2))))), st.dur); animate(ph, 'rotation_euler', None, lambda t: ((lambda k: (math.radians(-80 * (1 - k) - 4), 0, math.radians(93)))(ease((t - .2) / (t_up - .2)))), st.dur); return ph
@shot('29', 10, 1)
def s29(st):
    m, h, X, Y, vx = selfie2(st, 10); h.set(pos=[(0, (-2.2, -.2, 0)), (.1, (-2.2, -.2, 0))]); h.T['pos'] = Track((0, 0, 0)); h.walk([(-2.1, -.1), (-3.0, -.52), (-3.80, -.70)], .2, 2.7, .48); h.set(yaw=[(1.6, 0), (2.9, -15)], look=[(0, (X, Y, 1.55)), (2.6, (vx, Y, 1.5)), (4.7, (X, Y, 1.60)), (5.6, (vx, Y, 1.5)), (6.6, (vx, Y, 1.5)), (7.2, (vx, -1.35, 1.45))], side=[(5.8, 0), (7.6, -5)], lean=[(5.8, 0), (7.6, 4)], tilt=[(3, 0), (3.8, -8), (6, 0), (7.6, 6)]); h.say(vo('h18'), 3.1); m.say(vo('m20'), 5.0); h.expr(smile=1, happy=[(7.8, 0), (8.2, 1)]); m.expr(smile=[(0, .15), (4.6, .3), (6.8, .5), (8.2, 1)], browIn=[(4.8, 0), (5.6, .45), (8, .2)]); h.hands('l', [(6.6, None), (7.6, (-4.06, -1.04, 1.50), (-.05, -.1, 1), (-1, 0, 0)), (8.0, (-4.06, -1.00, 1.52), (-.05, .15, 1), (-1, 0, 0)), (8.4, (-4.06, -1.05, 1.52), (-.05, -.15, 1), (-1, 0, 0)), (8.8, (-4.06, -1.02, 1.52), (-.05, .05, 1), (-1, 0, 0))], curl=.05, pole=(.6, .4, -1)); st.bake(); phone_at(st, m, X, Y, 2.2)
    st.area((-4.6, -.6, 2.6), (X, Y + .3, 1.4), 62, 1.0, (1, .84, .68)); l = st.point((X - .47, Y, 1.50), 0, (1, 1, 1), .02); animate(l.data, 'energy', 0, lambda t: 60 * math.exp(-((t - 9.35) / .09) ** 2), 10); st.cam([(0, (-3.20, -2.45, 1.60), (-6.1, -1.36, 1.38), 30), (10, (-3.92, -2.30, 1.55), (-6.1, -1.20, 1.44), 34)], fstop=2.2, focus=[(0, (vx, Y, 1.55))]); st.expo = .5
@shot('29p', 1, 1)
def s29p(st):
    """the photograph itself, as the phone saw it: portrait frame"""
    m, h, X, Y, vx = selfie2(st, 1, .01); m.set(look=(vx, Y, 1.56)); m.hands('r', [(0, (X - .42, Y + .085, 1.27), (-.05, -1, .22), (1, 0, -.1))], curl=.38, pole=(-.35, .5, -1)); h.set(pos=(-3.80, -.70, 0), yaw=-90, look=(vx, -1.35, 1.45), side=-5, tilt=6, lean=4); h.hands('l', [(0, (-4.06, -1.02, 1.52), (-.05, .05, 1), (-1, 0, 0))], curl=.05, pole=(.6, .4, -1)); h.expr(smile=1, happy=1); m.expr(smile=1, browIn=.2); m.noblink = h.noblink = True; st.bake(); phone_at(st, m, X, Y, .201); W = m.world['hand_r']; st.area((-4.6, -.6, 2.6), (X, Y + .3, 1.4), 70, 1.0, (1, .84, .68)); st.cam([(0, (-4.40, -1.13, 1.56), (-6.1, -1.13, 1.30), 20)], fstop=0, shake=0); st.expo = .6
@shot('30a', 4, 1)
def s30a(st):
    looks.room26(st); m = st.cast('Young'); x, y = -.34, -1.02; m.set(pos=(x, y, 0), yaw=180, lean=5, look=(x + .05, y + .33, 1.28)); m.hands('r', [(0, (x + .105, y + .36, 1.36), (-.95, .25, .22), (0, -.9, .35)), (1.3, (x + .105, y + .34, 1.235), (-.95, .25, .10), (0, -.50, .87))], curl=.40, pole=(-.35, .5, -1)); st.bake(); ph = mk(st, kit.phone); im = bpy.data.images.load(ASSETS + '/screens/selfie.png'); q = kit.screen_quad(.0685, .1465, im, 1.35, 'PhS'); q.parent = ph; q.location = (0, -.0046, 0); W = m.world['hand_r']; d, n, _ = m.hf['r']; animate(ph, 'location', None, lambda t: tuple(W[min(96, int(round(t * 24)))][0] + W[min(96, int(round(t * 24)))][1] @ (d * .09 + n * .030) + V((0, 0, .035))), 4); animate(ph, 'rotation_euler', None, lambda t: (math.radians(-4 - 54 * ease(t / 1.3)), 0, 0), 4)
    C_ = V((x + .02, y + .34, 1.27)); [setattr(o, 'visible_camera', False) for o in m.obs if any(k in o.name for k in ('Brow', 'Beard', 'Lash', 'Glass', 'Stub', 'Eye', 'Strand'))]; st.cam([(0, (-.305, -.745, 1.66), (-.318, -.655, 1.31), 32), (4, (-.312, -.755, 1.63), (-.322, -.672, 1.31), 44)], fstop=2.0, focus=lambda t: tuple(V(W[min(96, int(round(t * 24)))][0]) + V((-.08, 0, .04)))); st.expo = .3
@shot('30b', 6, 1)
def s30b(st):
    looks.room26(st); m = st.cast('Young'); m.set(pos=(-.36, -1.02, 0), yaw=[(0, 180), (3.8, 180), (4.8, 150)], look=[(0, (-.3, -.65, 1.25)), (3.4, (-.3, -.65, 1.25)), (4.2, (.9, -.4, 1.0))]); m.hands('r', [(0, (-.255, -.68, 1.235), (-.95, .25, .22), (0, -.75, .6))], curl=.40, pole=(-.35, .5, -1)); m.expr(smile=[(0, .1), (4.2, .3), (5.2, .8)], browUp=[(3.8, 0), (4.4, .7)]); st.bake(); ph = mk(st, kit.phone); carry(st, ph, m, 'r', (.09, .03, 0), (-38, 0, 0)); st.point((-.34, -.72, 1.33), .10, (.7, .8, 1), .05); p = proto_at(st, (.88, -.42, .757), -28); arm = Track([(1.45, 0), (2.35, 130), (3.0, 130), (3.25, 96), (3.9, 96), (4.35, 134)]); wv = lambda t: 24 * math.sin((t - 2.35) * 9) * ease((t - 2.25) / .3) * (1 - ease((t - 2.95) / .2) * (1 - ease((t - 4.1) / .4))); animate(p['ProtoArm'], 'rotation_euler', 1, lambda t: -math.radians(arm(t)), 6); animate(p['ProtoFore'], 'rotation_euler', 1, lambda t: -math.radians(12 + .12 * arm(t) + wv(t)), 6); r_ = p['Proto']; wo = lambda t: ease((t - 3.0) / .18) * math.exp(-max(0, t - 3.18) * 2.6) * math.cos((t - 3.18) * 9.5) * 11 if t > 3.0 else 0; animate(r_, 'location', 2, lambda t: .757 + .085 * abs(math.sin(math.radians(wo(t)))), 6); animate(r_, 'rotation_euler', 1, lambda t: math.radians(wo(t)), 6); proto_face(p, lambda t: (1, 0) if t < 1.0 or 1.12 < t < 1.25 else (1, 1), 6); animate(p['ProtoHead'], 'rotation_euler', 1, lambda t: math.radians(6 * math.sin((t - 1.3) * 2.2) * ease((t - 1.3) / .5)), 6); l = st.point((.86, -.55, 1.03), 0, (.35, .9, 1), .03); animate(l.data, 'energy', 0, lambda t: .35 if t > 1.25 else 0, 6)
    st.cam([(0, (1.22, -1.32, 1.06), (.72, -.45, .955), 38), (6, (1.17, -1.24, 1.03), (.74, -.45, .955), 40)], fstop=2.2, focus=[(0, (.88, -.48, .93))]); st.expo = .35
# ------------------------------------------------------------------------------ driver
def make(id):
    d = S[id]; st = Stage(d['dur'], seed=sum(map(ord, id))); st.expo = 0; st.norim = id in ('01', '29', '29p'); d['fn'](st)
    if id in ('19a', '20'):          # film lamps must not show up as white blobs in the window
        for o in bpy.data.objects:
            if o.type == 'LIGHT': o.visible_glossy = False
    return st, d
if __name__ == '__main__':
    id, mode = sys.argv[1], sys.argv[2]; t0 = time.time(); st, d = make(id); port = id == '29p'
    w, h = (1280, 720) if not port else (468, 1000)
    outd = bool(st.sc.collection.children.get('Ext')) or any(c.name.startswith('Ext') for c in bpy.data.collections); st.setup(w, h, int(os.environ.get('SPPX', 5)) if outd else int(os.environ.get('SPP', 2)) + {'07b': 4, '14': 2, '16a': 2, '19a': 2, '19b': 2, '21a': 2, '21b': 2, '22a': 2, '22b': 2}.get(id, 0), exposure=st.expo, bounces=(4, 2, 2, 4), adaptive=.05); st.sc.cycles.adaptive_min_samples = 2; print('built', id, round(time.time() - t0, 1), flush=True)
    if mode == 'still':
        sc_ = float(os.environ.get('SCALE', 1)); st.sc.render.resolution_percentage = int(100 * sc_)
        for f in sys.argv[3].split(','): st.still(int(f), f'{SCR}/st/{id}_{int(f):03d}.png')
    else:
        out = f'{SCR}/fr/{id}'; os.makedirs(out, exist_ok=True); fr = list(range(1, int(d['dur'] * FPS) + 1, d['step'])); last = int(d['dur'] * FPS); fr += [last] if fr[-1] != last else []
        cam = []
        for f in range(1, last + 1): st.sc.frame_set(f); cam.append(np.r_[np.array(st.camera.matrix_world).ravel(), st.camera.data.lens])
        np.savez(out + '/cam.npz', cam=np.array(cam), step=d['step'], expo=st.expo); ok = st.seq(out, fr, float(os.environ.get('BUDGET', 1e9)));
        if ok and d['step'] > 1:        # quick motion: render the in-between frames too
            import subprocess; r_ = subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + '/post.py', id, 'fast'], capture_output=True, text=True); ex = [int(q) for l in r_.stdout.splitlines() if l.startswith('FAST') for q in l.split()[1:]]; print('fast motion', len(ex), r_.stderr[-300:], flush=True); ok = st.seq(out, ex, float(os.environ.get('BUDGET', 1e9)))
        print('DONE' if ok else 'PARTIAL', id, round(time.time() - t0), flush=True)
