import bpy, os, sys, math, random, time, numpy as np
from mathutils import Vector, Matrix
from anim import Actor, Track, spring, wob, animate, ease, rot, FPS
import human, robot
SCR = os.environ.get('FILM_SCR', '/tmp/claude-0/s/888709046656/scratchpad')
ASSETS = os.environ.get('FILM_ASSETS', SCR + '/assets')
V = Vector
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); import anim; anim._C.clear(); return bpy.context.scene

def gpu():
    """GPU=1: render on the graphics card (OptiX, else CUDA / Metal / HIP). returns the device names, stops if there is none"""
    if os.environ.get('GPU') != '1': return []
    p = bpy.context.preferences.addons['cycles'].preferences
    for k in ('OPTIX', 'CUDA', 'METAL', 'HIP'):
        try: p.compute_device_type = k; p.refresh_devices()
        except Exception: continue
        D = [d for d in p.devices if d.type == k]
        if D:
            for d in p.devices: d.use = d.type == k
            return [k] + [d.name for d in D]
    raise SystemExit('GPU=1, but no usable graphics card found')
class Stage:
    def __init__(s, dur, seed=1):
        s.sc = reset(); s.dur = dur; s.seed = seed; s.actors = {}; s.sc.render.fps = FPS; s.sc.frame_start = 1; s.sc.frame_end = int(round(dur * FPS)); s.objs = {}; s.updates = []
        w = bpy.data.worlds.new('W'); s.sc.world = w; w.use_nodes = True; s.bg = w.node_tree.nodes['Background']; s.bg.inputs[0].default_value = (.02, .025, .035, 1)
    def cast(s, name, seed=None, count=None):
        with bpy.data.libraries.load(ASSETS + '/cast.blend') as (a, b): b.collections = [name]
        c = b.collections[0]; s.sc.collection.children.link(c); obs = list(c.all_objects)
        if name == 'Proto': d = {o.name.split('.')[0]: o for o in obs}; d['eyes'] = [o for o in obs if o.name.startswith('ProtoEye')]; s.objs['Proto'] = d; return d
        rig = [o for o in obs if o.type == 'ARMATURE'][0]; hum = name in ('Man', 'Young', 'Kid')
        face = [o for o in obs if o.type == 'MESH' and o.data.shape_keys]
        a = Actor(rig, 'human' if hum else 'robot', s.dur, seed or len(s.actors) + 1, face); a.obs = obs; s.actors[name if name not in s.actors else name + str(len(s.actors))] = a; return a
    def bake(s):
        for a in s.actors.values(): a.bake()
    # ---- camera
    def cam(s, keys, shake=.35, focus=None, fstop=2.8, roll=0, smooth=True):
        """keys [(t, loc, target, lens)]"""
        cd = bpy.data.cameras.new('Cam'); c = bpy.data.objects.new('Cam', cd); s.sc.collection.objects.link(c); s.sc.camera = c; s.camera = c
        cd.sensor_width = 36; cd.clip_start = .02; cd.clip_end = 6000
        if len(keys) == 1: keys = [keys[0], (s.dur, *keys[0][1:])]
        L, T_, F = (Track([(k[0], k[i]) for k in keys]) for i in (1, 2, 3))
        if len(keys) == 2:       # constant-velocity drift reads more filmic than an ease in/out inside one shot
            a, b = keys; lin = lambda i: (lambda t: np.array(a[i], float) + (np.array(b[i], float) - np.array(a[i], float)) * (.5 * min(1, max(0, (t - a[0]) / (b[0] - a[0]))) + .5 * ease((t - a[0]) / (b[0] - a[0]))))
            L, T_, F = lin(1), lin(2), lin(3)
        sd = s.seed * 3.1; dist = lambda t: np.linalg.norm(np.array(T_(t)) - np.array(L(t)))
        def loc(t): p = np.array(L(t)); return p + np.array([wob(t, sd + i, .21) for i in range(3)]) * .006 * shake * min(4, dist(t) / 2)
        def ang(t):
            p = V(loc(t)); q = V(T_(t)) + V([wob(t, sd + 5 + i, .27) for i in range(3)]) * .007 * shake * min(6, dist(t)); e = (q - p).to_track_quat('-Z', 'Y').to_euler(); return e
        c.rotation_mode = 'QUATERNION'; pq = [None]
        def qu(t):
            q = (V(T_(t)) + V([wob(t, sd + 5 + i, .27) for i in range(3)]) * .006 * shake * min(6, dist(t)) - V(loc(t))).to_track_quat('-Z', 'Y')
            r = roll(t) if callable(roll) else roll; q = q @ Matrix.Rotation(math.radians(r + .25 * shake * wob(t, sd + 9, .2)), 3, 'Z').to_quaternion()
            if pq[0] is not None and pq[0].dot(q) < 0: q = -q
            pq[0] = q.copy(); return tuple(q)
        animate(c, 'location', None, lambda t: tuple(loc(t)), s.dur); animate(c, 'rotation_quaternion', None, qu, s.dur)
        fl = [float(np.atleast_1d(F(i / FPS))[0]) for i in range(int(s.dur * FPS) + 1)]
        animate(cd, 'lens', 0, lambda t: float(np.atleast_1d(F(t))[0]), s.dur)
        if fstop:
            cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.aperture_blades = 7; cd.dof.aperture_ratio = 1.0
            fo = Track(focus) if focus is not None and not callable(focus) else None
            def fd(t):
                if callable(focus): v = focus(t); return max(.05, (V(v) - V(loc(t))).length if np.ndim(v) else v)
                if fo: v = fo(t); return max(.05, (V(v) - V(loc(t))).dot((V(T_(t)) - V(loc(t))).normalized()) if np.ndim(v) else v)
                return dist(t)
            animate(cd, 'dof.focus_distance', 0, fd, s.dur)
        s.camloc = loc; return c
    # ---- lights
    def area(s, loc, tgt, e, size, col=(1, 1, 1), sy=None, spread=None, vis=False):
        d = bpy.data.lights.new('A', 'AREA'); d.energy = e; d.size = size; d.color = col
        if sy: d.shape = 'RECTANGLE'; d.size_y = sy
        if spread: d.spread = math.radians(spread)
        o = bpy.data.objects.new('A', d); s.sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = vis; o.visible_glossy = getattr(s, 'gloss', True); return o
    def spot(s, loc, tgt, e, ang=40, col=(1, 1, 1), r=.05, blend=.6):
        d = bpy.data.lights.new('S', 'SPOT'); d.energy = e; d.color = col; d.spot_size = math.radians(ang); d.spot_blend = blend; d.shadow_soft_size = r
        o = bpy.data.objects.new('S', d); s.sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    def point(s, loc, e, col=(1, 1, 1), r=.1):
        d = bpy.data.lights.new('P', 'POINT'); d.energy = e; d.color = col; d.shadow_soft_size = r; o = bpy.data.objects.new('P', d); s.sc.collection.objects.link(o); o.location = loc; o.visible_camera = False; return o
    def sun(s, d, e, col=(1, 1, 1), ang=1.5):
        l = bpy.data.lights.new('Sun', 'SUN'); l.energy = e; l.color = col; l.angle = math.radians(ang); o = bpy.data.objects.new('Sun', l); s.sc.collection.objects.link(o); o.rotation_euler = V(d).to_track_quat('-Z', 'Y').to_euler(); return o
    def parent(s, o, actor, bone, loc=None):
        rig = actor.rig; b = rig.data.bones[bone]; o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
        if loc is not None: o.location = loc
    def link(s, name, blend='sets.blend'):
        with bpy.data.libraries.load(f'{ASSETS}/{blend}') as (a, b): b.collections = [name]
        c = b.collections[0]; s.sc.collection.children.link(c); return c
    # ---- render
    def rim(s, exposure):
        """edge light from behind that only touches the man: keeps him readable in every set"""
        for k, a in s.actors.items():
            if getattr(s, 'norim', False) or not getattr(a, 'obs', None): continue
            col = bpy.data.collections.new('RimOnly'); [col.objects.link(o) for o in a.obs if o.type in ('MESH', 'CURVES') and (o.name.endswith(('Eyebrows', 'Eyelashes')) or not any(q in o.name for q in ('Eye', 'Lens')))]; W = a.world['head']; c = s.camera; N_ = len(W)
            l = s.area((0, 0, 2), (0, 0, 1), (s.rime * (2.6 if any(c.name.startswith('Ext') for c in bpy.data.collections) else 1)) * 2 ** -exposure, .9, s.rimc); l.visible_glossy = False; l.light_linking.receiver_collection = col; l.rotation_mode = 'QUATERNION'; pos = []
            for f in range(1, N_ + 1, 6): s.sc.frame_set(f); pos.append((c.matrix_world.translation.copy(), V(W[min(N_ - 1, f - 1)][0])))
            def at(t): i = t * FPS / 6; j = min(len(pos) - 2, int(i)) if len(pos) > 1 else 0; q = min(1, i - j); a_, b_ = pos[j], pos[min(j + 1, len(pos) - 1)]; C_, H_ = a_[0].lerp(b_[0], q), a_[1].lerp(b_[1], q); v = (H_ - C_) * V((1, 1, 0)); v = v.normalized() if v.length > .01 else V((0, 1, 0)); r = V((v.y, -v.x, 0)); return H_ + v * 1.05 + r * .75 * s.rims + V((0, 0, .75)), H_ - V((0, 0, .12))
            animate(l, 'location', None, lambda t: tuple(at(t)[0]), s.dur); animate(l, 'rotation_quaternion', None, lambda t: tuple((at(t)[1] - at(t)[0]).to_track_quat('-Z', 'Y')), s.dur)
    rime, rimc, rims = float(os.environ.get('RIME', 90)), (1, .84, .70), 1
    def setup(s, w=1280, h=720, spp=24, exposure=0, bounces=(4, 2, 2, 4), clamp=6, adaptive=.03):
        dev = gpu(); s.sc.cycles.device = 'GPU' if dev else 'CPU'; s.sc.cycles.denoising_use_gpu = bool(dev)
        if dev: print('GPU', *dev, flush=True)
        r = s.sc.render; r.engine = 'CYCLES'; c = s.sc.cycles; r.resolution_x, r.resolution_y = w, h; r.resolution_percentage = 100
        c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = adaptive; c.adaptive_min_samples = 6; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.denoising_quality = 'BALANCED'
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = bounces[0], bounces[1], bounces[2], 8; c.transmission_bounces = 3; c.volume_bounces = 0
        c.sample_clamp_indirect = clamp; c.sample_clamp_direct = getattr(s, 'clampd', 0); c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0; c.use_light_tree = True
        c.use_auto_tile = False; r.use_persistent_data = True; c.seed = s.seed; c.use_animated_seed = True; c.debug_use_spatial_splits = False
        r.use_motion_blur = False; vl = s.sc.view_layers[0]; s.rim(exposure);
        for m in bpy.data.materials:                      # eye light keeps the same visual weight at every exposure
            if m.node_tree and 'catch' in m.node_tree.nodes: m.node_tree.nodes['catch'].outputs[0].default_value = 3.2 * 2 ** -exposure * getattr(s, 'catch', 1.0)
        vl.use_pass_vector = True; vl.use_pass_z = True; r.film_transparent = False
        s.sc.view_settings.view_transform = 'AgX'; s.sc.view_settings.exposure = exposure; s.exposure = exposure; r.dither_intensity = 0
    def still(s, frame, path):
        s.sc.frame_set(frame); r = s.sc.render; r.image_settings.file_format = 'PNG'; s.sc.view_settings.look = 'AgX - Medium High Contrast'; r.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); print(f'STILL f{frame} {time.time()-t:.1f}s', flush=True)
    def seq(s, outdir, frames, budget=None):
        os.makedirs(outdir, exist_ok=True); r = s.sc.render; im = r.image_settings
        try: im.media_type = 'MULTI_LAYER_IMAGE'
        except Exception: pass
        im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA' if 'DWAA' in [e.identifier for e in im.bl_rna.properties['exr_codec'].enum_items] else 'ZIP'
        t0 = time.time()
        for f in frames:
            p = f'{outdir}/{f:04d}.exr'
            if os.path.exists(p): continue
            if budget and time.time() - t0 > budget: return False
            s.sc.frame_set(f); r.filepath = p + '.tmp.exr'; t = time.time(); bpy.ops.render.render(write_still=True); os.rename(p + '.tmp.exr', p); s.pack(p) if getattr(s, 'pack', None) else None; print(f'F {f} {time.time()-t:.1f}', flush=True)
        return True
