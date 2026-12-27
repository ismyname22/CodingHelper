"""lighting presets"""
from stage import *
import kit
def sky(st, name, strength=1.0, rz=0, cam_strength=None):
    nt = st.sc.world.node_tree; N = nt.nodes.new; L = nt.links.new; im = bpy.data.images.load(f'{ASSETS}/sky_{name}.exr'); t = N('ShaderNodeTexEnvironment'); t.image = im; tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rz)); L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], t.inputs[0]); L(t.outputs[0], st.bg.inputs[0])
    lp = N('ShaderNodeLightPath'); mr = N('ShaderNodeMix'); mr.data_type = 'FLOAT'; mr.inputs[2].default_value = strength; mr.inputs[3].default_value = cam_strength or strength; L(lp.outputs['Is Camera Ray'], mr.inputs[0]); L(mr.outputs[0], st.bg.inputs[1])
    st.sc.world.cycles.sampling_method = 'MANUAL'; st.sc.world.cycles.sample_map_resolution = 512; st.sund = np.load(f'{ASSETS}/sun_{name}.npy'); return st.sund
def sea(st, z=-42, y0=30):
    """cheap sea outside windows (interior sets)"""
    with bpy.data.libraries.load(f'{ASSETS}/sets.blend') as (a, b): b.materials = ['Sea']
    o = human.new_mesh('SeaBG', [(-6000, y0, z), (6000, y0, z), (6000, 9000, z), (-6000, 9000, z)], [[0, 1, 2, 3]], b.materials[0]); sea_anim(st, b.materials[0]); return o
def sea_anim(st, m=None):
    m = m or bpy.data.materials['Sea']
    for n in m.node_tree.nodes:
        if n.name.startswith('SeaN'): sp = {'SeaN0.022': .10, 'SeaN0.1': .22, 'SeaN0.55': .5}[n.name]; n.inputs['W'].default_value = 0; d = n.inputs['W'].driver_add('default_value').driver; d.expression = f'frame*{sp/24}'
        if n.name.startswith('SeaMap'): d = n.inputs['Location'].driver_add('default_value', 1).driver; d.expression = f'frame*{.05}'
def lab(st, time='day', level=None, key=1.0, strips=True, far=True):
    st.clampd = 5
    st.gloss = False; st.link('Lab'); sky(st, {'day': 'day', 'dawn': 'dawn', 'dusk': 'dusk', 'night': 'nightin'}[time], {'day': .55, 'dawn': .8, 'dusk': 1.4, 'night': 3}[time], cam_strength={'day': .8, 'dawn': .62, 'dusk': .95, 'night': 1.5}[time]); sea(st)
    level = level or (lambda i, t: 1.0)
    st.strips = []
    for i, y in enumerate(range(-14, 16, 4)):
        for sx in (-1, 1):
            if strips:
                a = st.area((sx * 3.2, y, 5.14), (sx * 3.2, y, 0), 135 * key, .5, (.93, .97, 1.0), sy=3.0, spread=150); a.visible_glossy = False
                if level(i, 0) != level(i, st.dur) or level(i, st.dur / 2) != level(i, 0): animate(a.data, 'energy', 0, lambda t, i=i: 135 * key * level(i, t), st.dur)
                else: a.data.energy = 135 * key * level(i, 0)
        m = bpy.data.materials[f'StripMat{i}'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; m.default_value = 9 * level(i, 0) * max(.5, key)
        for f in range(1, int(st.dur * FPS) + 2, 2): m.default_value = 9 * level(i, (f - 1) / FPS) * max(.5, key); m.keyframe_insert('default_value', frame=f)
    p = st.area((0, 16.6, 3.4), (0, 0, 1.0), {'day': 520, 'dawn': 420, 'dusk': 150, 'night': 25}[time], 17, {'day': (.80, .90, 1), 'dawn': (1, .72, .50), 'dusk': (.95, .52, .42), 'night': (.4, .55, 1)}[time], sy=5.6); p.visible_glossy = False
    st.spot((-5.6, 8.2, 3.0), (-5.6, 9, 1.0), 60, 34, (1, .72, .42), .06); st.point((5.0, 11.5, 1.9), 40, (.3, .55, 1), .35)
    return st
def lounge(st, time='dawn', lamps=1.0, fill=1.0):
    st.clampd = 5
    st.gloss = False; st.link('Lounge'); sky(st, 'nightin' if time == 'night' else time, {'day': .6, 'dawn': .85, 'dusk': 1.5, 'night': 3}[time], cam_strength={'day': .8, 'dawn': .85, 'dusk': 1.0, 'night': 1.35}[time]); sea(st)
    p = st.area((0, 3.85, 1.7), (0, -1, 1.0), {'day': 330, 'dawn': 300, 'dusk': 90, 'night': 18}[time] * fill, 9.4, {'day': (.86, .93, 1), 'dawn': (1, .76, .56), 'dusk': (.95, .5, .42), 'night': (.4, .55, 1)}[time], sy=3.0); p.visible_glossy = False
    if time in ('dawn', 'day'): st.sun(-V(st.sund), 3.2 if time == 'dawn' else 2.5, (1, .66, .38) if time == 'dawn' else (1, .95, .88), 7)
    st.point((-2.3, 1.7, 1.62), 26 * lamps, (1, .70, .42), .08); [st.point((3.7, y, 2.36), 14 * lamps, (1, .72, .45), .05) for y in (-1.3, .1)]
    a = st.area((0, -.4, 3.12), (0, -.4, 0), 34 * fill, 3.5, (1, .88, .74), sy=2); a.visible_glossy = False; return st
def room26(st, lamp=1.0, fill=1.0):
    st.link('Room26'); st.bg.inputs[0].default_value = (.01, .013, .02, 1)
    st.spot((.62, -.245, 1.13), (.72, -.42, .75), 34 * lamp, 125, (1, .66, .36), .035, .8); st.point((.62, -.30, 1.12), 4.2 * lamp, (1, .66, .36), .05); a = st.mon = st.area((1.13, -.42, .98), (.9, -1.6, 1.25), 3.2, .30, (.55, .75, 1), sy=.2); a.visible_glossy = False
    a = st.area((-.2, -1.5, 2.45), (-.2, -1.3, 0), 17 * fill, 1.3, (1, .80, .60) if fill == 1 else (.42, .52, 1)); a.visible_glossy = False; a = st.area((.75, -2.70, 1.55), (.2, 0, 1.2), 7, .9, (.42, .58, 1)); a.visible_glossy = False; return st
def ext(st, time='dawn', house=1.0):
    c = st.link('Ext'); sky(st, time, {'day': .8, 'dawn': .75, 'dusk': 1.25, 'night': 2.6}[time], cam_strength={'day': .9, 'dawn': .85, 'dusk': 1.35, 'night': 2.6}[time]); sea_anim(st)
    if time != 'night': sn = st.sun(-V(st.sund) + V((0, 0, -.02)), {'day': 4, 'dawn': 4.2, 'dusk': .7}[time], {'day': (1, .95, .88), 'dawn': (1, .60, .32), 'dusk': (1, .42, .22)}[time], 1.0)
    if time == 'dusk': sn.visible_glossy = False          # sun is already under the horizon: no hard glint on the water
    for x in (-6, 0, 6): a = st.area((x, -2, 3.45), (x, -2, 0), 130 * house, 4, (1, .86, .68), sy=9); a.visible_glossy = False
    a = st.area((-4.2, -5, 7.2), (-4.2, -5, 0), 90 * house, 8, (1, .78, .52), sy=8); a.visible_glossy = False
    if time in ('dusk', 'night'):
        a = st.area((0, 4.3, 3.2), (0, 8.5, .2), 120 * house, 14, (1, .78, .52), sy=.5); a.visible_glossy = False
    return st
