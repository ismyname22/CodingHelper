"""reads the CC-BY character "Snow" (Blender Studio, studio.blender.org) with scripts disabled and stores its geometry together with the ready-made face poses as shape keys.
snowbake.py <in.blend> <out.blend>"""
import bpy, sys, numpy as np
IN, OUT = sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=IN, use_scripts=False); D = bpy.data.objects; R = D['RIG-Snow']; sc = bpy.context.scene
N = ['GEO-snow-head', 'GEO-snow-eyebrows', 'GEO-snow-eyes', 'GEO-snow_eye_corneas', 'GEO-snow-eye_dots', 'GEO-snow-gums_lower', 'GEO-snow-gums_upper', 'GEO-snow-teeth_lower', 'GEO-snow-teeth_upper', 'GEO-snow-tongue', 'GEO-snow-body', 'GEO-snow-shirt', 'GEO-snow-pants', 'GEO-snow-shoes_base', 'GEO-snow-shoes_bottom', 'GEO-snow-shoes_parts', 'GEO-snow-hair_base']
FACE = N[:10]
for n in N:
    for m in D[n].modifiers:
        if m.type == 'SUBSURF': m.show_viewport = m.show_render = False
R.animation_data_create(); PB = R.pose.bones
def read(a):
    a = bpy.data.actions[a]; f0 = a.frame_range[0]; return [(f.data_path, f.array_index, f.evaluate(f0)) for cb in a.layers[0].strips[0].channelbags for f in cb.fcurves]
P = {k: read(k) for k in ('Eyemask Closed', 'Eyemask Angry', 'Eyemask Sad', 'Eyemask Scared', 'Eyemask Compressed', 'Eyemask Relaxed', 'Mouth Teethsmile', 'Mouth Compressed', 'Mouth Uu', 'Mouth Oo', 'Mouth Opensmile')}
def base(p): return 1. if p[0].endswith('scale') or (p[0].endswith('quaternion') and p[1] == 0) else 0.
def use(name, keep=lambda b: True, w=1., side=None):
    for p in P[name]:
        if '"]["' in p[0]: continue
        b = p[0].split('"')[1]
        if p[0].rsplit('.', 1)[1] not in ('location', 'scale', 'rotation_euler', 'rotation_quaternion'): continue
        if not keep(b) or (side and b.endswith(('.L', '.R')) and not b.endswith(side)) or b not in PB: continue
        q = PB[b]; a = p[0].rsplit('.', 1)[1]; v = getattr(q, a); d = base(p); v[p[1]] += (p[2] - d) * w
def clear():
    for b in PB: b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_euler = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0)
brow = lambda b: 'brow' in b.lower(); lid = lambda b: 'lid' in b.lower() or 'Eye_Ring' in b; cheek = lambda b: 'Cheek' in b
def jaw(a): PB['Jaw'].rotation_euler[0] += a
def corners(x, z, side=None):
    for s, q in (('.L', 1), ('.R', -1)):
        if side in (None, s): b = PB['ACT-Lips_Corner' + s]; b.location[0] += q * x; b.location[1] += z
K = {'smile': lambda: (use('Mouth Teethsmile', lambda b: 'Corner' in b, .92), use('Mouth Teethsmile', lambda b: 'Corner' not in b, .45), use('Eyemask Compressed', cheek, .42)),
     'open': lambda: (jaw(.215), use('Mouth Opensmile', lambda b: b.startswith('Lip_') and 'Corner' not in b, .5)), 'wide': lambda: corners(-.013, .001), 'pucker': lambda: use('Mouth Uu', lambda b: b != 'Jaw', .85),
     'sad': lambda: corners(.002, -.009), 'press': lambda: use('Mouth Compressed'), 'lop': lambda: (corners(-.011, .010, '.L'), use('Eyemask Compressed', cheek, .35, '.L'))}
for s, S in (('.L', 'L'), ('.R', 'R')):
    K |= {'blink' + S: lambda s=s: use('Eyemask Closed', lid, 1, s), 'squint' + S: lambda s=s: (use('Eyemask Compressed', cheek, .55, s), use('Eyemask Closed', lid, .30, s)), 'happy' + S: lambda s=s: (use('Eyemask Compressed', cheek, .75, s), use('Eyemask Closed', lid, .55, s)),
          'wide' + S: lambda s=s: use('Eyemask Scared', lid, 1.2, s), 'browUp' + S: lambda s=s: use('Eyemask Relaxed', brow, 1.05, s), 'browIn' + S: lambda s=s: use('Eyemask Sad', brow, .9, s), 'browDn' + S: lambda s=s: use('Eyemask Angry', brow, .9, s)}
def shoot(names):
    sc.frame_set(1); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for n in names: e = D[n].evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); out[n] = v.reshape(-1, 3) @ np.array(e.matrix_world)[:3, :3].T + np.array(e.matrix_world)[:3, 3]; e.to_mesh_clear()
    return out
R.animation_data.action = None; clear(); B = shoot(N); dg = bpy.context.evaluated_depsgraph_get(); new = bpy.data.collections.new('SnowBase'); made = {}
for n in N:
    e = D[n].evaluated_get(dg); m = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); m.name = n.replace('GEO-', 'B-'); o = D.new(m.name, m); new.objects.link(o); m.shape_keys and o.shape_key_clear()
    if not len(o.vertex_groups): [o.vertex_groups.new(name=g.name) for g in D[n].vertex_groups]
    mats = [x.material for x in D[n].material_slots]; m.materials.clear(); [m.materials.append(x) for x in mats]
    m.vertices.foreach_set('co', B[n].ravel()); made[n] = o; print('MESH', n, len(m.vertices), len(o.vertex_groups), [x and x.name for x in m.materials], [u.name for u in m.uv_layers])
for n in FACE: made[n].shape_key_add(name='Basis')
for k, fn in K.items():
    clear(); fn(); S = shoot(FACE); r = []
    for n in FACE:
        d = np.abs(S[n] - B[n]).max()
        if d > 2e-4: q = made[n].shape_key_add(name=k); q.data.foreach_set('co', S[n].ravel()); q.value = 0; r.append((n[9:], round(float(d) * 1000, 1)))
    print('KEY', k, r)
J = {b.name: (list(b.head_local), list(b.tail_local)) for b in R.data.bones if b.use_deform}; import json; new['joints'] = json.dumps(J)
bpy.data.libraries.write(OUT, {new}, path_remap='ABSOLUTE', fake_user=True, compress=False); print('WRITTEN')
