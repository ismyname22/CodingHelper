"""AN ORDINARY TUESDAY, animation-film version. Every shot is as long as its dialogue plus the pauses it needs.
usage: film2.py <id> still f,f,f | <id> seq | list"""
import sys, os, json, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/lib')
SCR = os.environ.get('FILM_SCR', '/tmp/claude-0/s/888709046656/scratchpad'); os.environ.setdefault('FILM_ASSETS', SCR + '/toon')
import bpy
from shots import *; import shots, looks, kit, lines
VD = SCR + '/vo2/final/'; IDX = json.load(open(VD + 'index.json')) if os.path.exists(VD + 'index.json') else {}
def D(k): return IDX[k] if k in IDX else len(lines.L[k][1]) / 14 + .5
F = {}; ORDER = []; OUTC = SCR + '/c'
def shot(id, dur, step=2, **k):
    """dur: seconds, or a function of the recorded line lengths"""
    def d(f): F[id] = dict(fn=f, dur=round((dur() if callable(dur) else dur) * 24) / 24, step=step, **k); ORDER.append(id) if not id.endswith('p') else 0; return f
    return d
def say(st, a, k, t):
    """actor speaks line k at t; returns the end of the line"""
    p = VD + k + '.wav'
    if os.path.exists(p): a.say(p, t)
    st.lines.append((k, round(t, 3))); return t + D(k)
def cue(st, name, t, **k): st.cues.append((name, round(t, 3), k))
def face(a, t=0.):
    W = a.world['head']; p, G = W[min(len(W) - 1, int(round(t * FPS)))]; kid = 'neck' in a.rig; h = (1.60, .10) if a.kind == 'human' else (1.50, .06); return p + G @ (V((0, .008 - h[1], h[0])) - V((0, .008, 1.45 if a.kind == 'human' else 1.40))) * (.8 if kid else 1)
def looking(a, t=0.):
    W = a.world['head']; d = W[min(len(W) - 1, int(round(t * FPS)))][1] @ V((0, -1, 0)); d.z = 0; return d.normalized()
def close(st, a, dist=1.1, ang=20, dz=.02, lens=45, t0=0., t1=None, push=.10, aim=(0, 0, 0), fstop=2.4, shake=.35, dirv=None, drift=0):
    """portrait framing: stands `ang` degrees off the line of sight, moves in slowly"""
    t1 = t1 or st.dur; f0, f1 = face(a, t0), face(a, t1); d = V(dirv) if dirv else looking(a, t0); d = d.normalized(); at = lambda f, k, an: tuple(f + rot('Z', an) @ d * dist * (1 - k) + V((0, 0, dz)))
    ft = lambda t: tuple(face(a, t)); st.cam([(0, at(f0, 0, ang), tuple(f0 + V(aim)), lens), (st.dur, at(f1.lerp(f0, .5), push, ang + drift), tuple(f1.lerp(f0, .35) + V(aim)), lens * 1.03)], fstop=fstop, focus=lambda t: ft(t), shake=shake)
def keylight(st, a, e=14, ang=50, col=(1, .86, .72), dist=1.5, size=.9, t=0., up=.75):
    if getattr(st, 'warm', 0): e, col = e * 1.55, (1, .66, .38)
    f = face(a, t); d = looking(a, t); l = st.area(tuple(f + rot('Z', ang) @ d * dist + V((0, 0, up))), tuple(f), e, size, col); l.visible_glossy = False; return l
def talkwave(t0, base, side='l', n=6, f=.32):
    """friendly wave: list of hand keys around `base`"""
    sg = 1 if side == 'l' else -1; return [(t0 + f * i, (base[0] + sg * (.08 if i % 2 else -.05), base[1], base[2] + (.02 if i % 2 else 0)), (sg * (.45 if i % 2 else -.35), .05, 1), (0, -1, 0)) for i in range(n)]
def proto_face(p, on, dur):
    """on(t) -> (eyes open 0..1, smile 0..1, optional light 0..1)"""
    f = lambda t: (tuple(on(t)) + (1,))[:3]
    for e in p['eyes']: e.scale = (1, 1, 1); animate(e, 'scale', None, lambda t: ((lambda k: (1 if k[2] > .5 and k[0] > .03 else .02, 1, max(.10, k[0]) if k[2] > .5 and k[0] > .03 else .02))(f(t))), dur)
    q = p['ProtoMouth']; q.scale = (1, 1, 1); animate(q, 'scale', None, lambda t: ((lambda k: (1 if k[2] > .5 and k[0] > .03 else .02, 1, (k[1] if k[1] < 0 else max(.12, k[1])) if k[0] > .03 else .02))(f(t))), dur)
def lampoff(st, t0):
    """the desk lamp goes dark at t0 (light and bulb)"""
    m = robot.emissive('Bulb', (1, .62, .28), 1); bpy.data.objects['LampB'].data.materials.clear(); bpy.data.objects['LampB'].data.materials.append(m); n = next(n for n in m.node_tree.nodes if 'Emission Strength' in n.inputs or n.type == 'EMISSION'); q = n.inputs['Emission Strength'] if 'Emission Strength' in n.inputs else n.inputs['Strength']
    for f, v in ((1, 9), (max(2, int(t0 * 24)), 9), (max(3, int(t0 * 24) + 2), .02)): q.default_value = v if t0 > 0 else .02; q.keyframe_insert('default_value', frame=f)
def nonote(p):
    for o in p['ProtoNote'].children_recursive: o.hide_render = True
def desk(st, m, x=.45, z=1.14, lens=27, aim=(0, 0, -.08), t=.5, d=(0, 0, 0), y=-.10):
    """reverse angle: from the wall side of the desk, looking up at him; the lamp makes room"""
    for o in bpy.data.objects['Lamp'].children_recursive: o.hide_render = True
    f = face(m, t); g = face(m, st.dur - .2); st.cam([(0, (x, y, z), tuple(f + V(aim)), lens), (st.dur, (x + d[0], y + d[1], z + d[2]), tuple(f.lerp(g, .5) + V(aim)), lens * 1.05)], fstop=3.2, focus=lambda t: tuple(face(m, t)))
def screwdriver():
    kit.mats(); return kit.part('Driver', lambda r: (r.limb((0, 0, 0), (0, 0, .085), [(0, .010), (.1, .0135), (.85, .0135), (1, .009)], kit.M['orange'], '', 16), r.limb((0, 0, -.085), (0, 0, .002), [(0, .0022), (.9, .0030), (1, .0030)], kit.M['steel'], '', 10)), kit.empty('Drv'))
PIX = bool(os.environ.get('PIX'))
def cosy(st, lamp=1.0):
    """feature-animation version: evening lamp light in a warm, lived-in room, a little blue from the window"""
    import pixset; pixset.cosy26(); st.mon.data.energy = .35; st.expo = .55; st.rimset = (.46, .66, 1); st.warm = 1
    for l, t, e, z, c in (((-.9, -2.0, 2.2), (.7, -.7, 1.1), 11, 1.3, (1, .70, .42)), ((1.5, -2.2, 2.1), (.6, -.8, 1.1), 5, .9, (1, .60, .32)), ((-1.5, -.5, 1.9), (.7, -.9, 1.1), 3.0, .8, (.45, .60, 1))): a = st.area(l, t, e * lamp ** .5, z, c); a.visible_glossy = False
def pinwall(st):
    """sketches, photos and notes on the wall behind him"""
    import random; from robot import simple; R = random.Random(4); mk = lambda n, c: simple('Pin' + n, color=c, rough=.9)
    def bx(c, s, m, a=0): bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.scale = s; o.rotation_euler.x = math.radians(a); o.data.materials.append(m)
    bx((1.688, -1.48, 1.52), (.02, .98, .66), mk('Cork', (.36, .21, .11))); [bx((1.686, -1.48 + a, 1.52 + b), (.03, c, d), mk('Frame', (.10, .055, .03))) for a, b, c, d in ((0, .34, 1.02, .03), (0, -.34, 1.02, .03), (.50, 0, .03, .70), (-.50, 0, .03, .70))]
    for i, (y, z, w, h, c) in enumerate(((-.34, .14, .20, .27, 'p'), (-.08, .12, .24, .17, 'b'), (.22, .15, .21, .28, 'p'), (-.32, -.18, .16, .16, 'y'), (-.06, -.14, .20, .27, 'p'), (.18, -.17, .12, .12, 'o'), (.36, -.12, .13, .18, 'b'))):
        a = R.uniform(-5, 5); bx((1.674, -1.48 + y, 1.52 + z), (.004, w, h), mk(c, dict(p=(.62, .60, .54), b=(.06, .13, .26), y=(.75, .56, .12), o=(.75, .26, .06))[c]), a)
        if c != 'o': [bx((1.670, -1.48 + y + R.uniform(-.02, .02), 1.52 + z + h * q), (.002, w * R.uniform(.35, .75), .008), mk('ink' if c != 'b' else 'chalk', (.05, .06, .10) if c != 'b' else (.6, .7, .8)), a + R.choice((0, 0, 35, -35))) for q in (-.28, -.08, .12, .30)]
def warm26(st, lamp=1.0):
    pinwall(st); looks.room26(st, lamp, .20 if not PIX else .75)
    if PIX: return cosy(st, lamp)
    st.expo = .80; g = st.spot((.30, -.95, 1.55), (1.69, -1.35, 1.35), 30 * lamp ** .5, 62, (1, .60, .30), .10, 1.0); g.visible_glossy = False; st.rimset = (.36, .58, 1); st.warm = 1; a = st.area((-1.6, -2.2, 2.3), (.4, -.6, 1.0), 5.0 * lamp ** .5, 1.6, (.26, .42, 1)); a.visible_glossy = False; n = next(n for n in bpy.data.materials['NightWin'].node_tree.nodes if 'Emission Strength' in n.inputs or n.type == 'EMISSION'); (n.inputs['Emission Strength'] if 'Emission Strength' in n.inputs else n.inputs['Strength']).default_value = .28
PX, PY, PZ = .90, -.42, .757
def drive_proto(p, dur, arm=None, wave=None, head=None, face_=None, lean=None):
    """arm(t) degrees, wave(t) degrees, head(t) (yaw, tilt), face_(t) -> (eyes, mouth), lean(t) rotation of the whole robot in degrees"""
    if arm: animate(p['ProtoArm'], 'rotation_euler', 1, lambda t: -math.radians(arm(t)), dur); animate(p['ProtoFore'], 'rotation_euler', 1, lambda t: -math.radians(12 + .12 * arm(t) + (wave(t) if wave else 0)), dur)
    if head: animate(p['ProtoHead'], 'rotation_euler', 2, lambda t: math.radians(head(t)[0]), dur); animate(p['ProtoHead'], 'rotation_euler', 1, lambda t: math.radians(head(t)[1]), dur)
    if face_: proto_face(p, face_, dur)
def pivot(st, x=PX, y=PY, z=PZ, side=1, rz=0):
    """v0.1 hinged at the edge of its foot so that it can really tip over"""
    piv = bpy.data.objects.new('Piv', None); st.sc.collection.objects.link(piv); piv.location = (x + side * .085, y, z); piv.rotation_euler.z = math.radians(rz); p = proto_at(st, (-side * .085, 0, 0), 0); p['Proto'].parent = piv; return piv, p
def tip(t, t0, wob0=1.3, side=1):
    """wobble, then a real fall with a bounce; degrees"""
    if t < t0 - wob0: return 0
    if t < t0: return 6.5 * math.sin((t - t0 + wob0) * 9) * ease((t - t0 + wob0) / .9)
    q = 191 * (t - t0) ** 2.3 + 6.5 * math.sin(wob0 * 9) * math.exp(-(t - t0) * 6); b = t - t0 - .72; return min(90, q) if b < 0 else 90 - 9 * abs(math.sin(b * 14)) * math.exp(-b * 7)
# ================================================================== 2026
from shots import kidart
def kid(st, look, x=.42, y=-1.0, draw=True, yaw=180, **k):
    """a child stands beside him at the desk and draws the robot she would like to have"""
    c = st.cast('Kid'); d = st.dur; e = dict(eyewide=.75, browUp=.25, smile=.35); e.update(k); up = .15 if PIX else 0; c.set(pos=(x, y, up), yaw=yaw, lean=8, look=look); c.expr(**e); kidart(st, (x + .02, -.66, .7605), 6, -90, .17); at = lambda t: (x - .04 + .03 * math.sin(t * 5.1), -.60 + .022 * math.sin(t * 7.3), .80)
    if draw: c.hands('r', [(t, at(t), (-.2, .85, -.45), (-.5, 0, -.8)) for t in np.arange(0, d + .1, .1)], curl=.6)
    if not (PIX and (yaw > 200 or not draw)): c.hands('l', [(0, (x + .12, -.64, .785) if not PIX else (x + .19, -.70, .787), (-.2, .95, -.1), (0, 0, -1))], curl=.12 if not PIX else .2)
    if up:          # a step stool and a soft light at her eye level
        import pixset; from robot import simple; bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y - .02, up / 2)); q = bpy.context.object; q.scale = (.42, .34, up); q.data.materials.append(simple('Stool', color=(.30, .13, .05), rough=.6)); b = q.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 3; l = st.area((x - .35, y + .75, 1.35), (x, y, 1.12), 3.4, .5, (1, .80, .60)); l.visible_glossy = False; g = bpy.data.collections.new('KidLight'); [g.objects.link(o) for o in c.obs]; l.light_linking.receiver_collection = g
    return c
def ystand(m, x=.90, y=-1.06, lean=16, **k): m.set(pos=(x, y, 0), yaw=180, lean=lean, crouch=.05, **k)
@shot('01a', lambda: D('n1') + 3.2)
def f01a(st):
    """he works on it, seen past the lamp: screws, checks, screws again"""
    warm26(st, .55); m = st.cast('Young'); d = st.dur; k1, k2 = 3.3, 4.9; wk = lambda t: ease(t / .4) * (1 - ease((t - k1) / .3)) + ease((t - k2) / .4) * (1 - ease((t - d + 1.5) / .3)); tw = lambda t: wk(t) * 30 * math.sin(t * 7.5)
    ystand(m, .94, -1.02, look=[(0, (PX, PY, .90)), (k1 + .1, (PX, PY, .90)), (k1 + .5, (PX, PY, 1.02)), (k2 - .2, (PX, PY, 1.02)), (k2 + .2, (PX, PY, .90)), (d - 1.4, (PX, PY, .90)), (d - .9, (PX, PY, 1.02))], lean=[(0, 21), (k1, 21), (k1 + .6, 10), (k2 - .3, 10), (k2 + .3, 21), (d - 1.5, 20), (d - .8, 11)], tilt=[(0, 4), (k1, 4), (k1 + .6, -12), (k2 - .3, 9), (k2 + .3, 3), (d - 1.4, 3), (d - .8, -9)])
    p = proto_at(st, (PX, PY, PZ), -30); nonote(p); proto_face(p, lambda t: (.0, .0), d); B = V((PX + .115, PY - .02, .90)); r_ = lambda t: B + V((.075, -.13, .045)) * (1 + .9 * (1 - wk(t)))
    m.hands('r', [(t, tuple(r_(t) + V((0, 0, .006 * math.sin(t * 15) * wk(t)))), (-.52, .80, -.25), tuple(V((-.62, -.30, -.55)) + V((0, 0, .55)) * math.sin(math.radians(tw(t) * 1.6)))) for t in np.arange(0, d + .1, .1)], curl=.62); m.hands('l', [(t, (PX - (.185 if not PIX else .158), PY - (.14 if not PIX else .10), .93 + .010 * math.sin(t * 2.1)), (.45, .85, -.1), (.9, 0, -.3)) for t in np.arange(0, d + .1, .2)], curl=.34)
    m.expr(browIn=[(0, .5), (k1, .5), (k1 + .5, .1), (k2, .5), (d - 1.2, .1)], browUp=[(k1, 0), (k1 + .6, .8), (k2, 0), (d - 1.3, 0), (d - .8, .9)], squint=[(0, .4), (k1, .4), (k1 + .4, 0), (k2, .4), (d - 1.3, 0)], press=[(0, .6), (k1, .6), (k1 + .4, 0), (k2, .6), (d - 1.4, 0)], smile=[(k1 + .2, 0), (k1 + .9, .5), (k2, .1), (d - 1.2, .1), (d - .6, .8)]); m.blinks = [1.6, k1 + .3, k2 + 1.2, d - .9]
    kid(st, [(0, (.12, -.62, .80)), (k1 + .3, (.12, -.62, .80)), (k1 + .8, (PX, PY, 1.0)), (k2 + .6, (PX, PY, 1.0)), (k2 + 1.2, (.12, -.62, .80)), (d - 1.1, (.12, -.62, .80)), (d - .6, (PX, PY, 1.0))], x=.40, y=-1.04, yaw=212, browUp=.7, browIn=.35, smile=[(0, .3), (k1 + 1, .8), (d - .8, .4), (d, 1)]); st.bake(); o = screwdriver().parent or bpy.data.objects['Drv']; carry(st, o, m, 'r', (.085, .040, 0), lambda t: (78, tw(t), 14)); animate(p['Proto'], 'rotation_euler', 2, lambda t: math.radians(-30 + 1.6 * wk(t) * math.sin(t * 7.5)), d); animate(p['Proto'], 'rotation_euler', 1, lambda t: math.radians(.9 * wk(t) * math.sin(t * 7.5 + 1)), d); st.lines.append(('n1', 1.4)); [cue(st, 'screw', t) for t in np.arange(.5, d - 1.5, .42) if wk(t) > .7]; cue(st, 'set', d - 1.15)
    keylight(st, m, 5.0, 55, dist=1.0, size=.6, t=1); st.cam([(0, (-.72, -.42, 1.50), (.70, -.80, 1.13), 25), (d, (-.42, -.38, 1.36), (.78, -.80, 1.15), 25)] if not PIX else [(0, (-.34, -.12, 1.38), (.72, -.93, 1.15), 21), (d, (-.20, -.15, 1.33), (.74, -.95, 1.17), 22.5)], fstop=3.0 if not PIX else 4.5, focus=lambda t: tuple(face(m, t)))
@shot('01b', 5.5)
def f01b(st):
    """it wakes: a flicker, half open eyes, a look around, up to him, a smile"""
    warm26(st); p = proto_at(st, (PX, PY, PZ), -10); nonote(p); d = st.dur
    def on(t):
        if t < 1.0 or 1.08 < t < 1.30 or 1.38 < t < 1.62: return (0, 0)
        if t < 1.38: return (.25, .12)
        e = .35 + .10 * math.sin(t * 5) if t < 2.2 else .35 + .65 * ease((t - 2.2) / .25); e = .1 if 2.62 < t < 2.72 or 3.72 < t < 3.80 or 3.90 < t < 3.98 else e; return (e * (1 + .18 * ease((t - 4.0) / .2) * (1 - ease((t - 4.7) / .4))), .12 + .88 * ease((t - 4.15) / .45))
    jolt = lambda t: (8 * math.exp(-(t - 1.62) * 5) * math.sin((t - 1.62) * 26) if t > 1.62 else 0); yaw = lambda t: 24 * ease((t - 2.35) / .28) - 50 * ease((t - 3.0) / .36) + 34 * ease((t - 3.75) / .3) + jolt(t) * .6; up = lambda t: 7 * (1 - ease((t - 1.62) / .3)) - 15 * ease((t - 3.8) / .3) - 3 * math.sin((t - 4.1) * 13) * math.exp(-(t - 4.1) * 5) * (t > 4.1)
    st.bake(); drive_proto(p, d, head=lambda t: (yaw(t), up(t)), face_=on); animate(p['Proto'], 'rotation_euler', 1, lambda t: math.radians(jolt(t) * .35), d); l = st.point((PX - .02, PY - .16, 1.03), 0, (.4, .95, 1), .05); animate(l.data, 'energy', 0, lambda t: .13 * on(t)[0], d); cue(st, 'click', .45); cue(st, 'boot', 1.62); cue(st, 'servo2', 2.35); cue(st, 'servo2', 3.0); cue(st, 'servo2', 3.78)
    st.cam([(0, (.58, -1.10, 1.03), (.905, -.42, .968), 41), (d, (.63, -1.00, 1.00), (.905, -.42, .985), 45)], fstop=2.2, focus=[(0, (PX, PY - .06, .98))])
@shot('02a', lambda: D('y1') + 2.6)
def f02a(st):
    warm26(st); m = st.cast('Young'); ystand(m, .92, -1.0, lean=[(0, 18), (1.2, 22)], look=(PX, PY, 1.0), tilt=[(.8, 0), (1.5, 8)]); t = say(st, m, 'y1', 1.0); m.expr(eyewide=[(0, .2), (.5, .9), (2.4, .3)], browUp=[(0, .2), (.6, 1.0), (2.6, .5)], smile=[(.5, 0), (1.3, .6), (t, 1)]); m.blinks = [.35, t - .2]; st.bake(); l = st.point((PX, PY - .1, 1.05), .9, (.45, .95, 1), .08); keylight(st, m, 5, -45, dist=.6, size=.4); desk(st, m, PX - .04, 1.03, 25, (0, 0, -.05), d=(0, -.03, .02))
@shot('02b', lambda: D('y2') + 6.2, 1)
def f02b(st):
    warm26(st); piv, p = pivot(st, rz=-6); nonote(p); t1 = .5 + D('y2'); f = t1 + 2.9; g = f - 1.0; arm = Track([(t1 + .3, 0), (t1 + 1.2, 128), (g, 132), (g + .25, 95), (g + .5, 150), (g + .75, 85), (f + .1, 140), (f + .5, 60), (f + .8, 10)]); wv = lambda t: 24 * math.sin(t * 12) * ease((t - t1 - 1.1) / .3) * (1 - ease((t - g) / .2)); m = st.cast('Young'); ystand(m, 1.30, -1.12, look=(PX, PY, .95)); say(st, m, 'y2', .5); st.bake(); e = f + .72
    def fc(t):
        if t < t1 + .8: return (1 if not 1.0 < t < 1.09 else .1, .12)
        if t < g + .1: return (1, 1)
        if t < e: return (1.22, .30)
        return (.1, -.2) if t < e + .14 or e + .95 < t < e + 1.2 else (.35 if t < e + .5 else .8, -.75)
    animate(piv, 'rotation_euler', 1, lambda t: math.radians(tip(t, f)), st.dur); hd = lambda t: (0, 6 * math.sin(t * 1.5)) if t < g else (0, -14 * math.sin((t - g) * 9) * ease((t - g) / .3)) if t < e else (10 * ease((t - e - .5) / .4), 13 * math.exp(-(t - e) * 4) * math.sin((t - e) * 24) + 5 * ease((t - e - .9) / .5)); drive_proto(p, st.dur, arm, wv, hd, fc); cue(st, 'servo', t1 + .3); cue(st, 'wobble', g); cue(st, 'thud', e); cue(st, 'whimper', e + .7); st.cam([(0, (.55, -1.42, 1.04), (.97, -.40, .935), 46), (st.dur, (.62, -1.30, 1.00), (.99, -.40, .925), 48)], fstop=2.4, focus=[(0, (PX, PY - .06, .92))])
def lifted(st, m, p, t0, t1, fallen=90, side=1, x=PX, y=PY):
    """both hands take the robot and set it upright; p is hinged on its foot edge"""
    ang = lambda t: fallen * (1 - ease((t - t0) / (t1 - t0))); c = lambda t: V((x + side * .085, y, PZ)) + rot('Y', side * ang(t)) @ V((-side * .085, 0, .26)); ks = lambda sg: [(t0 - .7, (x + sg * .3, y - .42, 1.05), (-sg * .3, .9, -.2), (-sg, 0, -.2))] + [(t, tuple(c(t) + V((sg * (.115 if not PIX else .150 * math.cos(math.radians(ang(t))) + .265 * math.sin(math.radians(ang(t)))), -.10 if not PIX else -.085, .0 if sg * side > 0 else .02))), (-sg * .1, .9, .1), (-sg, 0, 0)) for t in np.arange(t0 - .1, t1 + .25, .1)] + [(t1 + .9, (x + sg * (.32 if not PIX else .25), y - (.45 if not PIX else .30), 1.0 if not PIX else .800), (-sg * .2, .8, -.3) if not PIX else (-sg * .35, .93, -.05), (-sg, 0, -.3) if not PIX else (0, 0, -1))]
    m.hands('l', ks(-1), curl=[(t0 - .5, .1), (t0, .3), (t1 + .2, .3), (t1 + .6, .1 if not PIX else .16)], pole=(.9, .5, -.6)); m.hands('r', ks(1), curl=[(t0 - .5, .1), (t0, .3), (t1 + .2, .3), (t1 + .6, .1)], pole=(-.9, .5, -.6)); return ang
@shot('02c', lambda: D('y3') + 3.2, 1)
def f02c(st):
    """he picks it up: hands, robot and his face in one picture"""
    warm26(st, .5 if not PIX else .3); st.mon.data.energy *= .1 if PIX else 1; piv, p = pivot(st, rz=-28); nonote(p); m = st.cast('Young'); ystand(m, .96, -1.0, lean=[(0, 12), (1, 22), (2.4, 20), (3.4, 14)], look=(PX, PY, .98), tilt=[(1, 0), (2, -8), (3.4, 5)]); a = lifted(st, m, p, 1.0, 2.1); say(st, m, 'y3', 1.1); m.expr(browIn=[(0, .8), (3, .3)], browUp=[(0, .5), (2.6, .3)], smile=[(1.0, 0), (2.4, .6)], eyewide=[(0, .5), (1, 0)]); kid(st, [(0, (PX, PY, .85)), (2.0, (PX, PY, .98)), (st.dur - 1.6, (PX, PY, .98)), (st.dur - 1.0, (.92, -.9, 1.6))], draw=False, sad=[(0, .7), (1.8, .5), (2.4, 0)], browIn=[(0, .8), (2.4, .1)], smile=[(0, 0), (2.0, 0), (2.8, 1)]); st.bake(); animate(piv, 'rotation_euler', 1, lambda t: math.radians(a(t)), st.dur); drive_proto(p, st.dur, head=lambda t: (0, -12 * ease((t - 2.4) / .5)), face_=lambda t: (.8, -.7) if t < 2.0 else (.1, .12) if t < 2.12 else (1, .12 + .5 * ease((t - 2.9) / .5))); cue(st, 'pickup', .7); cue(st, 'pickup', 1.0); cue(st, 'set', 2.1); cue(st, 'servo2', 2.45)
    keylight(st, m, 6, -50, dist=.9, size=.6); st.area((.25, -.10, 1.75), (.5, -1.0, 1.1), 7, .6, (1, .80, .60)).visible_glossy = False; [setattr(bpy.data.objects[n], 'visible_camera', False) for n in ('LampM', 'LampB')]; st.cam([(0, (.44, -.06, 1.26), (.74, -1.0, 1.20), 19), (st.dur, (.47, -.09, 1.25), (.74, -1.0, 1.20), 19)], fstop=5.6, focus=lambda t: tuple(face(m, t)))
def tumble(id, dur, side, rz, camk, t=1.3, wave=9):
    @shot(id, dur, 1)
    def f(st):
        warm26(st); piv, p = pivot(st, side=side, rz=rz); nonote(p); animate(piv, 'rotation_euler', 1, lambda q: math.radians(side * tip(q, t, .8)), st.dur); drive_proto(p, st.dur, Track([(0, 120), (t + .1, 132), (t + .6, 10)]), lambda q: 24 * math.sin(q * wave) * (1 - ease((q - t) / .2)), None, lambda q: (1, 1) if q < t + .7 else (1, .02)); cue(st, 'thud', t + .72); st.cam([(0, *camk), (dur, *camk)], fstop=2.6, focus=[(0, (PX, PY - .05, .92))], shake=.6); 
tumble('03a', 2.6, 1, 14, ((.62, -1.30, 1.10), (.98, -.40, .93), 48), .95); tumble('03b', 2.4, -1, -12, ((1.36, -1.22, .98), (.84, -.40, .93), 46), .8, 13)
@shot('03c', lambda: D('y4') + 2.4, 1)
def f03c(st):
    warm26(st, .45); piv, p = pivot(st, rz=-4); nonote(p); m = st.cast('Young'); ystand(m, .92, -1.0, lean=[(0, 20), (1.6, 12)], look=(PX, PY, .98), tilt=[(0, -6), (1.5, 8)]); a = lifted(st, m, p, .35, 1.2, 50); say(st, m, 'y4', .8); m.expr(smile=[(0, .2), (1, .9)], browUp=[(.4, 0), (1, .9), (2.5, .4)]); st.bake(); animate(piv, 'rotation_euler', 1, lambda t: math.radians(a(t)), st.dur); drive_proto(p, st.dur, face_=lambda t: (1, 0)); keylight(st, m, 5, -40, dist=.7, size=.5); cue(st, 'set', 1.2); desk(st, m, 1.52, 1.18, 22, (-.02, 0, -.12), 1.0, (-.04, 0, 0))
@shot('04a', lambda: D('y5') + 7.4)
def f04a(st):
    """the mail. first hope, then not"""
    warm26(st, .8); m = st.cast('Young'); d = st.dur; lp = (1.30, -.36, .92); m.set(pos=(1.12, -1.02, 0), yaw=[(0, 172), (d, 172)], lean=[(0, 14), (3.0, 12), (4.4, 4)], crouch=[(0, .05), (3, .05), (4.4, .09)], look=[(0, lp), (5.0, lp), (6.0, (1.05, -.5, .70))] if not PIX else [(0, lp), (4.4, lp), (5.2, (1.16, -.10, 1.18)), (7.0, (1.16, -.10, 1.18)), (7.8, (1.0, -.45, .95))], nod=[(3, 0), (4.6, 5)]); t = say(st, m, 'y5', 5.2); m.expr(smile=[(0, .3), (1.6, .75), (2.8, .5), (3.7, 0)] if not PIX else [(0, .3), (1.4, .75), (2.3, .4), (3.0, 0)], browUp=[(0, .5), (2, .8), (3.4, .1)], sad=[(2.9, 0), (4.4, .85)], browIn=[(3, 0), (4.4, .8)], mouthsad=[(3.4, 0), (4.6, .75)] if not PIX else [(2.6, 0), (3.9, .95)], eyewide=[(0, .3), (2.8, .3), (3.4, 0)]); m.blinks = [1.3, 3.2, 4.5, 6.6]
    if PIX: c = st.cast('Kid'); hm = lambda s: (1.12, -.95, s); c.set(pos=(.63, -1.08, .29), yaw=172, look=[(0, lp), (2.6, lp), (3.4, hm(1.5)), (5.0, hm(1.5)), (5.8, (.95, -.6, 1.0))], tilt=[(3.2, 0), (4.2, 8)], lean=4); c.expr(eyewide=[(0, .7), (3, .5), (4.2, .2)], browUp=[(0, .5), (3, .1)], smile=[(0, .8), (2.8, .7), (3.8, 0)], sad=[(3.2, 0), (4.4, .8)], browIn=[(3.2, 0), (4.4, .8)]); c.blinks = [2.0, 4.1, 6.0]
    st.bake()
    l = st.area((1.28, -.40, 1.05), (1.12, -1.0, 1.4), 1.3 if PIX else 3.6, .34, (.60, .78, 1)); l.visible_glossy = False; cue(st, 'mail', .5); desk(st, m, 1.30, 1.18, 25, (0, 0, -.07), 2, (-.02, -.10, .06)); bpy.data.objects['Laptop'].hide_render = True; [setattr(o, 'hide_render', True) for o in bpy.data.objects['Laptop'].children_recursive]
@shot('04b', 4.6)
def f04b(st):
    """v0.1 looks up at him"""
    warm26(st, .8); p = proto_at(st, (PX, PY, PZ), 0); nonote(p); m = st.cast('Young'); m.set(pos=(1.25, -1.05, 0), yaw=176, lean=6, crouch=.09, look=(1.05, -.5, .70)); m.expr(sad=.7, browIn=.8, mouthsad=.7); m.hands('l', [(0, (1.0, -.62, .775), (-.5, .8, -.1), (0, 0, -1))], curl=.2); st.bake(); drive_proto(p, st.dur, head=lambda t: (24 * ease((t - .8) / .7), -13 * ease((t - 1.8) / .6)), face_=lambda t: (1, 0) if not 2.9 < t < 3.05 else (.1, 0)); cue(st, 'servo', .8); cue(st, 'servo', 1.8); st.cam([(0, (.40, -1.30, 1.06), (.97, -.42, .95), 48), (st.dur, (.46, -1.20, 1.03), (.96, -.42, .955), 52)], fstop=2.0, focus=[(0, (PX, PY - .06, .98))])
@shot('05a', lambda: D('y6') + 5.0)
def f05a(st):
    warm26(st, .8); p = proto_at(st, (PX, PY, PZ), -8); m = st.cast('Young'); note = p['ProtoNote']; T0 = 1.9; ystand(m, 1.10, -1.06, look=(PX, PY - .05, .86), lean=[(0, 10), (1.5, 18), (3.2, 18), (4.5, 12)]); np_ = V((PX - .02, PY - .0635, PZ + .075)); R_ = lambda t: tuple(np_ + V((.105, -.115 - .16 * (1 - ease((t - .6) / 1.2)), .012 + .10 * (1 - ease((t - .6) / 1.2)))))
    m.hands('r', [(t, R_(t), (-.72, .72, -.05), (-.55, -.4, -.6)) for t in np.arange(0, 2.7, .1)] + [(3.3, (PX + .26, PY - .34, 1.0), (-.4, .8, 0), (-.8, 0, -.4)), (4.1, (PX + .17, PY - .10, 1.145), (-.85, .4, -.05), (0, 0, -1)), (4.5, (PX + .155, PY - .085, 1.118), (-.85, .4, -.05), (0, 0, -1)), (4.9, (PX + .155, PY - .085, 1.140), (-.85, .4, -.05), (0, 0, -1)), (5.2, (PX + .155, PY - .085, 1.118), (-.85, .4, -.05), (0, 0, -1))], curl=[(0, .35), (2.6, .35), (3.2, .15)], point=[(2.2, 0), (2.5, .6), (3.0, 0)]); say(st, m, 'y6', 3.6); st.bake(); W = m.world['hand_r']; b = note.location.copy(); f0 = W[int(T0 * 24)][0]
    animate(note, 'location', None, lambda t: tuple(b + (rot('Z', 8) @ (W[min(len(W) - 1, int(round(t * 24)))][0] - f0) if t < T0 else V((0, 0, 0)))), st.dur); drive_proto(p, st.dur, head=lambda t: (10 * ease((t - 2.6) / .6), 9 * ease((t - 2.4) / .6)), face_=lambda t: (1, 0)); cue(st, 'paper', T0); st.cam([(0, (.62, -1.14, 1.00), (.93, -.42, .915), 40), (st.dur, (.56, -1.20, 1.04), (.96, -.44, .945), 38)], fstop=2.4, focus=[(0, (PX, PY - .07, .85)), (2.4, (PX, PY - .07, .88))])
@shot('05b', 5.4)
def f05b(st):
    """lamp off, he goes to bed"""
    warm26(st); m = st.cast('Young'); m.walk([(.36, -.92), (-.3, -1.5), (-1.2, -1.9)], 1.7, 5.2, .5); m.T['pos'] = Track((0, 0, 0)); m.set(look=[(0, (PX, PY, .95)), (1.5, (PX, PY, .95)), (2.6, (-2, -2.2, 1.2))]); c = st.cast('Kid'); c.walk([(.42, -1.35), (-.2, -1.9), (-1.2, -2.35)], 1.5, 5.0, .36); c.set(look=[(0, (PX, PY, .95)), (1.4, (PX, PY, .95)), (2.4, (-2, -2.4, 1.0))]); c.expr(eyewide=.55, smile=.6); kidart(st, (.37, -.13, .758), -8, -9, .20); p = proto_at(st, (PX, PY, PZ), -14); st.bake(); drive_proto(p, st.dur, head=lambda t: (-26 * ease((t - 2.2) / 1.2), 0), face_=lambda t: (1, 0) if t < 4.4 else (.12, 0)); off = lambda t: 1 - .965 * ease((t - 1.15) / .10)
    for o in list(bpy.data.objects):
        if o.type == 'LIGHT': e = o.data.energy; animate(o.data, 'energy', 0, lambda t, e=e, blue=o.data.color[2] > .9: e * (off(t) if not blue else 1), st.dur)
    lampoff(st, 1.15); cue(st, 'click', 1.15); st.cam([(0, (1.62, -2.45, 1.50), (.52, -.70, 1.18), 25), (st.dur, (1.50, -2.00, 1.36), (.70, -.60, 1.06), 29)], fstop=2.8, focus=[(0, (PX, PY - .06, .95))])
def night26(st):
    looks.room26(st, .0); st.expo = .55; lampoff(st, -1)
    if PIX: import pixset; pixset.cosy26()
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.data.energy *= .06
@shot('06a', 9.0, 1)
def f06a(st):
    """nobody is looking: it waves, and stays on its feet"""
    night26(st); kidart(st, (.37, -.13, .758), 24, -9, .20); piv, p = pivot(st, rz=-10); m = st.cast('Young'); m.set(pos=(-.95, -2.0, 0), yaw=150, look=(PX, PY, 1.0)); st.bake(); g = Track([(2.4, 0), (3.4, 132), (9, 132)]); wv = lambda t: 26 * math.sin((t - 3.3) * 8.5) * ease((t - 3.3) / .4) * (1 - ease((t - 7.6) / .5)); wo = lambda t: (7 * math.sin((t - 5.0) * 7) * math.exp(-(t - 5.0) * 1.3) if t > 5 else 0); on = lambda t: (.02, .02) if t < 1.0 or 1.12 < t < 1.4 else (1, 0) if t < 2.2 else (1, 1)
    animate(piv, 'rotation_euler', 1, lambda t: math.radians(max(wo(t), -.4)), st.dur); drive_proto(p, st.dur, g, wv, lambda t: (0, 5 * math.sin(t * 1.6)), on); l = st.point((PX - .03, PY - .20, 1.05), 0, (.4, .95, 1), .08); animate(l.data, 'energy', 0, lambda t: 1.5 * on(t)[0], st.dur); a = st.area((-.5, -1.9, 2.0), (.9, -.4, .9), 4.5, 1.2, (.32, .48, 1)); a.visible_glossy = False; hm = st.area((-1.5, -2.5, 1.5), (-.5, -1.4, 1.2), 1.5, .5, (1, .70, .42)); hm.visible_glossy = False; cue(st, 'boot', 1.0); cue(st, 'servo', 2.4); cue(st, 'magic', 2.4); st.cam([(0, (1.50, -1.20, 1.06), (.78, -.44, .97), 40), (9, (1.40, -1.10, 1.02), (.80, -.44, .965), 44)], fstop=2.2, focus=[(0, (PX, PY - .06, .95))])
@shot('06b', 5.0)
def f06b(st):
    night26(st); m = st.cast('Young'); m.set(pos=(-.95, -1.9, 0), yaw=125, look=(PX, PY, 1.0), tilt=[(1.8, 0), (3, 8)], lean=[(0, 0), (1.2, 3)]); m.expr(eyewide=[(0, 0), (.6, 1), (2.6, .4)], browUp=[(0, .2), (.7, 1.1), (3, .6)], smile=[(1.5, 0), (3.2, 1)], browIn=[(2, 0), (3.2, .7 if not PIX else .25)]); m.blinks = [.3, 2.3]; st.bake(); l = keylight(st, m, 3.2 if not PIX else 2.2, 28, (.40, .88, 1) if not PIX else (.60, .84, 1), 1.2, .4, up=-.15); b = st.area((-1.5, -2.6, 2.1), tuple(face(m)), 5 if not PIX else 0, .5, (1, .66, .36)); b.visible_glossy = False; (keylight(st, m, 9, -42, (1, .66, .40), 1.1, .7, up=.35) if PIX else None); close(st, m, 1.15, 22, -.03, 45)
@shot('07', lambda: D('n2') + 5.6)
def f07(st):
    warm26(st); st.expo = .5; m = st.cast('Young'); x, y = -.34, -1.02; d = st.dur; fl = d - .75; m.set(pos=(x, y, 0), yaw=180, lean=2, look=[(0, (.4, -.3, 1.1)), (.9, (.4, -.3, 1.1)), (1.8, (x, 1.0, 1.52 if not PIX else 1.70))], crouch=.015); selfie_pose(m, x, y, .6, 2.3); m.expr(browIn=[(0, .2), (3, .1)], smile=[(3.4, 0), (5, .55), (d, .7)]); p = proto_at(st, (PX, PY, PZ), 12); st.bake(); ph = mk(st, kit.phone); d_, n, X = m.hf['r']; W = m.world['hand_r']
    animate(ph, 'location', None, lambda t: ((lambda q, k: tuple(q[0] + q[1] @ (d_ * .09 + n * .030) + V((0, 0, .035 * k))))(W[min(len(W) - 1, int(round(t * 24)))], ease((t - .6) / 1.7))), d); animate(ph, 'rotation_euler', None, lambda t: ((lambda k: (math.radians(-80 * (1 - k) - 4), 0, math.radians(3)))(ease((t - .6) / 1.7))), d)
    st.lines.append(('n2', 1.6)); l = st.area((x, y + .34, 1.47), (x, y, 1.55), .5 if not PIX else .16, .12, (.65, .8, 1)); PIX and st.area((x - .75, y + .95, 2.0), (x, y, 1.58), 9, .5, (1, .80, .58)); fz = st.point((x, y + .47, 1.50), 0, (1, 1, 1), .02); animate(fz.data, 'energy', 0, lambda t: (60 if not PIX else 26) * math.exp(-((t - fl) / .06) ** 2), d); cue(st, 'shutter', fl); st.cam([(0, (.30, -2.38, 1.60), (.02, 0, 1.44), 33), (d, (.17, -2.05, 1.58), (-.10, 0, 1.47), 37)] if not PIX else [(0, (.16, -2.20, 1.64), (-.10, 0, 1.52), 38), (2.2, (.10, -1.95, 1.66), (-.17, 0, 1.56), 46), (d, (.06, -1.80, 1.67), (-.20, 0, 1.60), 56)], fstop=2.4, focus=[(0, (x, 1.0, 1.55))])
# ================================================================== ten years later: morning
def lift_light(st, x=0, y=0, e=60, z=2.7, w=1.6): a = st.area((x - .9, y - 2.2, z), (x, y, 1.35), e, w, (1, .92, .84)); a.visible_glossy = False; return a
@shot('08a', 6.5)
def f08a(st): looks.ext(st, 'dawn'); d = st.dur; st.cam([(0, (6, 58, -39), (110, 190, -30), 24), (d, (28, 90, -31), (138, 222, -10), 24)], fstop=0, shake=.5)
@shot('08b', 5.5)
def f08b(st): looks.ext(st, 'dawn'); st.expo = .75; d = st.dur; l = st.sun(V((-.45, -.75, -.5)), 1.1, (1, .84, .66), 3.0); st.cam([(0, (64, 86, 26), (4, 0, -8), 30), (d, (34, 52, 14), (-1, -2, 0), 32)], fstop=0, shake=.4)
@shot('09a', lambda: D('h1') + 4.4)
def f09a(st):
    looks.lounge(st, 'dawn'); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-1.0, 3.0, 0), yaw=[(4.0, 180), (5.4, 100)], look=[(0, (1, 60, 3)), (3.6, (1, 60, 3)), (4.4, (.6, 2.5, 1.5))], twist=[(3.6, 0), (4.2, -14), (5.4, 0)]); h.walk([(3.1, .55), (1.4, 2.3), (.25, 2.75)], 0, 3.6, .52); h.set(look=(-1.0, 3.0, 1.55), yaw=0); h.hands('r', [(0, (0, 0, 0), (0, 0, 0), (0, 0, 0))]); h.expr(smile=1, happy=[(3.9, 0), (4.2, 1)]); say(st, h, 'h1', 2.6); tray(st, h, 'r'); st.bake(); g = mk(st, kit.mug, None, 'Mug'); carry(st, g, h, 'r', (.085, .052, 0)); st.cam([(0, (2.1, -1.7, 1.45), (-.5, 3, 1.15), 27), (st.dur, (1.35, -.9, 1.5), (-.45, 3, 1.25), 30)], fstop=2.8, focus=[(0, (-.6, 2.9, 1.4))])
@shot('09b', lambda: D('m1') + D('h2') + 2.6)
def f09b(st):
    looks.lounge(st, 'dawn'); m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; t1 = .7; t2 = t1 + D('m1') + .35; m.set(pos=(-.80, 2.9, 0), yaw=62, look=[(0, (.05, 2.35, 1.10)), (1.0, (.10, 2.15, 1.52)), (t2 + .6, (.10, 2.15, 1.52)), (d - .7, (-.15, 2.5, 1.2))], tilt=[(1, 0), (2, -5)]); h.set(pos=(.34, 2.80, 0), yaw=-60, look=(-.72, 2.12, 1.62), tilt=[(0, 0), (2, 7), (4, 4)], nod=[(t2, 0), (t2 + .3, 9), (t2 + .6, 0), (t2 + .9, 8), (t2 + 1.2, 0)])
    h.hands('r', [(0, (-.03, 2.98, 1.12), (-1, .0, 0), (0, -1, .1))], curl=.55); h.expr(smile=1, happy=[(t2, 0), (t2 + .3, 1)]); m.expr(smile=[(.5, .2), (2.2, .85)], browUp=[(.3, 0), (.9, 1), (3, .4)], eyewide=[(.4, 0), (.9, .5), (2.4, .1)]); say(st, m, 'm1', t1); say(st, h, 'h2', t2); m.hands('l' if not PIX else 'r', [(t2 + .3, None), (d - .5, (-.22, 3.02, 1.11), (.9, -.25, .05), (-.1, -.9, .15)) if not PIX else (d - .45, (-.205, 2.885, 1.11), (.9, .28, .05), (-.1, .9, .15))], curl=[(2, .2), (d - .4, .42)]); st.bake(); g = mk(st, kit.mug, None, 'Mug'); carry(st, g, h, 'r', (.085, .052, 0)); st.area((-1.6, .6, 2.4), (-.4, 2.8, 1.4), 38, 1.4, (1, .85, .7)); st.cam([(0, (-.52, .55, 1.50), (-.26, 2.9, 1.40), 38), (d, (-.40, .70, 1.50), (-.26, 2.9, 1.41), 40)], fstop=2.4, focus=[(0, (-.6, 2.85, 1.5))])
def glowtab(e=1.5):
    """tablet switched on: a swarm of orange points on deep blue"""
    robot.emissive('BtnO', (.05, .16, .34), e); m = robot.emissive('TabOn', (.05, .16, .34), e); r0 = bpy.data.objects['Tab']; d = robot.emissive('TabDot', (1, .5, .14), 5); rnd = random.Random(4)
    kit.part('TabG', lambda r: (r.box((0, -.0078, 0), (.20, .0006, .13), m, '', 0), *[r.box((rnd.gauss(0, .042), -.0084, rnd.gauss(0, .026)), (.0042, .0004, .0042), d, '', 0) for _ in range(70)]), r0)
def mugman(st, m, keys, yaw=56, side='r', x=-.80, y=2.9):
    """keys: (t, how near the mouth 0..1, tilt of the mug in degrees). the mug follows the mouth; the hand holds it from the side"""
    near, th = Track([(a, b) for a, b, c in keys]), Track([(a, c) for a, b, c in keys]); f0 = V((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0)); rt = V((f0.y, -f0.x, 0)); rest = V((x, y, 1.20)) + f0 * .36 + rt * .10; U = V((0, 0, 1)); pose = []; st.bake(); T = [i / FPS for i in range(int(st.dur * FPS) + 2)]
    for t in T:
        W = m.world['head']; p, G = W[min(len(W) - 1, int(round(t * FPS)))]; F_ = G @ V((0, -1, 0)); lip = face(m, t) + F_ * .055 + G @ V((0, 0, -.115)); F_ = (F_ * V((1, 1, 0))).normalized(); a = math.radians(th(t)); A = U * math.cos(a) - F_ * math.sin(a); P_ = F_ * math.cos(a) + U * math.sin(a); B = lip - A * .0945 + P_ * .040; pose.append((rest.lerp(B, near(t)), A, P_, F_))
    at = lambda t: pose[min(len(pose) - 1, int(round(t * FPS)))]
    def wrist(t): B, A, P_, F_ = at(t); r_ = V((F_.y, -F_.x, 0)); d = (-r_ * .60 + P_ * .22 + A * .70).normalized(); n = -P_ * .85 - r_ * .50; n = (n - d * n.dot(d)).normalized(); return tuple(B + A * (.027 if not PIX else -.014) - n * .058 - d * .080), tuple(d), tuple(n)
    m.hands(side, [(t, *wrist(t)) for t in np.arange(0, st.dur + .01, .125)], curl=.50, pole=(-.75, .15, -1)); st.bake(); g = mk(st, kit.mug, None, 'Mug'); g.rotation_mode = 'QUATERNION'; W = m.world['hand_r']; d_, n_, _ = m.hf['r']
    def gp(t): i = min(len(pose) - 1, int(round(t * FPS))); p, G = W[min(len(W) - 1, i)]; return tuple(p + G @ d_ * .080 + G @ n_ * .058 - pose[i][1] * (.027 if not PIX else -.014))
    def gq(t): B, A, P_, F_ = at(t); r_ = V((F_.y, -F_.x, 0)); q = (-r_ * .80 - P_ * .60).normalized(); q = (q - A * q.dot(A)).normalized(); return tuple(Matrix((q, A.cross(q), A)).transposed().to_quaternion())
    animate(g, 'location', None, gp, st.dur); animate(g, 'rotation_quaternion', None, gq, st.dur); return g
@shot('10a', lambda: D('m2') + 5.6)
def f10a(st):
    looks.lounge(st, 'dawn'); m = st.cast('Man'); up_ = (.55, 1.80, 1.60); m.set(pos=(-.80, 2.9, 0), yaw=56, look=[(0, (.0, 2.1, 1.35)), (.6, up_), (3.3, up_), (3.8, (-.32, 2.45, 1.15)), (4.3, (-.32, 2.45, 1.15)), (4.8, (.85, 2.02, 1.52))], nod=[(.6, 0), (1.15, -7), (1.7, -7), (2.1, 0)], tilt=[(4.2, 0), (4.7, 6)]); say(st, m, 'm2', 4.8)
    m.expr(smile=[(0, .5), (.6, .1)], browDn=[(2.3, 0), (2.7, .3), (3.0, 0)], eyewide=[(2.35, 0), (2.7, 1), (3.6, .5), (4.6, 0)], browUp=[(2.3, 0), (2.7, 1), (3.6, .5), (4.4, 0)], browUpR=[(4.2, 0), (4.7, 1)], press=[(2.2, 0), (2.5, .9), (4.3, .7), (4.7, 0)], pucker=[(.7, 0), (1.0, .5), (1.65, .5), (2.0, 0)], squint=[(4.4, 0), (4.8, .3)]); m.blinks = [.4, 3.4, 4.45]; mugman(st, m, [(0, 0, 0), (.95, 1, 18), (1.2, 1, 32), (1.65, 1, 34), (2.1, .25, 4), (st.dur, .02, 0)])
    st.area((.6, .9, 2.0), (-.7, 2.8, 1.55), 24, .9, (1, .86, .72)); st.area((-1.7, 4.3, 2.3), (-.8, 2.9, 1.6), 26, .9, (1, .72, .55)); st.cam([(0, (.98, 2.02, 1.56), (-.60, 2.80, 1.50), 44), (st.dur, (.82, 2.10, 1.57), (-.62, 2.80, 1.53), 47)], fstop=2.4, focus=[(0, (-.71, 2.80, 1.60))])
@shot('10b', lambda: D('h3') + 1.8)
def f10b(st):
    looks.lounge(st, 'dawn'); h = st.cast('HAMUDI'); d = st.dur; e = .4 + D('h3'); h.set(pos=(.32, 2.80, 0), yaw=-62, look=(-.8, 2.55, 1.60), tilt=[(.2, 0), (.8, 9), (2.0, 9), (2.8, -7)], nod=[(e, 0), (e + .3, 5), (e + .7, 0)], shrugl=[(1.3, 0), (1.9, 1), (d, .1)], shrugr=[(1.3, 0), (1.9, 1), (d, .1)]); P = (0, 0, 1)
    h.hands('l', [(1.0, None), (1.7, (.42, 2.35, 1.14), (-.5, -.5, .2), P), (e, (.42, 2.35, 1.14), (-.5, -.5, .2), P), (e + .9, None)], curl=.12); h.hands('r', [(1.0, None), (1.7, (-.02, 2.98, 1.14), (-.8, 0, .2), P), (e, (-.02, 2.98, 1.14), (-.8, 0, .2), P), (e + .9, None)], curl=.12); h.expr(smile=1, happy=[(e, 0), (e + .3, 1)]); say(st, h, 'h3', .4); st.bake(); st.area((-.8, .9, 2.3), (.3, 2.8, 1.4), 30, 1.2, (1, .86, .72)); st.cam([(0, (-.76, 1.48, 1.52), (.30, 2.80, 1.38), 46), (d, (-.68, 1.60, 1.52), (.30, 2.80, 1.40), 49)], fstop=2.2, focus=[(0, (.28, 2.70, 1.5))])
@shot('10c', lambda: D('m3') + D('h4') + 3.4)
def f10c(st):
    """a very normal nothing: something glowing behind his back"""
    looks.lounge(st, 'dawn'); m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; t2 = .9 + D('m3') + .7; m.set(pos=(-.80, 2.95, 0), yaw=58, look=[(0, (.10, 2.2, 1.5)), (.5, (.35, 2.3, 1.05)), (t2 - .4, (.35, 2.3, 1.05)), (t2, (.10, 2.2, 1.5))], lean=[(0, 0), (1.0, 7), (t2, 7), (t2 + 1, 1)], side=[(.4, 0), (1.2, -7), (t2, -7), (t2 + .8, 0)]); h.set(pos=(.36, 2.86, 0), yaw=[(0, -60), (.9, -60), (1.7, -36)], look=[(0, (-.70, 2.1, 1.62)), (t2 - .5, (-.70, 2.1, 1.62)), (t2 - .3, (.9, 1.0, 1.9)), (t2 + 1.0, (.9, 1.0, 1.9)), (t2 + 1.4, (-.70, 2.1, 1.62))], tilt=[(t2 - .4, 0), (t2 + .2, -9), (d - .6, 6)])
    h.hands('l', [(0, (.68, 2.92, 1.04), (.2, .5, .5), (0, -1, 0))], curl=.4, pole=(.9, .2, -.4)); say(st, m, 'm3', .9); say(st, h, 'h4', t2); m.expr(browUpL=[(.4, 0), (.9, 1.1)], smile=[(1.6, .1), (t2, .3), (t2 + 1.2, .9)], squint=.2); h.expr(wide=[(.8, 0), (1.4, 1), (t2, .5), (t2 + 1, 0)], smile=[(0, 1), (1.4, .1), (t2 + .6, 1)], happy=[(t2 + 1.6, 0), (t2 + 1.9, 1)]); mugman(st, h, [(0, 0, 0), (d, 0, 0)], -45, 'r', .36, 2.86); st.bake(); q = tab(); glowtab(); carry(st, q, h, 'l', (.12, -.02, 0), (0, 14, 12)); follow_light(st, lambda t: (.76, 2.86, 1.16), .5, (1, .5, .15), .05, 0)
    st.area((-1.6, .6, 2.4), (-.2, 2.8, 1.4), 38, 1.4, (1, .85, .7)); st.cam([(0, (.20, .38, 1.46), (-.18, 2.9, 1.28), 33), (d, (.16, .60, 1.46), (-.18, 2.9, 1.32), 35)], fstop=2.6, focus=[(0, (-.2, 2.8, 1.5))])
@shot('10d', 4.2)
def f10d(st):
    """alone for a moment, HAMUDI looks at what he hid"""
    looks.lounge(st, 'dawn'); h = st.cast('HAMUDI'); A_ = (-2.4, 1.0, 1.5); T = (-.06, 2.46, 1.14); h.set(pos=(.36, 2.86, 0), yaw=-40, lean=4, look=[(0, A_), (1.1, A_), (1.6, T), (3.2, T), (3.6, A_)], tilt=[(1.5, 0), (2.3, 9)]); h.hands('l', [(0, (.10, 2.66, 1.02), (-.50, -.63, .1), (.07, .35, .9)), (1.2, (.03, 2.62, 1.13), (-.50, -.63, .1), (.07, .35, .9))], curl=.03); h.expr(smile=[(1.4, .3), (2.3, 1)], happy=[(2.4, 0), (2.8, 1), (3.3, 1), (3.5, 0)], wide=[(.0, .4), (1.4, 0)]); st.bake(); q = tab(); glowtab(1.1); carry(st, q, h, 'l', (.115, .070, 0), (-52, 0, 290)); follow_light(st, lambda t: (-.10, 2.50, 1.30), .9, (1, .5, .15), .05, 0); st.area((-1.4, 1.2, 2.3), (.3, 2.8, 1.4), 30, 1.2, (1, .86, .72)); st.cam([(0, (-.70, 1.42, 1.62), (.22, 2.72, 1.32), 42), (st.dur, (-.62, 1.52, 1.62), (.22, 2.72, 1.34), 45)], fstop=2.2, focus=[(0, (.28, 2.70, 1.5))])
@shot('11', lambda: 6.6 + D('h5') + 2.6)
def f11(st):
    lev = lambda i, t: .015 + .985 * ease((t - 2.1 - i * .42) / .35) * (1 - .35 * math.exp(-((t - 2.45 - i * .42) / .06) ** 2)); looks.lab(st, 'dawn', level=lev); corridor(st); lab_arms(st); d = st.dur
    for s_, n in ((-1, 'DoorL'), (1, 'DoorR')): o = bpy.data.objects[n]; x0 = o.location.x; animate(o, 'location', 0, lambda t, s_=s_, x0=x0: x0 + s_ * 1.86 * ease((t - .7) / 1.8), d)
    m = st.cast('Man'); h = st.cast('HAMUDI'); m.walk([(-.55, -19.3), (-.60, -10.6)], 1.9, d - .2, .62); h.walk([(.62, -19.45), (.70, -10.9)], 2.0, d - .1, .54); m.set(look=[(0, (0, -10, 1.8)), (5.0, (0, 0, 3)), (6, (-5, -5, 2.4)), (8, (.6, -9, 1.5))]); h.set(look=[(0, (0, -10, 1.6)), (6, (4, 0, 1.6))]); h.hands('l', [(6.2, None), (6.9, (1.15, -13.4, 1.68), (.1, .2, 1), (0, 1, 0)), (7.5, (1.05, -12.9, 1.72), (-.2, .2, 1), (0, 1, 0)), (8.1, (1.2, -12.4, 1.68), (.3, .2, 1), (0, 1, 0)), (8.8, None)], curl=.08); say(st, h, 'h5', 6.6); st.bake(); cue(st, 'door', .7); cue(st, 'power', 2.1); st.cam([(0, (.05, -23.0, 1.50), (0, -10, 1.70), 28), (2.8, (.05, -22.7, 1.52), (0, -10, 1.70), 27), (7.4, (.1, -18.6, 1.9), (0, -7, 1.75), 24), (d, (.5, -15.9, 2.9), (-.1, -5, 1.5), 22)], fstop=0, shake=.4); st.expo = .75
@shot('12a', 5.0)
def f12a(st): shots.s07a(st); cue(st, 'weld', .2)
@shot('12b', 5.0)
def f12b(st): shots.s07b(st)
@shot('13a', 6.0)
def f13a(st): shots.s09a(st); st.cam([(0, (.45, -5.0, 1.58), (2.35, -1.1, 1.30), 28), (6, (.25, -4.2, 1.54), (2.3, -1.0, 1.36), 30)], fstop=2.8, focus=[(0, (2.4, -1.2, 1.5))]); st.expo = .75; PIX and [setattr(o, 'hide_render', True) for o in bpy.data.objects if o.name.startswith('Man')]
@shot('13b', lambda: D('h6') + D('m4') + 2.4)
def f13b(st):
    looks.lab(st, 'dawn'); m = st.cast('Man'); h = st.cast('HAMUDI'); t2 = .6 + D('h6') + .5; m.set(pos=(-.42, .6, 0), yaw=22, look=[(0, (2.0, -2.0, 1.5)), (1.2, (2.0, -2.0, 1.5)), (1.8, (.38, -.1, 1.52))], nod=[(t2, 0), (t2 + .4, 7), (t2 + .8, 0)]); h.set(pos=(.45, .75, 0), yaw=8, look=[(0, (2.0, -2.0, 1.5)), (.6, (-.35, -.05, 1.62))], lean=[(0, 0), (.6, 4)], tilt=[(.4, 0), (1, -8)], shrugl=[(.4, 0), (.8, .5)], shrugr=[(.4, 0), (.8, .5)]); h.expr(smile=1, happy=[(.9, 0), (1.2, 1), (t2, 1), (t2 + .5, 0)]); say(st, h, 'h6', .6); say(st, m, 'm4', t2); m.expr(smile=[(0, .4), (1.6, .4), (t2 + .3, .95)], browUpL=[(1.4, 0), (1.9, 1.1)]); st.bake(); lift_light(st, 0, .6, 50); st.cam([(0, (.10, -1.62, 1.52), (.02, .6, 1.42), 38), (st.dur, (.08, -1.42, 1.52), (.02, .6, 1.44), 40)], fstop=2.4, focus=[(0, (0, .55, 1.5))]); st.expo = .65
# ------------------------------------------------------------------ the idea
def bench2(st, m, h, mx=-.60, hx=.68): m.set(pos=(mx, 5.02, 0), yaw=16, lean=6, crouch=.03); h.set(pos=(hx, 5.0, 0), yaw=-14, lean=5); m.hands('r', [(0, (mx - .26, 4.52, .985), (.1, -1, -.05), (0, 0, -1))], curl=.12); h.hands('r', [(0, (hx - .28, 4.52, .985), (0, -1, -.05), (0, 0, -1))], curl=.1); h.hands('l', [(0, (hx + .18, 4.52, .985), (0, -1, -.05), (0, 0, -1))], curl=.1)
@shot('14a', lambda: D('m5') + D('h7') + 3.4)
def f14a(st):
    looks.lab(st, 'day', key=.8); holo_ff(st); m = st.cast('Man'); h = st.cast('HAMUDI'); bench2(st, m, h); t2 = 1.0 + D('m5') + .8; c = (0, 4, 1.27); m.set(look=[(0, c), (t2 + .3, c), (t2 + .9, (.5, 4.8, 1.5))]); h.set(look=[(0, c), (t2 - .8, c), (t2 - .3, (-.45, 3.9, 1.6))], tilt=[(t2 - .8, 0), (t2, 9)])
    m.hands('l', [(.2, (-.30, 4.55, 1.05), (.4, -1, .1), (.2, 0, -1)), (1.6, (-.22, 4.50, 1.26), (.5, -.8, .5), (.7, 0, .5)), (t2 - .6, (-.16, 4.44, 1.34), (.6, -.8, .45), (.7, 0, .6)), (t2 + .6, (-.35, 4.55, .985), (.4, -1, -.05), (0, 0, -1))], curl=[(0, .2), (1.6, .12)]); say(st, m, 'm5', 1.0); say(st, h, 'h7', t2); m.expr(smile=[(0, .3), (3, .85), (t2 + .5, .2)], browUp=[(1, .2), (2, .9), (t2, .3)], eyewide=[(1, 0), (2, .4), (t2, 0)]); h.expr(flat=[(t2 - .3, 0), (t2, .8)], smile=.4); st.bake(); lift_light(st, -.4, 4.9, 60); st.cam([(0, (.34, 1.75, 1.58), (0, 4.7, 1.35), 34), (st.dur, (.12, 2.15, 1.55), (0, 4.7, 1.38), 37)], fstop=2.8, focus=[(0, (0, 4.6, 1.5))])
@shot('14b', lambda: D('m6') + D('h8') + 2.8)
def f14b(st):
    looks.lab(st, 'day', key=.8); holo_ff(st, 1.20, 2.5); m = st.cast('Man'); h = st.cast('HAMUDI'); bench2(st, m, h, -.45, .55); t2 = .6 + D('m6') + .9; m.set(look=[(0, (.45, 4.25, 1.52)), (1.7, (.45, 4.25, 1.52)), (2.3, (0, 4, 1.27)), (t2 + .4, (0, 4, 1.27)), (t2 + .9, (.45, 4.25, 1.52))], tilt=[(0, 3), (1, -5)]); h.set(look=[(0, (-.40, 4.3, 1.6)), (1.9, (-.40, 4.3, 1.6)), (2.4, (0, 4, 1.25)), (t2 - .2, (-.40, 4.3, 1.6))], tilt=[(t2 - .3, 0), (t2 + .3, 9)]); say(st, m, 'm6', .6); say(st, h, 'h8', t2)
    m.expr(smile=[(0, .4), (1.6, 1), (t2 + .6, .9), (t2 + 1.2, .3)], browUp=[(.3, 0), (.8, 1.1), (2, .3)], eyewide=[(.3, 0), (.8, .6), (2, 0)]); h.expr(smile=.6, wide=[(t2 - .2, 0), (t2 + .2, .6)]); m.hands('l', [(0, (-.30, 4.55, .985), (.4, -1, -.05), (0, 0, -1)), (.4, (-.18, 4.5, 1.12), (.4, -.8, .4), (.5, 0, .8)), (.9, (-.02, 4.46, 1.34), (.5, -.6, .7), (.2, -.4, .9)), (2.0, (-.18, 4.5, 1.1), (.4, -.9, .2), (.3, 0, -.9)), (2.6, (-.30, 4.55, .985), (.4, -1, -.05), (0, 0, -1))], curl=.1); st.bake(); lift_light(st, -.3, 4.9, 50); st.cam([(0, (.02, 2.62, 1.52), (.04, 4.88, 1.44), 38), (st.dur, (-.03, 2.80, 1.50), (.04, 4.88, 1.46), 40)], fstop=2.2, focus=[(0, (0, 4.82, 1.55))])
@shot('14c', lambda: D('m7') + D('h9') + 4.2)
def f14c(st):
    looks.lab(st, 'day', key=.8); t2 = .6 + D('m7') + .4; tx = t2 + D('h9') + .2; ex = lambda t: ease((t - tx) / 1.3); holo_ff(st, 1.30, 3.2, ex); m = st.cast('Man'); h = st.cast('HAMUDI'); bench2(st, m, h, -.32, .80); m.set(yaw=6, lean=8, look=[(0, (.60, 4.2, 1.5)), (t2 + .6, (.60, 4.2, 1.5)), (t2 + 1.3, (0, 4, 1.30))], shrugl=[(.4, 0), (.9, 1), (1.7, 0)], shrugr=[(.4, 0), (.9, 1), (1.7, 0)]); h.set(look=[(0, (-.25, 4.2, 1.6)), (tx, (-.25, 4.2, 1.6)), (tx + .5, (0, 4, 1.24))], tilt=[(t2, 0), (t2 + .5, -8)])
    for sd, sg in (('l', 1), ('r', -1)): m.hands(sd, [(t2, (-.16 + sg * .24, 4.60, 1.0), (0, -1, 0), (0, 0, -1)), (tx - .1, (-.12 + sg * .11, 4.62, 1.38), (-sg * .1, -.8, .55), (-sg, 0, 0)), (tx + 1.3, (-.12 + sg * .42, 4.62, 1.46), (sg * .15, -.8, .6), (-sg, 0, 0))], curl=[(tx, .42), (tx + 1.2, .10)])
    say(st, m, 'm7', .6); say(st, h, 'h9', t2); m.expr(smile=[(0, .2), (1.4, .9), (st.dur, 1)], browUp=[(.4, 0), (.8, 1), (2, .2), (tx, .2), (tx + 1, .9)]); h.expr(happy=[(t2, 0), (t2 + .3, 1), (tx, 1), (tx + .3, 0)], wide=[(tx + .3, 0), (tx + .8, 1)], smile=1); cue(st, 'holo', tx); st.bake(); lift_light(st, 0, 4.9, 60); st.cam([(0, (-.50, 2.25, 1.68), (.12, 4.5, 1.38), 34), (st.dur, (-.12, 2.12, 1.64), (.12, 4.6, 1.42), 33)], fstop=2.8, focus=[(0, (0, 4.7, 1.5)), (tx, (0, 4.7, 1.5)), (tx + 1, (0, 4.2, 1.45))])
# ================================================================== the fall
@shot('15a', 4.0, 1)
def f15a(st): shots.s12a(st); PIX and [setattr(o, 'hide_render', True) for o in bpy.data.objects if o.name.startswith(('FACore', 'FACage'))]; cue(st, 'weld', 1.2)
@shot('15b', 3.5)
def f15b(st): shots.s08a(st)
@shot('15c', 3.5)
def f15c(st): shots.s08b(st); cue(st, 'hum', 1.8)
@shot('15d', 3.0, 1)
def f15d(st): shots.s12b(st); cue(st, 'spin', .4)
FX, FY = 0., -1.2
def openfloor(st, key=.85, tm='day'): looks.lab(st, tm, key=key); lift_light(st, -.2, FY, 60); a = st.area((2.4, FY - 1.8, 2.2), (.4, FY, 1.2), 22, 1.2, (.72, .84, 1)); a.visible_glossy = False; st.expo = .35
def corelight(P, fn, dur):
    b = P['core'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f in range(1, int(dur * 24) + 1): b.default_value = float(fn((f - 1) / 24)); b.keyframe_insert('default_value', frame=f)
def ffly(st, path, on=None, scale=1.35, stop=1e9, glow=3.2, wob=None):
    """the Firefly on a free path; on(t) light 0..1, rotors run out after `stop`"""
    f, r_, P = mk(st, kit.firefly, 'FA'); f.scale = (scale,) * 3; ff_anim(st, f, r_, path, wob); on = on or (lambda t: 1.); corelight(P, lambda t: .05 + 16 * on(t), st.dur); l = follow_light(st, path, glow, dz=.05); animate(l.data, 'energy', 0, lambda t: glow * on(t), st.dur)
    if stop < st.dur:
        for i, b in enumerate(r_): b.animation_data_clear(); animate(b, 'rotation_euler', 2, lambda t, i=i: (1 if i % 2 else -1) * (46 * min(t, stop) + (10 * (1 - math.exp(-(t - stop) * 1.6)) if t > stop else 0)), st.dur)
    return f, r_, P
def spl(k):
    from scipy.interpolate import PchipInterpolator, CubicSpline; T_ = np.array([a[0] for a in k]); X = np.array([a[1] for a in k], float); c = CubicSpline(T_, X, bc_type='clamped'); return lambda t: V(c(min(max(t, T_[0]), T_[-1])))
PALM = V((-.12, FY - .44, 1.24))
def cupped(m, c=PALM, up=.0): m.hands('l', [(0, tuple(c + V((-.040, .110, -.064))), (.42, -.9, .06), (0, 0, 1)), (9, tuple(c + V((-.040, .110, -.064 + up))), (.42, -.9, .06), (0, 0, 1))], curl=.14, pole=(.5, .6, -1))
@shot('16a', lambda: D('m8') + D('h10') + 4.6)
def f16a(st):
    openfloor(st, .7); m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; tl = .9 + D('m8') + .5; t2 = tl + .8; p = tuple(PALM + V((0, 0, .05))); up_ = .016 if PIX else 0; m.set(pos=(-.42, FY, 0), yaw=16, lean=6, look=p); h.set(pos=(.42, FY + .06, 0), yaw=-26, lean=[(0, 5), (2, 11)], look=p, tilt=[(tl, 0), (tl + 1, 8)]); cupped(m); say(st, m, 'm8', .9); say(st, h, 'h10', t2); m.expr(browIn=[(0, .7), (tl, .6), (tl + .7, .1)], press=[(0, .3), (.7, 0)], smile=[(tl, 0), (tl + 1.0, .8)], eyewide=[(tl, 0), (tl + .4, .9)], browUp=[(tl, 0), (tl + .5, 1)]); h.expr(wide=[(tl, .2), (tl + .5, 1)], smile=[(0, .2), (tl + 1, 1)]); on = lambda t: 0 if t < tl - .5 else (.25 if t < tl - .4 else 0) if t < tl - .1 else ease((t - tl + .1) / .5); st.bake(); cue(st, 'magic', tl); cue(st, 'spin', tl)
    ffly(st, lambda t: PALM + V((0, 0, up_ + .010 * ease((t - tl) / .6) + .035 * ease((t - t2 - .5) / 1.6))), on, 1.25, glow=3.4); st.cam([(0, (.14, FY - 1.72, 1.50), (.02, FY - .1, 1.44), 40), (d, (.10, FY - 1.50, 1.48), (.02, FY - .1, 1.46), 42)], fstop=2.2, focus=[(0, (-.1, FY - .25, 1.48))])
F1 = spl([(0, PALM + V((0, 0, .05))), (1.2, PALM + (V((.0, 0, .22)) if not PIX else V((.15, -.14, .20)))), (2.2, (.15, FY - .75, 1.85) if not PIX else (.24, FY - .80, 1.92)), (3.2, (.95, FY - .9, 2.15)), (4.3, (.55, FY + .5, 2.35) if not PIX else (.62, FY - 1.05, 2.28)), (5.4, (-.75, FY + .45, 2.30) if not PIX else (-.55, FY - 1.05, 2.25)), (6.4, (-1.05, FY - .8, 2.05)), (7.6, (-.05, FY - 1.0, 2.0)), (9.0, (.1, FY - .8, 2.1))])
def watchers(st, tgt, n=4, cheer=None):
    def pl(i, u):
        x = (-1.55, 1.6, -2.2, 2.25)[i]; y = FY + (1.0, 1.1, 2.2, 2.3)[i]; u.set(pos=(x, y, 0), yaw=-10 if x > 0 else 10, look=tgt); u.expr(smile=1, wide=.5)
        if cheer: u.expr(happy=[(cheer, 0), (cheer + .4, 1)]); [u.hands(s, [(cheer + .1 * i, None), (cheer + .6 + .1 * i, (x + g * .30, y - .15, 1.75), (g * .2, 0, 1), (0, -1, 0))] + [(cheer + .9 + .1 * i + .25 * k, (x + g * (.30 + (.06 if k % 2 else -.04)), y - .15, 1.75 + (.07 if k % 2 else 0)), (g * .2, 0, 1), (0, -1, 0)) for k in range(8)], curl=.1) for s, g in (('l', 1), ('r', -1))]
    return units(st, n, pl)
@shot('16b', lambda: max(8.6, D('h11') + 6))
def f16b(st):
    openfloor(st, .8); m = st.cast('Man'); h = st.cast('HAMUDI'); L_ = [(t, tuple(F1(t))) for t in np.arange(0, st.dur + .1, .25)]; m.set(pos=(-.42, FY, 0), yaw=[(0, 14), (3, 14), (4.4, 30), (6.2, -12), (8, 6)], look=L_, lean=[(0, 5), (2, -3)]); h.set(pos=(.45, FY + .06, 0), yaw=[(0, -20), (4, 10), (6, -28)], look=L_, tilt=[(1, 0), (4, 6)]); cupped(m); m.hand['l'] = [(a, b, c, e) for a, b, c, e in m.hand['l'][:1]] + [(1.6, *m.hand['l'][0][1:]), (3.2, None)] if hasattr(m, 'hand') else 0; watchers(st, L_); say(st, h, 'h11', 3.0); m.expr(smile=[(.6, .2), (2.6, 1)], eyewide=[(.4, 0), (1.4, .8), (5, .3)], browUp=[(.6, .2), (1.8, 1), (6, .4)], open=[(1.6, 0), (2.6, .35), (6, .1)]); h.expr(wide=[(0, .6), (3, .8), (4.6, 0)], happy=[(4.4, 0), (4.8, 1)], smile=1); h.hands('l', [(2.6, None), (3.3, (.80, FY - .25, 1.62), (.2, 0, 1), (0, -1, 0)), (3.6, (.86, FY - .25, 1.74), (.2, 0, 1), (0, -1, 0)), (3.9, (.80, FY - .25, 1.62), (.2, 0, 1), (0, -1, 0)), (4.2, (.86, FY - .25, 1.74), (.2, 0, 1), (0, -1, 0))] + ([] if not PIX else [(4.75, (.66, FY - .48, 1.15), (0, -.8, .5), (-.6, 0, .4))]) + [(5.2, None)], curl=.3); st.bake(); cue(st, 'fly', 1.0); ffly(st, F1, None, 1.75, glow=6); st.cam([(0, (.10, FY - 2.5, 1.45), (.0, FY, 1.45), 32), (3, (.15, FY - 3.3, 1.35), (0, FY, 1.60), 28), (st.dur, (.50, FY - 3.6, 1.25), (0, FY, 1.66), 27)], fstop=2.8, focus=[(0, (0, FY - .1, 1.5))])
TF = 2.7                       # start of the drop
FLOOR = V((.06, FY - .62, .028))
F2a = spl([(0, (-.45, FY - .5, 2.05)), (.8, (.0, FY - .55, 2.10)), (1.3, (.12, FY - .55, 2.12)), (1.55, (.32, FY - .5, 1.98)), (1.8, (.0, FY - .62, 2.08)), (2.1, (.36, FY - .55, 1.92)), (2.35, (.0, FY - .62, 2.06)), (TF, FLOOR + V((.0, 0, 2.05)))])
def F2(t):
    if t < TF: return F2a(t)
    b = t - TF - .62; return V((FLOOR.x, FLOOR.y, max(FLOOR.z, FLOOR.z + 2.05 - 5.33 * (t - TF) ** 2))) if b < 0 else FLOOR + V((.10 * min(1, b * 1.6), -.04 * min(1, b * 1.6), .16 * abs(math.sin(b * 8.5)) * math.exp(-b * 6)))
def fade2(t): return 1. if t < 1.35 else (.15 if int(t * 14) % 3 else .9) if t < TF else max(0., .5 - (t - TF) * .6) * (1 if int(t * 11) % 2 else .3)
@shot('17a', lambda: max(5.0, 1.9 + D('m9') + .4), 1)
def f17a(st):
    openfloor(st, .8); m = st.cast('Man'); h = st.cast('HAMUDI'); L_ = [(t, tuple(F2(t))) for t in np.arange(0, 4.2, .125)]; m.set(pos=(-.42, FY, 0), yaw=8, look=L_, lean=[(1.4, -2), (2.4, 6), (TF + .4, 26), (TF + 1.2, 16)], crouch=[(2.2, .01), (TF + .5, .16), (TF + 1.4, .08)]); h.set(pos=(.55, FY + .06, 0), yaw=-14, look=L_); say(st, m, 'm9', 1.6); m.expr(smile=[(0, 1), (1.2, .8), (1.6, 0)], eyewide=[(1.2, .2), (1.6, 1)], browIn=[(1.3, 0), (1.7, 1)], sad=[(TF + .3, 0), (TF + 1, .7)]); h.expr(wide=[(1.3, .3), (1.7, 1)], smile=[(1.2, 1), (1.8, 0)], sad=[(TF + .5, 0), (TF + 1, .7)]); reach = lambda sg: [(TF - .5, None), (TF + .30, ((-.10 if not PIX else -.27) + sg * .15, FY - .58, 1.02), (0, -1, .1), (0, 0, 1)), (TF + .62, ((-.10 if not PIX else -.27) + sg * .14, FY - .62, .84), (0, -1, -.1), (0, 0, 1)), (TF + 1.6, (-.30 + sg * .20, FY - .50, .86), (0, -1, -.3), (0, 0, 1))]
    m.hands('l', reach(1), curl=.15); m.hands('r', reach(-1), curl=.15); watchers(st, L_, 2); st.bake(); cue(st, 'sputter', 1.3); cue(st, 'crash', TF + .62); ffly(st, F2, fade2, 1.75, TF, 6, lambda t: (0, 0, 0) if t < 1.3 else (.45 * math.sin(t * 19), .4 * math.cos(t * 16), 0) if t < TF else (.5 * ease((t - TF) / .4), .35 * ease((t - TF) / .4), 0)); st.cam([(0, (.35, FY - 3.5, 1.35), (0, FY, 1.44), 28), (TF - .1, (.35, FY - 3.45, 1.32), (0, FY, 1.38), 28), (TF + .7, (.34, FY - 3.4, 1.25), (.02, FY, .93 if not PIX else .74), 28 if not PIX else 26), (st.dur, (.33, FY - 3.3, 1.20), (.02, FY, .90 if not PIX else .72), 29 if not PIX else 26)], fstop=2.8, focus=[(0, (0, FY - .3, 1.3))], shake=.6)
@shot('17b', 4.6)
def f17b(st):
    """on the floor. the light goes out"""
    openfloor(st, .5); m = st.cast('Man'); c = FLOOR + V((.10, -.04, 0)); m.set(pos=(-.36, FY + .55, 0), yaw=5, look=tuple(c)); st.bake(); on = lambda t: (.55 + .25 * math.sin(t * 21)) * (1 - ease((t - 1.2) / 1.6)) + (.35 if 3.0 < t < 3.08 else 0); cue(st, 'dying', .2); ffly(st, lambda t: c, on, 1.4, 0, 1.6, lambda t: (.22, .16, .4)); st.cam([(0, (.62, FY - 1.95, .26), tuple(c + V((-.02, .06, .05))), 45), (st.dur, (.54, FY - 1.84, .21), tuple(c + V((-.02, .06, .045))), 50)], fstop=2.2, focus=[(0, tuple(c + V((0, 0, .03))))], shake=.2)
def fsit(a, x, y, yaw=0, sp=.17, fwd=.60):
    a.set(pos=(x, y, 0), yaw=yaw, crouch=a.hip0.z - (.135 if a.kind == 'human' else .125)); a.feet = {'l': (x + sp, y - fwd, 0, 8), 'r': (x - sp, y - fwd, 0, -8)}
SX, SY = -.44, FY
def holding(m, z=.58, y=-.36, x=SX, amp=0): 
    for sd, sg in (('l', 1), ('r', -1)): m.hands(sd, [(0, (x + sg * .100, SY + y + .06, z - .045), (-sg * .30, -.8, .1), (-sg * .3, 0, .9))], curl=.22, pole=(sg * .8, .4, -.6))
def dead(st, m, x=SX, z=.632, y=-.36, on=None, scale=1.25): f, r_, P = mk(st, kit.firefly, 'FA'); f.scale = (scale,) * 3; f.location = (x, SY + y - .02, z); f.rotation_euler = (.12, .16, .5); corelight(P, on or (lambda t: .0), st.dur); return f, r_, P
def floorlight(st, low=1.): lift_light(st, -.1, FY, 26 * low, 2.3, 1.3); a = st.area((1.7, FY - 1.3, 1.3), (0, FY, .8), 9 * low, .9, (.70, .82, 1)); a.visible_glossy = False
@shot('18a', lambda: D('m10') + 6.0)
def f18a(st):
    looks.lab(st, 'dusk', key=.40); floorlight(st, 1.2); st.expo = .55; m = st.cast('Man'); fsit(m, SX, SY); d = st.dur; c = (SX, SY - .36, .60); m.set(lean=[(0, 7), (d, 4)], look=[(0, c), (2.4, c), (3.4, (.5, SY - 3, .5)), (d - 1.6, (.5, SY - 3, .5)), (d - .6, c)], breath=[(0, 1), (1.6, 2.4), (3, 1.2)]); holding(m); say(st, m, 'm10', 3.0); m.expr(sad=[(0, .8), (d, .9)], browIn=.9, mouthsad=[(0, .8), (2.8, .7), (3.2, .3), (d - 1.4, .4), (d - .6, .9)]); m.blinks = [1.2, 2.6, d - 1.4]; st.bake(); dead(st, m); st.cam([(0, (.62, SY - 2.7, .98), (SX + .05, SY, .84), 38), (d, (.42, SY - 2.25, .98), (SX + .02, SY, .92), 42)], fstop=2.4, focus=[(0, (SX, SY - .1, 1.0))], shake=.25)
@shot('18b', 6.2)
def f18b(st):
    """wide and silent: the big lab, one small man on the floor. HAMUDI comes"""
    looks.lab(st, 'dusk', key=.40); floorlight(st, 1.2); st.expo = .55; m = st.cast('Man'); h = st.cast('HAMUDI'); fsit(m, SX, SY); m.set(lean=16, look=(SX, SY - .4, .55)); holding(m); m.expr(sad=.9, browIn=.9, mouthsad=.8); h.walk([(3.2, FY - 1.0), (1.4, FY - .4), (.52, FY)], .9, 5.6, .46, soft=.4); h.set(look=(SX, SY, .9), yaw=0, tilt=[(4, 0), (5.4, 8)]); h.expr(sad=.7, smile=0); st.bake(); dead(st, m); st.cam([(0, (1.5, FY - 6.2, 1.9), (.1, FY, 1.05), 27), (st.dur, (1.2, FY - 5.4, 1.65), (.05, FY, .98), 28)], fstop=0, shake=.25)
def pair(st, key=.40): looks.lab(st, 'dusk', key=key); floorlight(st, 1.3); st.expo = .55; m = st.cast('Man'); h = st.cast('HAMUDI'); fsit(m, SX, SY); fsit(h, .40, SY + .02, 4); return m, h
def knees(h, x=.40): [h.hands(sd, [(0, (x + sg * .17, SY - .33, .50), (-sg * .1, -.9, -.25), (0, 0, -1))], curl=.35, pole=(sg * .8, .5, -.4)) for sd, sg in (('l', 1), ('r', -1))]
@shot('19a', lambda: D('h12') + D('m11') + 4.4, 1)
def f19a(st):
    m, h = pair(st); d = st.dur; t1 = 1.7; t2 = t1 + D('h12') + .5; hz = h.hip0.z; h.set(crouch=[(0, hz - .30), (.42, hz - .115), (.6, hz - .16), (.8, hz - .125)], side=[(0, 5), (.5, -6), (1.0, 2), (1.4, 0)], look=[(0, (.4, SY - 1, .3)), (.9, (.4, SY - 1, .3)), (1.5, (-.26, SY - .62, .98)), (d, (-.26, SY - .62, .98))], tilt=[(1.2, 0), (1.8, 8)], lean=8); c = (SX, SY - .36, .60); m.set(lean=14, look=[(0, c), (.5, c), (.9, (.2, SY - .6, .85)), (1.6, c), (t2 - .3, c), (t2 + .2, (.22, SY - .7, .92)), (d - .9, (.22, SY - .7, .92)), (d - .3, c)], shift=[(.35, 0), (.45, -.012), (.6, 0)]); holding(m); knees(h); say(st, h, 'h12', t1); say(st, m, 'm11', t2); m.expr(sad=[(0, .8), (t2, .5)], browIn=.7, mouthsad=[(0, .6), (t2 - .1, .4), (t2, .1), (d, .4)], press=[(d - 1.0, 0), (d - .6, .4)]); h.expr(smile=[(1.4, 0), (2, .5)], wide=[(0, .8), (1.2, 0)]); st.bake(); dead(st, m); cue(st, 'plop', .38); st.cam([(0, (.05, SY - 2.75, .95), (-.01, SY, .80), 36), (d, (.02, SY - 2.45, .95), (-.01, SY, .84), 38)], fstop=2.6, focus=[(0, (0, SY - .1, .95))], shake=.25)
@shot('19b', lambda: D('h13') + D('h14') + 3.4)
def f19b(st):
    m, h = pair(st); t1 = .7; t2 = t1 + D('h13') + 1.1; h.set(look=[(0, (-.26, SY - .62, .98)), (t1 + .5, (.2, SY - 2, .5)), (t2 - .5, (.2, SY - 2, .5)), (t2, (-.26, SY - .62, .98))], tilt=[(t2 - .2, 0), (t2 + .6, 8)], lean=8); m.set(lean=14, look=(SX, SY - .36, .60)); holding(m); knees(h); say(st, h, 'h13', t1); say(st, h, 'h14', t2); h.expr(smile=[(0, .2), (t2, .3), (t2 + 1.4, .8)], sad=[(0, .3), (t2, .1)]); h.blinks = [t1 + 1.5, t2 - .3]; st.bake(); dead(st, m); f = face(h, 1); keylight(st, h, 5, -30, dist=1.0, size=.6); st.cam([(0, (-.20, SY - 1.45, .98), tuple(f + V((-.02, 0, -.07))), 44), (st.dur, (-.16, SY - 1.28, .99), tuple(f + V((-.02, 0, -.05))), 48)], fstop=1.9, focus=lambda t: tuple(face(h, t)), shake=.2)
@shot('19c', lambda: D('h15') + D('m12') + 6.2)
def f19c(st):
    """his face: he listens, he nearly smiles, he says it"""
    m, h = pair(st); d = st.dur; t1 = .8; t2 = t1 + D('h15') + 2.3; c = (SX, SY - .36, .60); H_ = (.20, SY - .78, .94); m.set(lean=[(0, 14), (t2 - 1, 14), (t2 + .3, 6)], look=[(0, c), (t1 + .8, c), (t1 + 1.5, H_), (t2 - 1.4, H_), (t2 - .8, c), (t2 + .6, c), (t2 + 1.1, H_)] if not PIX else [(0, c), (t1 + .8, c), (t1 + 1.5, H_), (t2 - 1.6, H_), (t2 - 1.2, c), (t2 - .45, c), (t2 - .05, H_)], breath=[(0, 1), (t2 - 1.1, 2.6), (t2, 1)], shrugl=[(t2 - 1.4, 0), (t2 - .6, .4), (t2, 0)], shrugr=[(t2 - 1.4, 0), (t2 - .6, .4), (t2, 0)]); h.set(look=(-.26, SY - .62, .98), lean=8, tilt=5); holding(m); knees(h); say(st, h, 'h15', t1); say(st, m, 'm12', t2); m.expr(sad=[(0, .8), (t1 + 2, .5), (t2, 0)], browIn=[(0, .8), (t2, .4), (t2 + 1, .2)], mouthsad=[(0, .6), (t1 + 1.5, .2), (t2 - 1.5, 0)], smile=[(t2 - 1.2, 0), (t2 - .2, .35), (t2 + 1.4, 1)], browUp=[(t2 - .1, 0), (t2 + .4, .6)]); m.blinks = [1.4, t2 - 1.5, t2 - .5]; h.expr(smile=1); st.bake(); dead(st, m); f0, f1 = face(m, 1), face(m, d - .3); keylight(st, m, 5, 35, dist=1.0, size=.6)
    st.cam([(0, (.0, SY - 1.75, .98), tuple(f0 + V((.06, 0, -.04))), 40), (d, (-.08, SY - 1.46, 1.0), tuple(f1 + V((.03, 0, .0))), 43)], fstop=1.9, focus=lambda t: tuple(face(m, t)), shake=.2)
@shot('19d', lambda: D('h16') + 3.4, 1)
def f19d(st):
    m, h = pair(st, .55); t1 = .5; up = 1.7; hz, mz = h.hip0.z, m.hip0.z; P1 = lambda sg, x: (x + sg * .26, SY - .22, 1.42); h.set(look=[(0, (-.26, SY - .62, .98)), (1.6, (-.26, SY - .62, .98)), (2.4, (-.26, SY - .62, 1.0))], lean=6, side=[(t1, 0), (t1 + .3, -5), (t1 + .6, 4), (t1 + .9, 0)]); [h.hands(sd, [(t1 - .3, (.40 + sg * .17, SY - .33, .50), (-sg * .1, -.9, -.25), (0, 0, -1)), (t1 + .15, P1(sg, .4), (sg * .15, 0, 1), (0, -1, 0)), (t1 + 1.2, P1(sg, .4), (sg * .15, 0, 1), (0, -1, 0)), (t1 + 2.0, (.40 + sg * .17, SY - .33, .50), (-sg * .1, -.9, -.25), (0, 0, -1))], curl=.2, pole=(sg * .8, .5, -.4)) for sd, sg in (('l', 1), ('r', -1))]; m.set(lean=[(0, 8), (1, 3)], look=(.22, SY - .72, 1.0)); holding(m); say(st, h, 'h16', t1); h.expr(smile=1, happy=[(t1, 0), (t1 + .25, 1)]); m.expr(smile=[(0, .8), (.9, 1)], open=[(.8, 0), (1.1, .4), (2, .1)], browUp=[(.5, 0), (.9, .8)], happy=[(.9, 0), (1.3, .6)]); st.bake(); dead(st, m, on=lambda t: .25 * ease((t - 2.2) / .1) * (1 if t < 2.35 or t > 2.6 else 0)); cue(st, 'magic', 2.2); st.cam([(0, (.05, SY - 2.45, .95), (-.01, SY, .92), 34), (st.dur, (.05, SY - 2.5, .97), (-.01, SY, .92), 34)], fstop=2.6, focus=[(0, (0, SY - .1, .95))], shake=.25)
@shot('20', lambda: max(10., 5.0 + D('m14') + D('h17') + 2.4), 1)
def f20(st):
    old = shots.vo; shots.vo = lambda k: (VD if IDX else SCR + '/toon/vo/') + (k if not IDX else {'m8': 'm13', 'm9': 'm14', 'h9': 'h17'}[k]) + '.wav'; shots.s14(st); shots.vo = old; st.lines += [('m13', .8), ('m14', 4.9), ('h17', 6.8)]; lift_light(st, 0, 5, 30); cue(st, 'paper', 3.4)
PB = V((-.08, 4.52, 1.30))
@shot('21a', lambda: D('m15') + 5.4)
def f21a(st):
    """evening: it lights up again, and this time it stays"""
    looks.lab(st, 'dusk', key=.30); m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; tl = 1.6; pth = lambda t: PB + V((.004 * math.sin(t * 3) + .15 * ease((t - tl - 1.0) / 2.4), 0, .02 + .16 * ease((t - tl - 1.0) / 2.4))); L_ = [(t, tuple(pth(t))) for t in np.arange(0, d, .25)]; m.set(pos=(-.42, 5.05, 0), yaw=14, lean=5, look=L_); h.set(pos=(.44, 5.1, 0), yaw=-24, lean=8, look=L_, tilt=[(tl, 0), (tl + 1.4, 8)]); m.hands('l', [(0, tuple(PB + V((-.040, .110, -.046))), (.42, -.9, .06), (0, 0, 1))], curl=.14, pole=(.5, .6, -1)); say(st, m, 'm15', tl + 1.0); m.expr(browIn=[(0, .7), (tl + .4, .5)], smile=[(tl, 0), (tl + 1, .6), (d, 1)], eyewide=[(tl, .1), (tl + .5, .7), (d, .2)], browUp=[(tl, 0), (tl + .6, .8)]); h.expr(wide=[(tl, .2), (tl + .5, 1)], smile=[(0, .2), (tl + 1, 1)]); st.bake(); cue(st, 'magic', tl); cue(st, 'spin', tl); ffly(st, pth, lambda t: ease((t - tl) / .7), 1.3, glow=7); st.area((-1.6, 2.6, 2.4), (0, 5, 1.4), 24, 1.6, (1, .80, .64)); st.cam([(0, (.16, 3.05, 1.50), (.0, 4.9, 1.46), 40), (d, (.10, 3.25, 1.48), (.0, 4.9, 1.50), 43)], fstop=2.0, focus=[(0, (-.05, 4.85, 1.5))]); st.expo = .5
@shot('21b', 8.4)
def f21b(st):
    """it lands on HAMUDI's head. gently"""
    looks.lab(st, 'dusk', key=.32); m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; land = 5.6; X = .46; pth = spl([(0, (-.1, 4.5, 1.62) if not PIX else (.04, 4.45, 1.74)), (1.4, (-.55, 4.35, 1.95) if not PIX else (-.12, 4.35, 2.02)), (2.8, (-.1, 4.2, 2.15)), (4.0, (.50, 4.55, 2.05)), (4.8, (X, 4.98, 1.86)), (land, (X, 5.07, 1.648)), (d + 1, (X, 5.07, 1.648))]); L_ = [(t, tuple(pth(t))) for t in np.arange(0, land, .25)]; m.set(pos=(-.42, 5.05, 0), yaw=[(0, 12), (4, 12), (5, 20)], look=L_[:20] + [(land - .5, (X - .1, 4.62, 1.75)), (land + .2, (X - .12, 4.5, 1.60))]); h.set(pos=(X, 5.1, 0), yaw=-10, look=L_[:19] + [(land - .4, (.42, 3, 1.75)), (land + .8, (.42, 3, 1.62)), (land + 1.5, (-.4, 4.5, 1.6))], breath=0); m.expr(smile=[(0, .8), (land, .8), (land + .5, 1)], open=[(land + .2, 0), (land + .6, .4), (d, .15)], happy=[(land + .3, 0), (land + .8, .7)]); h.expr(wide=[(3.6, .3), (land - .6, 1), (land + .7, 1), (land + 1.1, 0)], smile=[(0, 1), (land - .5, .3), (land + 1, 1)], happy=[(land + 1.2, 0), (land + 1.5, 1)]); st.bake(); cue(st, 'fly', .2); cue(st, 'set', land); f, r_, P = mk(st, kit.firefly, 'FA'); f.scale = (1.6,) * 3; corelight(P, lambda t: 16, d); on_head(st, h, f, r_, fly=pth, land=land, **({'base': tuple(V(shots.HEAD_TOP) + V((0, 0, .022)))} if PIX else {})); follow_light(st, pth, 7, dz=.05); st.area((-1.6, 2.6, 2.4), (0, 5, 1.4), 30, 1.6, (1, .80, .64)); st.cam([(0, (.25, 2.4, 1.50), (.02, 4.8, 1.60), 33), (d, (.12, 2.75, 1.50), (.04, 4.9, 1.55), 36)], fstop=2.2, focus=[(0, (0, 4.95, 1.55))]); st.expo = .5
# ================================================================== the evening
def gm(st, tr, mside=0, hside=0, start=60, mx=-.52, hx=.50, wob=(1, 1)):
    couch(st); tv(st, 'game', start); st.area((-.3, -2.2, 2.0), (0, .4, 1.1), 20, 1.2, (1, .82, .72)).visible_glossy = False; m = st.cast('Man'); h = st.cast('HAMUDI'); sit(m, mx); sit(h, hx); c1 = pads(st, m, mx, .02, 'white', wob_=wob[0]); c2 = pads(st, h, hx, .06, 'orange', wob_=wob[1]); st.expo = .5; return m, h, c1, c2
TV = (0, -3.8, 1.4)
@shot('22a', lambda: max(5.6, D('m16') + 3.2))
def f22a(st):
    m, h, c1, c2 = gm(st, 0); ln = [(0, 0), (.8, 12), (1.7, -10), (2.6, 13), (3.6, -8), (5, 9), (6.4, -9)]; m.set(side=ln, look=TV, lean=[(0, 6), (5, 14)]); h.set(side=[(t, -a * .35) for t, a in ln], look=TV, lean=4, tilt=[(0, 0), (2, 5), (4, -4)]); say(st, m, 'm16', 2.0); m.expr(open=[(1.8, 0), (2.0, .35), (2.0 + D('m16'), .25), (2.4 + D('m16'), 0)], browUp=[(1.8, 0), (2.1, .9)], sad=[(1.8, 0), (2.2, .5)], eyewide=[(1, .2), (2, 1)], browIn=[(1.4, 0), (2.2, .9)], browDn=[(0, .4), (1.4, 0)], press=[(0, .5), (1.8, 0)]); h.expr(smile=1, happy=[(3.6, 0), (4, 1)]); st.bake(); padobj(st, c1, 'white', lambda t: math.radians(Track(ln)(t) * 1.4)); padobj(st, c2, 'orange'); st.cam([(0, (.26, -2.35, 1.14), (-.02, .55, 1.02), 33), (st.dur, (.10, -2.05, 1.14), (-.02, .55, 1.04), 34)], fstop=2.4, focus=[(0, (0, .42, 1.1))])
@shot('22b', 3.6)
def f22b(st): shots.s16a(st); st.expo = .8
@shot('22c', lambda: D('m17') + D('h18') + 2.4)
def f22c(st):
    m, h, c1, c2 = gm(st, 0, start=180, wob=(.4, 1)); t1 = .5; t2 = t1 + D('m17') + .4; m.set(look=[(0, TV), (.4, (.30, -.22, 1.25)), (t2 + 1.8, (.30, -.22, 1.25))], lean=[(0, 12), (.6, 4)], twist=[(.2, 0), (.8, 8)]); h.set(look=[(0, TV), (t2 - .3, TV), (t2 + .1, (-.36, -.20, 1.35)), (t2 + 2.2, (-.36, -.20, 1.35)), (t2 + 2.6, TV)], tilt=[(t2, 0), (t2 + .6, 9), (t2 + 1.6, 3)], lean=[(t2, 2), (t2 + .8, 7)]); say(st, m, 'm17', t1); say(st, h, 'h18', t2); m.expr(browDn=[(0, .4), (.6, .7), (t2, .3)], open=0, browUp=[(t2 + .8, 0), (t2 + 1.4, .9)], eyewide=[(t2 + .8, 0), (t2 + 1.3, .5)], smile=[(t2 + 1.6, 0), (t2 + 2.4, .7)]); h.expr(smile=1, happy=[(t2 + 1.2, 0), (t2 + 1.6, 1)]); st.bake(); padobj(st, c1, 'white'); padobj(st, c2, 'orange'); st.cam([(0, (.10, -1.85, 1.16), (0, .5, 1.08), 36), (st.dur, (.14, -1.62, 1.16), (.03, .5, 1.10), 38)], fstop=2.2, focus=[(0, (0, .38, 1.15))])
@shot('23', 5.0, 1)
def f23(st):
    """the victory dance: long, terrible, wonderful"""
    old = shots.vo; shots.vo = lambda k: '/nonexistent'; say_ = shots.Track; import anim; sv = anim.Actor.say; anim.Actor.say = lambda *a, **k: None
    try: shots.s18(st)
    finally: anim.Actor.say = sv; shots.vo = old
    lift = st.area((-.2, -2.6, 2.4), (.2, 0, 1.2), 22, 1.4, (1, .82, .7)); lift.visible_glossy = False; st.expo = .5; cue(st, 'win', 0)
@shot('24', lambda: D('m18') + D('h19') + 4.4)
def f24(st):
    couch(st); st.expo = .5; lift = st.area((-.6, -2.4, 2.3), (0, .2, 1.3), 34, 1.4, (1, .84, .72)); lift.visible_glossy = False; m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; t1 = .6; t2 = t1 + D('m18') + .3; te = t2 + D('h19'); mxy = (-.62, -.55); m.set(pos=(*mxy, 0), yaw=[(0, 18), (te - .8, 18)], look=[(0, (.28, -1.15, 1.47))], tilt=[(.4, 0), (1.2, 6)], lean=[(0, 2)]); m.hands('r', [(.1, None), (.8, (-.80, -.86, 1.66), (.3, .5, .9), (.3, .9, 0)), (1.5, (-.78, -.86, 1.64), (.3, .5, .9), (.3, .9, 0)), (2.3, None)], curl=.3, pole=(-.8, -.1, -.6)); h.set(pos=(.50, -.45, 0), yaw=-22, look=[(0, (-.42, -1.12, 1.62)), (te - .9, (-.42, -1.12, 1.62)), (te - .6, (1.1, -2.6, 1.9)), (te + .7, (1.1, -2.6, 1.9)), (te + 1.0, (-.42, -1.12, 1.62))], nod=[(t2, 0), (t2 + .2, 9), (t2 + .45, 0), (t2 + .7, 9), (t2 + .95, 0), (t2 + 1.2, 9), (t2 + 1.5, 0)], tilt=[(te - .6, 0), (te, -9)]); say(st, m, 'm18', t1); say(st, h, 'h19', t2); m.expr(blinkL=[(0, .35), (te, .35), (te + .4, 0)], blinkR=[(0, .35), (te, .35), (te + .4, 0)], smile=[(0, .4), (d, .7)], browUpL=[(te - .4, 0), (te + .2, 1.1)]); h.expr(smile=1, wide=[(t2, .8), (te, .5)], happy=[(te + .3, 0), (te + .6, 1)]); h.hands('r', [(t2, None), (t2 + .6, (.22, -.86, 1.36), (-.3, -.3, 1), (-.4, -.8, 0)), (t2 + .9, (.12, -.94, 1.32), (-.7, -.4, .6), (-.4, -.8, 0)), (t2 + 1.2, (.22, -.86, 1.36), (-.3, -.3, 1), (-.4, -.8, 0)), (t2 + 1.5, (.12, -.94, 1.32), (-.7, -.4, .6), (-.4, -.8, 0)), (te - .2, None)], curl=.1); st.bake(); st.cam([(0, (.25, -3.2, 1.45), (-.04, -.4, 1.30), 35), (d, (.10, -2.95, 1.46), (-.04, -.4, 1.34), 37)], fstop=2.4, focus=[(0, (0, -.5, 1.45))])
# ------------------------------------------------------------------ at the glass case
CC = tuple(CS + V((0, 0, .2)))
def case(st, up=(3.4, 3.4), spot=8, glow=False): p = night_lab(st, .08, up, spot); proto_face(p, (lambda t: (1, 1)) if glow else (lambda t: (1, 0)), st.dur); st.expo = 1.0; return p
@shot('25a', 7.0)
def f25a(st):
    """deep night. HAMUDI alone in front of who he was"""
    p = case(st, spot=12); h = st.cast('HAMUDI'); h.set(pos=(-5.08, 7.98, 0), yaw=206, look=CC, lean=[(0, 4), (3, 9)], tilt=[(1.5, 0), (3.2, -9)]); m = st.cast('Man'); m.walk([(-3.2, 3.6), (-4.3, 5.3)], 3.4, 7.2, .5, soft=.3); m.set(look=(-5.6, 8, 1.4)); m.expr(browUp=.4, smile=.2); st.bake(); a = st.area((-3.4, 3.6, 2.8), (-4.4, 5.6, 1.2), 9, 1.2, (.55, .7, 1)); st.cam([(0, (-6.9, 4.4, 1.62), (-5.3, 8.6, 1.34), 31), (7, (-6.7, 5.0, 1.55), (-5.25, 8.6, 1.34), 32)], fstop=2.8, focus=[(0, (-5.6, 8.0, 1.4))])
@shot('25b', lambda: D('h20') + D('m19') + 4.0)
def f25b(st):
    p = case(st, spot=13); d = st.dur; t1 = 1.0; t2 = t1 + D('h20') + .8; m = st.cast('Man'); h = st.cast('HAMUDI'); H_ = (-5.05, 8.0, 1.50); m.set(pos=(-6.14, 7.95, 0), yaw=[(0, 172), (t2 - .3, 172), (t2 + .5, 156)], look=[(0, CC), (t2, CC), (t2 + .6, H_), (d - 1.2, H_), (d - .6, CC)], lean=5, nod=[(t2 + 1, 0), (t2 + 1.4, 6), (t2 + 1.8, 0)]); h.set(pos=(-5.0, 7.93, 0), yaw=[(0, 184), (t1, 184), (t1 + .8, 208)], look=[(0, CC), (t1 + .5, CC), (t1 + 1.2, (-6.1, 8.0, 1.62))], lean=6, tilt=[(0, -7), (3, 4)]); say(st, h, 'h20', t1); say(st, m, 'm19', t2); m.expr(smile=[(0, .3), (t2 + .5, .7), (d, .8)], browUp=[(t2, 0), (t2 + .5, .7)]); h.expr(smile=.4, wide=[(0, .4), (t2, .2)]); st.bake()
    st.area((-8.0, 7.0, 2.6), (-6.1, 8, 1.4), 12, 1.2, (.55, .7, 1)); st.area((-3.4, 7.0, 2.5), (-5.1, 8, 1.3), 9, 1.2, (.55, .7, 1)); st.cam([(0, (-5.60, 4.95, 1.46), (-5.58, 9, 1.32), 38), (d, (-5.58, 5.45, 1.44), (-5.58, 9, 1.30), 40)], fstop=4.0, focus=[(0, (-5.6, 8.6, 1.2))])
@shot('25c', lambda: D('h21') + 3.6)
def f25c(st):
    p = case(st); clear('CaseGlass'); m = st.cast('Man'); h = st.cast('HAMUDI'); t1 = 1.7; c = tuple(CS + V((0, 0, .02))); m.set(pos=(-5.92, 8.02, 0), yaw=172, look=CC); h.set(pos=(-5.08, 7.98, 0), yaw=188, look=[(0, c), (.8, c), (1.5, (-5.9, 8.1, 1.62))], tilt=[(.6, 0), (1.6, 5), (3.1, -6)]); h.expr(sad=[(0, .45), (2.2, .5), (3.0, .3)], wide=[(2.2, 0), (2.9, .6)], smile=0); say(st, h, 'h21', t1); st.bake(); st.area((-3.9, 8.9, 2.3), (-5.2, 8, 1.5), 6, .8, (.55, .7, 1)); st.cam([(0, (-5.62, 9.40, 1.50), (-5.08, 8.0, 1.46), 46), (st.dur, (-5.60, 9.28, 1.50), (-5.08, 8.0, 1.48), 49)], fstop=1.9, focus=[(0, (-5.10, 8.1, 1.51))])
@shot('25d', lambda: D('m20') + 5.0)
def f25d(st):
    p = case(st, up=(1.4, 3.6)); clear('CaseGlass'); m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; t1 = 1.9; H_ = (-5.25, 8.50, 1.52); e = t1 + D('m20'); C2 = tuple(CS + V((0, 0, .30))); m.set(pos=(-5.92, 8.02, 0), yaw=164, look=[(0, H_), (.8, H_), (1.5, C2), (e - .9, C2), (e - .2, H_)], tilt=[(e - .6, 0), (e + .6, 6)]); h.set(pos=(-5.08, 7.98, 0), yaw=188, look=(-5.9, 8.1, 1.62)); say(st, m, 'm20', t1); m.expr(smile=[(0, .10), (t1, .15), (e - .6, .3), (e + .8, 1)], browIn=[(1, .2), (2.8, .6), (e, .5)], browUp=[(e - .8, 0), (e + .3, .5)]); m.blinks = [1.3, e - .5]; st.bake(); st.area((-6.95, 8.5, 2.2), (-5.9, 8, 1.6), 10, .6, (.55, .7, 1)); st.cam([(0, (-5.36, 9.50, 1.56), (-5.88, 8.08, 1.54), 46), (d, (-5.40, 9.32, 1.57), (-5.88, 8.08, 1.555), 50)], fstop=1.9, focus=[(0, (-5.86, 8.17, 1.61))])
@shot('26a', 6.4)
def f26a(st):
    p = night_lab(st, .08); st.expo = 1.0; T = 3.9; on = lambda t: (1, 1) if t > T or T - .25 < t < T - .15 else (1, 0); proto_face(p, on, st.dur); l = st.point(tuple(CS + V((0, -.16, .28))), 0, (.35, .9, 1), .03); animate(l.data, 'energy', 0, lambda t: .35 * on(t)[1], st.dur); l.visible_glossy = False; arm = Track([(T + .2, 0), (T + 1.0, 132)]); drive_proto(p, st.dur, arm, lambda t: 24 * math.sin(t * 11) * ease((t - T - .9) / .2)); h = st.cast('HAMUDI'); h.set(pos=(-5.14, 7.92, 0), yaw=196, look=CC, lean=6, tilt=[(1, 0), (2, 6)]); B = (-5.20, 8.40, 1.34); h.hands('l', [(.4, None), (1.4, B, (0, .05, 1), (0, 1, 0))] + talkwave(1.7, B, 'l', 6, .28) + [(3.6, B, (0, .05, 1), (0, 1, 0))], curl=.08, pole=(.8, .4, -1)); h.expr(smile=.6); st.bake(); cue(st, 'boot', T); cue(st, 'servo', T + .3); cue(st, 'magic', T); st.area((-6.6, 8.2, 1.9), (-5.5, 8.6, 1.2), 3.0, .5, (.6, .74, 1)); st.cam([(0, (-6.42, 7.62, 1.42), (-5.40, 8.70, 1.24), 36), (st.dur, (-6.26, 7.74, 1.38), (-5.46, 8.78, 1.19), 41)], fstop=2.4, focus=[(0, (-5.45, 8.5, 1.3)), (3.0, (-5.45, 8.5, 1.3)), (3.8, (-5.56, 8.93, 1.18))])
@shot('26b', lambda: D('h22') + D('m21') + D('h23') + D('m22') + 6.0)
def f26b(st):
    p = case(st, up=(2.2, 3.0), glow=True); clear('CaseGlass', *PROTO); l = st.point(tuple(CS + V((0, -.16, .28))), .9, (.35, .9, 1), .05); l.visible_glossy = False; h = st.cast('HAMUDI'); m = st.cast('Man'); d = st.dur; t1 = 1.3; t2 = t1 + D('h22') + .7; t3 = t2 + D('m21') + .9; t4 = t3 + D('h23') + 1.3; H_ = (-5.44, 8.35, 1.5); M_ = (-5.95, 8.3, 1.62); m.set(pos=(-6.02, 7.92, 0), yaw=[(0, 172), (t1 + .5, 172), (t1 + 1.3, 158)], look=[(0, CC), (t1 + .4, CC), (t1 + 1.0, H_), (t2 - .4, H_), (t2, (-6.3, 9.2, 2.0)), (t2 + .9, H_)], tilt=[(t2, 0), (t2 + .4, 6), (t3, 0), (t4 + .4, 5)], breath=[(t3 + .8, 1), (t4 - .2, 2.4), (t4 + .8, 1)]); h.set(pos=(-5.32, 8.02, 0), yaw=[(0, 184), (1, 196)], look=[(0, CC), (t1 - .5, CC), (t1, M_)], lean=6, tilt=[(t1, 0), (t1 + .8, 7), (t3, 7), (t3 + .6, -4)])
    say(st, h, 'h22', t1); say(st, m, 'm21', t2); say(st, h, 'h23', t3); say(st, m, 'm22', t4); m.expr(smile=[(0, .9), (t1 + 1, .5), (t3 + .8, .2), (t4 + .3, .4), (d, 1)], browUp=[(t2 - .2, 0), (t2 + .2, .8), (t3, .2), (t3 + 1.1, 1), (t4 + .6, .4)], eyewide=[(t3 + .5, 0), (t3 + 1.1, .8), (t4 + .4, .2)], browIn=[(t3 + 1, 0), (t4, .8)], squint=[(t2 - .2, 0), (t2 + .1, .3), (t3, 0)]); h.expr(smile=[(0, 1), (t1, .7), (d, 1)], wide=[(t1 - .2, 0), (t1 + .3, .6), (t4, .3)], happy=[(t4 + .6, 0), (t4 + 1, 1)]); m.blinks = [.9, t2 + .5, t3 + 1.3, t4 + 1.2]; st.bake(); st.area((-3.9, 8.9, 2.3), (-5.4, 8, 1.5), 5, .8, (.55, .7, 1)); st.area((-7.4, 8.9, 2.3), (-5.9, 8, 1.6), 6, .8, (.55, .7, 1)); st.cam([(0, (-5.63, 9.95, 1.44), (-5.66, 8.2, 1.44), 36), (d, (-5.64, 9.62, 1.46), (-5.66, 8.2, 1.48), 39)], fstop=2.4, focus=[(0, (-5.66, 8.15, 1.5))])
@shot('26c', lambda: D('h24') + 2.8, 1)
def f26c(st):
    p = case(st, up=(2.6, 3.0), glow=True); clear('CaseGlass', *PROTO); h = st.cast('HAMUDI'); m = st.cast('Man'); d = st.dur; e = .4 + D('h24'); m.set(pos=(-6.02, 7.92, 0) if not PIX else (-6.09, 7.88, 0), yaw=[(0, 158), (e, 158)] if not PIX else [(0, 152), (1.4, 146)], look=(-5.4, 8.2, 1.5), twist=[(1.6, 0), (2.1, -8)]); h.set(pos=(-5.32, 8.02, 0), yaw=[(0, 196), (e - .5, 196), (d, 150)], look=[(0, (-5.95, 8.3, 1.62)), (e - .2, (-5.95, 8.3, 1.62)), (e + .4, (-3.6, 9.4, 1.6))] if not PIX else [(0, (-5.95, 8.3, 1.62)), (e - .45, (-5.95, 8.3, 1.62)), (e + .15, (-5.50, 9.5, 1.60)), (e + .55, (-5.36, 9.6, 1.60)), (e + 1.2, (-4.85, 9.9, 1.56))], shrugl=[(.2, 0), (.5, .8), (1, 0)], shrugr=[(.2, 0), (.5, .8), (1, 0)], tilt=[(e - 1.4, 0), (e - .9, 8)]); W = (-5.80, 8.26, 1.13); h.hands('l', [(.5, None), (1.4, (-5.59, 8.22, 1.12), (-.75, .6, -.1), (0, -.1, -1)), (e, (-5.59, 8.22, 1.12), (-.75, .6, -.1), (0, -.1, -1)), (e + .7, (-5.50, 8.26, 1.14), (-.75, .6, -.1), (0, -.1, -1))], curl=[(.8, .1), (1.6, .40)], pole=(.5, -.6, -.6)); m.hands('r', [(.3, None), (1.4, (-5.82 + (.03 if PIX else 0), 8.25 - (.05 if PIX else 0), 1.045), (.75, .6, .05), (0, 0, 1)), (e, (-5.82 + (.03 if PIX else 0), 8.25 - (.05 if PIX else 0), 1.045), (.75, .6, .05), (0, 0, 1)), (e + .7, (-5.73 + (0 if PIX else 0), 8.29 - (.06 if PIX else 0), 1.065), (.75, .6, .05), (0, 0, 1))], curl=.30, pole=(-.5, -.6, -.6) if not PIX else (-.7, -.2, -.8)); say(st, h, 'h24', .4); h.expr(smile=1, happy=[(.3, 0), (.6, 1), (1.6, 1), (1.9, 0), (e - .8, 0), (e - .5, 1)]); m.expr(smile=[(0, .8), (e, 1)], browUp=[(.6, .1), (1.2, .9), (e, .5)], browIn=.3); st.bake(); st.area((-3.9, 8.9, 2.3), (-5.4, 8, 1.5), 5, .8, (.55, .7, 1)); st.area((-7.4, 8.9, 2.3), (-5.9, 8, 1.6), 6, .8, (.55, .7, 1)); PIX and [setattr(a_, 'visible_glossy', False) for a_ in (st.area((-7.6, 6.2, 2.3), (-6.1, 7.9, 1.5), 34, .9, (.62, .76, 1)), st.area((-3.9, 6.3, 2.3), (-5.3, 8.0, 1.4), 26, .9, (1, .72, .46)))]; st.cam([(0, (-5.60, 10.05, 1.42), (-5.64, 8.2, 1.36), 34), (d, (-5.56, 9.95, 1.42), (-5.60, 8.2, 1.38), 35)] if not PIX else [(0, (-5.62, 9.95, 1.52), (-5.70, 8.0, 1.545), 50), (st.dur, (-5.56, 9.90, 1.52), (-5.66, 8.0, 1.55), 52)], fstop=2.4, focus=[(0, (-5.66, 8.15, 1.5))])
# ================================================================== the gift
def terr(st, tm='night', h=.7): looks.ext(st, 'night' if tm == 'dusk' else tm, h); k = st.area((-7, 15, 7), (0, 10.2, 1.2), 90, 5, (.42, .56, 1)); k.visible_glossy = False      # moonlight
shots.terr = terr
def tlight(st, x=0, y=10.3, e=26, sgn=1): a = st.area((x + 1.6 * sgn, y + 2.0, 2.4), (x, y, 1.4), e, 1.3, (1, .80, .62)); a.visible_glossy = False; return a
@shot('27a', lambda: D('h25') + 4.2)
def f27a(st):
    terr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); t1 = 2.0; m.set(pos=(-.50, 10.35, DZ), yaw=182, look=[(0, (-40, 200, 10)), (t1 + .6, (-40, 200, 10)), (t1 + 1.3, (.5, 10.6, 1.4))]); h.set(pos=(.52, 10.30, DZ), yaw=176, look=[(0, (-30, 200, 6)), (1.2, (-30, 200, 6)), (1.8, (-.5, 10.5, 1.55))]); say(st, h, 'h25', t1); h.expr(smile=1); st.bake(); st.cam([(0, (1.35, 6.4, 1.40), (-1.2, 22, 2.2), 27), (st.dur, (.75, 7.2, 1.36), (-1.0, 22, 2.3), 29)], fstop=4, focus=[(0, (0, 10.3, 1.4))]); st.expo = .5
@shot('27b', lambda: D('m23') + D('h26') + 3.2)
def f27b(st):
    terr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); t1 = .7; t2 = t1 + D('m23') + .7; e = t2 + D('h26'); H_ = (.35, 10.75, 1.45); m.set(pos=(-.44, 10.30, DZ), yaw=150, look=[(0, H_), (t2 + 1.2, H_)], lean=[(0, 0), (.8, 5)]); h.set(pos=(.44, 10.32, DZ), yaw=208, look=[(0, (-.3, 10.8, 1.55)), (e, (-.3, 10.8, 1.55))], tilt=[(t2, 0), (t2 + .7, 8)]); h.hands('l', [(0, (.42, 10.72, 1.10), (-.4, .7, .1), (.3, -.2, .9))], curl=.03); say(st, m, 'm23', t1); say(st, h, 'h26', t2); m.expr(eyewide=[(.3, .2), (.8, 1), (t2, .5), (e, .1)], browUp=[(.3, .2), (.8, 1.1), (t2 + 1, .4)], smile=[(t2, .2), (e, .4), (e + .7, 1)], open=[(t2, 0), (t2 + .4, .3), (e - .4, .1)]); h.expr(smile=[(0, .7), (e - .2, .8), (e + .3, 1)], flat=[(t2 + .6, 0), (t2 + 1, .6), (e, 0)], happy=[(e + .1, 0), (e + .4, 1)]); st.bake(); q = tab(); glowtab(.45); carry(st, q, h, 'l', (.115, .072, 0), (-70, 0, 178)); tlight(st, 0, 10.3, 34); follow_light(st, lambda t: (.34, 10.86, 1.18), .8, (1, .5, .15), .04, 0); st.cam([(0, (-.05, 12.45, 1.48), (0, 10.4, 1.40), 36), (st.dur, (-.02, 12.20, 1.48), (0, 10.4, 1.43), 38)], fstop=2.4, focus=[(0, (0, 10.45, 1.5))]); st.expo = .5
@shot('28a', lambda: D('m24') + D('h27') + 2.6)
def f28a(st):
    terr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); t1 = .6; t2 = t1 + D('m24') + .9; T = (.0, 10.82, 1.10); m.set(pos=(-.40, 10.28, DZ), yaw=160, look=[(0, T), (.5, (.35, 10.75, 1.45)), (t2 + .6, (.35, 10.75, 1.45)), (t2 + 1.6, T)], lean=4, nod=[(t1 + .2, 0), (t1 + .5, 6), (t1 + .9, 0)]); h.set(pos=(.42, 10.30, DZ), yaw=200, look=[(0, T), (t1 + .8, (-.3, 10.8, 1.55)), (t2 + 1.6, (-.3, 10.8, 1.55)), (t2 + 2.1, T)], turn=[(t2, 0), (t2 + .25, 9), (t2 + .5, -9), (t2 + .75, 6), (t2 + 1, 0)], tilt=5); B = V((.02, 10.80, 1.08)); h.hands('r', [(0, (.20, 10.60, 1.02), (-.6, .8, 0), (0, 0, 1))], curl=.1); say(st, m, 'm24', t1); say(st, h, 'h27', t2); m.expr(smile=[(0, .5), (t2 + 1, .5), (st.dur, 1)], browIn=[(t2 + .4, 0), (t2 + 1.4, .6)]); h.expr(smile=1, happy=[(t2 + 1.3, 0), (t2 + 1.6, 1)]); st.bake(); q = tab(); q.location = tuple(B); q.rotation_euler = (math.radians(-78), 0, math.radians(180)); q.scale = (1, 1, 1); tlight(st, 0, 10.3, 34); follow_light(st, lambda t: tuple(B + V((0, 0, .12))), 1.0, (1, .5, .15), .04, 0); st.cam([(0, (.06, 12.35, 1.50), (0, 10.4, 1.30), 34), (st.dur, (.04, 12.10, 1.50), (0, 10.4, 1.32), 35)], fstop=2.4, focus=[(0, (0, 10.45, 1.5))]); st.expo = .5
@shot('28b', 4.5, 1)
def f28b(st):
    """two hands, one button"""
    terr(st); m = st.cast('Man'); h = st.cast('HAMUDI'); m.set(pos=(-.44, 10.22, DZ), yaw=165, look=(.0, 10.7, 1.1), lean=5); h.set(pos=(.48, 10.22, DZ), yaw=195, look=(.02, 10.7, 1.1), lean=6); B = V((.02, 10.68, 1.10)); T = 2.3
    def pr(sg, up, bk): d = V((-sg * .80, .58, -.16)).normalized(); return [(t, tuple(B + V((sg * .012, 0, up + z)) - d * (bk + a)), tuple(d), (0, -.1, -1)) for t, z, a in ((0, .13, .10), (1.4, .010, .01), (T, -.050, 0), (T + .6, -.030, 0))]
    m.hands('r', pr(-1, .078, .165), curl=.06, pole=(-.6, -.5, -.7)); h.hands('l', pr(1, .050, .175), curl=.55, point=1, pole=(.6, -.5, -.7)); h.hands('r', [(0, (.20, 10.50, 1.02), (-.6, .8, 0), (0, 0, 1))], curl=.1); st.bake(); q = tab(); q.location = tuple(B); q.rotation_euler = (math.radians(-86), 0, math.pi); l = st.point(tuple(B + V((0, .06, .13))), 0, (1, .5, .15), .03); animate(l.data, 'energy', 0, lambda t: .3 + 2.2 * ease((t - T) / .12) * (1 - .5 * ease((t - T - .4) / 1)), st.dur); cue(st, 'press', T); tlight(st, 0, 10.5, 22); st.cam([(0, (.10, 11.42, 1.60), (.02, 10.62, 1.10), 40), (st.dur, (.08, 11.32, 1.54), (.02, 10.62, 1.10), 43)], fstop=2.8, focus=[(0, (.02, 10.66, 1.12))], shake=.2); st.expo = .5
@shot('29a', 7.0)
def f29a(st): shots.s24b(st); st.expo = .4; cue(st, 'swarm', .4)
@shot('29b', 9.0)
def f29b(st): shots.s25(st); st.sun(V((-.55, -.60, -.55)), .55, (.50, .64, 1), 2.0); st.expo = .8
@shot('29c', 11.0)
def f29c(st):
    shots.s26(st); st.expo = .4
def refl2(st, c):
    """the picture of lights as a faint reflection above the eyes"""
    refl(st, c, 110); n = next(n for n in bpy.data.materials['RF'].node_tree.nodes if 'Emission Strength' in n.inputs or n.type == 'EMISSION'); (n.inputs['Emission Strength'] if 'Emission Strength' in n.inputs else n.inputs['Strength']).default_value = 9
@shot('30a', lambda: D('h28') + D('h29') + 3.2)
def f30a(st):
    terr(st, 'dusk', .4); h = st.cast('HAMUDI'); m = st.cast('Man'); d = st.dur; t1 = .8; t2 = t1 + D('h28') + .9; S_ = (-.2, 16, 2.6); h.set(pos=(.50, 10.2, DZ), yaw=182, look=[(0, S_), (t2 - .6, S_), (t2, (-.45, 10.55, 1.6))], tilt=[(0, 0), (2.2, 7), (t2, 7), (t2 + .6, -6)]); m.set(pos=(-.55, 10.05, DZ), yaw=182, look=[(0, S_), (t1 + 1, S_), (t1 + 1.8, (.45, 10.5, 1.45))]); m.expr(smile=.6, browIn=.7); h.expr(wide=[(0, .6), (1.2, .9), (3.4, .4)], smile=[(0, .3), (t2, .5), (d, 1)], happy=[(d - .9, 0), (d - .5, 1)]); say(st, h, 'h28', t1); say(st, h, 'h29', t2); st.bake(); refl2(st, (.55, 14.6, 3.35)); clear('HouseGl'); l = st.area((.0, 13.8, 2.4), (.2, 10.2, 1.4), 60, 1.8, (1, .80, .60)); l.visible_glossy = False; st.cam([(0, (.02, 11.80, 1.42), (.40, 10.2, 1.38), 44), (d, (.05, 11.62, 1.42), (.42, 10.2, 1.40), 47)], fstop=1.9, focus=[(0, (.46, 10.32, 1.43))]); st.expo = .5
@shot('30b', lambda: D('m25') + 6.0)
def f30b(st):
    terr(st, 'dusk', .4); m = st.cast('Man'); h = st.cast('HAMUDI'); d = st.dur; t1 = 2.2; S_ = (-1.2, 16, 2.6); H_ = (.40, 10.45, 1.43); e = t1 + D('m25'); m.set(pos=(-.42 if not PIX else -.33, 10.2, DZ), yaw=176, look=[(0, H_), (.7, H_), (1.4, S_), (e - .3, S_), (e + .4, H_), (e + 1.8, H_), (e + 2.4, S_)], tilt=[(e, 0), (e + 1, 5)], breath=[(0, 2.2), (2.2, 1.4)]); h.set(pos=(.34, 10.12, DZ), yaw=182, look=[(0, S_), (e + 1.0, S_)], side=[(e + .6, 0), (e + 1.8, 6)], tilt=[(e + .6, 0), (e + 1.8, 10)]); m.hands('r', [(e - .4, None), (e + .5, (.06, 9.76, 1.24 if not PIX else 1.06), (.9, .1, .1), (0, 1, -.1)), (e + 1.2, (.27, 9.89, 1.245) if not PIX else (.24, 9.90, 1.10), (.88, .42, .05), (-.4, .9, -.1))], curl=.2, pole=(-.2, -.9, -.4) if not PIX else (-.1, -.6, -1)); h.expr(smile=1, happy=[(e + .8, 0), (e + 1.2, 1)]); say(st, m, 'm25', t1); m.expr(smile=[(0, .2), (t1, .5), (d, 1)], sad=[(0, .3), (t1, .3), (e, 0)], browIn=[(0, .9), (d, .7)], eyewide=.15); m.blinks = [.5, 1.7, e]; st.bake(); refl2(st, (-.7, 14.6, 3.35)); clear('HouseGl'); l = st.area((-.6, 13.8, 2.4), (-.3, 10.2, 1.5), 60, 1.8, (1, .80, .60)); l.visible_glossy = False; st.cam([(0, (-.08, 11.92, 1.50), (-.22, 10.2, 1.44), 42), (d, (-.04, 11.98, 1.50), (-.06, 10.2, 1.45), 42)], fstop=2.0, focus=[(0, (-.38, 10.36, 1.55))]); st.expo = .5
def benchscene(st, act):
    """the old bench set with new acting: act(m, h) replaces every look, word and expression"""
    import anim; sv = anim.Actor.say; anim.Actor.say = lambda *a, **k: None; sb = st.bake
    def bake(): anim.Actor.say = sv; st.bake = sb; act(*list(st.actors.values())[:2]); sb()
    st.bake = bake; shots.s28(st); st.expo = .7
BM, BH, BF = (-3.85, 9.8, 1.15), (-3.0, 9.9, 1.05), (-10, 100, 32)
@shot('31a', lambda: D('h30') + D('m26') + 4.2)
def f31a(st):
    t1 = 1.4; t2 = t1 + D('h30') + 1.0; d = st.dur
    def act(m, h): m.set(look=BF); h.set(look=[(0, BF), (.7, BF), (1.3, BM), (t2 + .9, BM), (t2 + 1.8, BF)], tilt=0, side=0); h.expr(smile=1, happy=0); say(st, h, 'h30', t1); say(st, m, 'm26', t2); m.expr(smile=.3)
    benchscene(st, act)
@shot('31b', lambda: D('m27') + 6.8)
def f31b(st):
    """the answer, from the front"""
    t = 2.0; e = t + D('m27'); d = st.dur; S_ = (-3.6, 30, 6.0)
    def act(m, h): m.set(look=[(0, S_), (.7, S_), (1.5, (-3.05, 10.55, 1.08))], tilt=[(e, 0), (e + 1, 4)], breath=[(0, 1), (.8, 2.2), (t, 1)]); h.set(look=[(0, S_), (e - .3, S_), (e + .3, (-3.7, 10.5, 1.16))], tilt=[(e + .3, 0), (e + 1.1, -9)], side=[(e + 1.0, 0), (e + 2.4, 6)]); h.expr(smile=1, wide=[(e - .2, 0), (e + .3, .8), (e + 1.6, .2)], happy=[(e + 1.8, 0), (e + 2.2, 1)]); say(st, m, 'm27', t); m.expr(smile=[(0, .3), (t - .2, .35), (e + .6, .9)], browIn=[(t - .8, .1), (t, .6), (e + 1, .4)]); m.blinks = [.5, 1.6, e + .9]
    benchscene(st, act); clear('Rail', 'RailG'); a = st.area((-1.9, 12.4, 2.2), (-3.4, 9.7, .95), 26, 1.4, (1, .70, .42)); a.visible_glossy = False; b = st.area((-5.4, 11.8, 1.9), (-3.5, 9.7, 1.0), 9, 1.2, (.50, .64, 1)); b.visible_glossy = False; st.cam([(0, (-3.34, 11.95, 1.10), (-3.42, 9.7, .98), 42), (d, (-3.36, 11.72, 1.10), (-3.42, 9.7, .99), 45)], fstop=2.2, focus=[(0, (-3.6, 9.78, 1.1))]); st.expo = .55
@shot('32', lambda: D('h31') + D('m28') + 7.0)
def f32(st):
    m, h, X, Y, vx = selfie2(st, st.dur); d = st.dur; t1 = 3.0; t2 = t1 + D('h31') + .6; e = t2 + D('m28'); fl = d - .7; ME, IT = (X, Y, 1.60), (vx, Y, 1.5); h.T['pos'] = Track((0, 0, 0)); h.walk([(-2.1, -.1), (-3.0, -.52), (-3.80, -.70)], .2, 2.7, .48); h.set(yaw=[(1.6, 0), (2.9, -15)], look=[(0, ME), (2.6, IT), (t2 - .3, IT), (t2 + .3, ME), (e - .4, ME), (e + .2, (vx, -1.35, 1.45))], side=[(e - .6, 0), (e + .8, -5)], lean=[(e - .6, 0), (e + .8, 4)], tilt=[(3, 0), (3.8, -8), (e - .4, 0), (e + .8, 6)]); say(st, h, 'h31', t1); say(st, m, 'm28', t2); h.expr(smile=1, happy=[(e + .4, 0), (e + .8, 1)]); m.expr(smile=[(0, .3), (t2, .4), (e, .6), (e + .8, 1)], browIn=[(t2, 0), (t2 + .6, .5), (e + .6, .2)]); q = e + .2; h.hands('l', [(q - .6, None), (q + .3, (-4.06, -1.04, 1.50), (-.05, -.1, 1), (-1, 0, 0)), (q + .6, (-4.06, -1.00, 1.52), (-.05, .15, 1), (-1, 0, 0)), (q + .9, (-4.06, -1.05, 1.52), (-.05, -.15, 1), (-1, 0, 0)), (q + 1.2, (-4.06, -1.02, 1.52), (-.05, .05, 1), (-1, 0, 0))], curl=.05, pole=(.6, .4, -1)); st.bake(); phone_at(st, m, X, Y, 2.2); cue(st, 'shutter', fl); st.area((-4.6, -.6, 2.6), (X, Y + .3, 1.4), 75, 1.0, (1, .84, .68)); l = st.point((X - .47, Y, 1.50), 0, (1, 1, 1), .02); animate(l.data, 'energy', 0, lambda t: 60 * math.exp(-((t - fl) / .09) ** 2), d); st.cam([(0, (-3.05, -2.50, 1.62), (-6.1, -1.12, 1.42), 32), (d, (-3.72, -2.36, 1.57), (-6.1, -1.02, 1.45), 35)], fstop=2.4, focus=[(0, (vx, Y, 1.55))]); st.expo = .65
@shot('32p', 1)
def f32p(st): shots.s29p(st); st.expo = .7
PHO = (.640, -.560, .757, 28)
def photo(st, e=1.35):
    """the phone leans on the desk, the picture on its screen"""
    x, y, z, rz = PHO; ph = mk(st, kit.phone); q = kit.screen_quad(.0685, .1465, bpy.data.images.load(ASSETS + '/screens/selfie.png'), e, 'PhS'); q.parent = ph; q.location = (0, -.0046, 0); ph.location = (x, y, z + .0755); ph.rotation_euler = (math.radians(-14), 0, math.radians(rz)); return ph
@shot('33a', 5.0)
def f33a(st):
    """2026: the picture from ten years ahead glows next to v0.1"""
    warm26(st, .8); p = proto_at(st, (.88, PY, PZ), 14); st.bake(); photo(st); proto_face(p, lambda t: (1 if not 3.0 < t < 3.12 else .1, .4 + .6 * ease((t - 3.2) / .6)), st.dur); st.cam([(0, (.98, -1.02, .93), (.66, -.54, .845), 52), (st.dur, (1.06, -1.20, .965), (.72, -.52, .865), 44)], fstop=2.8, focus=[(0, (.64, -.56, .83)), (2.6, (.64, -.56, .83)), (3.6, (.84, -.50, .88))])
@shot('33b', 11.5, 1)
def f33b(st):
    """2026: it waves, it wobbles. it stays up"""
    warm26(st); d = st.dur; piv, p = pivot(st, .88, PY, PZ, 1, -22); m = st.cast('Young'); m.set(pos=(-.36, -1.02, 0), yaw=[(0, 180), (3.0, 180), (4.2, 140)], look=[(0, (-.3, -.65, 1.25)), (2.6, (-.3, -.65, 1.25)), (3.4, (.9, -.4, 1.0))]); m.expr(smile=[(0, .3), (3.4, .4), (4.6, 1)], browUp=[(3.0, 0), (3.6, 1), (5, .5)], eyewide=[(3, 0), (3.6, .8), (5, .2)]); st.bake(); photo(st); T = 4.3; wo = lambda t: 13 * math.sin((t - T) * 6.2) * math.exp(-(t - T) * .95) if t > T else 0; animate(piv, 'rotation_euler', 1, lambda t: math.radians(max(-2, wo(t))), d); arm = Track([(1.4, 0), (2.4, 132), (T, 132), (T + .3, 90), (T + 2.4, 90), (T + 3.2, 134)]); wv = lambda t: 24 * math.sin(t * 9) * (ease((t - 2.4) / .3) * (1 - ease((t - T + .1) / .2)) + ease((t - T - 3.1) / .4)); drive_proto(p, d, arm, wv, lambda t: (-16 * ease((t - 1) / .8), 5 * math.sin(t * 1.7)), lambda t: (1, 1) if t < T or t > T + 2.4 else (1, .15)); cue(st, 'servo', 1.4); cue(st, 'wobble', T); cue(st, 'magic', T + 2.4); st.cam([(0, (1.58, -2.35, 1.42), (.22, -.70, 1.22), 25), (2.6, (1.58, -2.30, 1.40), (.24, -.70, 1.21), 25), (7.0, (1.48, -1.62, 1.14), (.80, -.52, 1.04), 33), (d, (1.42, -1.46, 1.09), (.80, -.50, 1.01), 35)], fstop=2.4, focus=[(0, (PX, PY - .06, .95))])
# ------------------------------------------------------------------ the film is a whole number of 10 second segments: spare time goes to the quiet moments
def _fit(quiet=('06a', '18a', '18b', '19c', '25a', '25d', '30b', '31b', '33b')):
    n = sum(round(F[i]['dur'] * 24) for i in ORDER); rest = -n % 240; q, r = divmod(rest, len(quiet))
    for i, k in enumerate(quiet): F[k]['dur'] = (round(F[k]['dur'] * 24) + q + (i < r)) / 24
_fit()
