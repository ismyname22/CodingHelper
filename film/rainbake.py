"""head of the CC-BY character "Rain" (Blender Studio, studio.blender.org) with face poses as shape keys; scripts stay disabled. rainbake.py <in.blend> <out.blend> <texture dir>"""
import bpy, sys, os, numpy as np
IN, OUT, TEX = sys.argv[1:4]; bpy.ops.wm.open_mainfile(filepath=IN, use_scripts=False); D = bpy.data.objects; R = D['RIG-rain']; sc = bpy.context.scene; PB = R.pose.bones
N = ['GEO-rain-' + k for k in ('head', 'eyebrows', 'eyelashes', 'eyes', 'eye_cornea', 'eye_dots', 'gums_lower', 'gums_upper', 'tongue')]
for n in N:
    for m in D[n].modifiers:
        if m.type == 'SUBSURF': m.show_viewport = m.show_render = False
def clear():
    for b in PB: b.location = (0, 0, 0); b.scale = (1, 1, 1); b.rotation_euler = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0)
def mv(b, x=0, y=0, z=0): PB[b].location = (x, y, z)
K = {'smile': lambda: [(mv('ACT-Lips_Corner.' + q, y=.021, z=.012), mv('ACT-Cheek_Outer.' + q, y=.012), mv('ACT-Cheek_Inner.' + q, y=.006)) for q in 'LR'], 'wide': lambda: [mv('ACT-Lips_Corner.' + q, z=.014) for q in 'LR'], 'sad': lambda: [mv('ACT-Lips_Corner.' + q, y=-.012) for q in 'LR'], 'pucker': lambda: [mv('ACT-Lips_Corner.' + q, z=-.018) for q in 'LR']}
for q in 'LR':
    s = 1 if q == 'L' else -1
    K |= {'blink' + q: lambda q=q: (mv('ACT-Eyelid_Upper.' + q, y=-.034), mv('ACT-Eyelid_Lower.' + q, y=.006)), 'squint' + q: lambda q=q: (mv('ACT-Eyelid_Upper.' + q, y=-.006), mv('ACT-Eyelid_Lower.' + q, y=.012), mv('ACT-Cheek_Outer.' + q, y=.014)), 'happy' + q: lambda q=q: (mv('ACT-Eyelid_Upper.' + q, y=-.016), mv('ACT-Eyelid_Lower.' + q, y=.018), mv('ACT-Cheek_Outer.' + q, y=.018)),
          'wide' + q: lambda q=q: mv('ACT-Eyelid_Upper.' + q, y=.010), 'browUp' + q: lambda q=q: mv('MSTR-Eyebrow.' + q, y=.018), 'browDn' + q: lambda q=q: mv('MSTR-Eyebrow.' + q, y=-.012), 'browIn' + q: lambda q=q, s=s: mv('MSTR-Eyebrow.' + q, x=-s * .006, y=.010)}
def shoot():
    sc.frame_set(1); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for n in N: e = D[n].evaluated_get(dg); m = e.to_mesh(); v = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', v); out[n] = v.reshape(-1, 3); e.to_mesh_clear()
    return out
clear(); B = shoot(); dg = bpy.context.evaluated_depsgraph_get(); new = bpy.data.collections.new('RainBase'); made = {}
for n in N:
    m = bpy.data.meshes.new_from_object(D[n].evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); m.name = n.replace('GEO-rain-', 'R-'); o = D.new(m.name, m); new.objects.link(o); mats = [x.material for x in D[n].material_slots]; m.materials.clear(); [m.materials.append(x) for x in mats]; m.shape_keys and o.shape_key_clear(); m.vertices.foreach_set('co', B[n].ravel()); made[n] = o; print('MESH', n, len(m.vertices), B[n].min(0).round(3), B[n].max(0).round(3), [u.name for u in m.uv_layers])
for o in made.values(): o.shape_key_add(name='Basis')
for k, fn in K.items():
    clear()
    fn()
    S = shoot(); r = []
    for n in N:
        d = np.abs(S[n] - B[n]).max()
        if d > 2e-4 and n not in N[3:6]: q = made[n].shape_key_add(name=k); q.data.foreach_set('co', S[n].ravel()); q.value = 0; r.append((n[9:], round(float(d) * 1000, 1)))
    print('KEY', k, r)
new['eye'] = list(R.data.bones['DEF-Eye.L'].head_local); os.makedirs(TEX, exist_ok=True)
for a, b in (('TEX-rain_body_diffuse.1001.png', 'rain_diffuse'), ('TEX-rain_body_roughness.1001.png', 'rain_rough')): [open(f'{TEX}/{b}{i}.png', 'wb').write(p.packed_file.data) for i, p in enumerate(bpy.data.images[a].packed_files)]
bpy.data.libraries.write(OUT, {new}, path_remap='ABSOLUTE', fake_user=True); uv = np.empty(len(made[N[0]].data.loops) * 2); made[N[0]].data.uv_layers[0].data.foreach_get('uv', uv); print('UV', uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)); print('WRITTEN', [b for b in PB.keys() if b.startswith(('Jaw', 'MSTR-', 'ACT-'))])
