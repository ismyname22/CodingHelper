"""feature-animation version of the film. final3d.py <shot> still <p%,p%> <out dir> | <shot> seq
environment: WIDTH (1920), SPP (48), STEP (1), FILM_ASSETS, FILM_SCR, GPU=1. A sequence can be stopped and started again at any time."""
import os, sys, time; os.environ['PIX'] = '1'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive2 import *; from bpy_extras.object_utils import world_to_camera_view as w2c
def headroom(st, h_over_w):
    """moves the picture up (lens shift, no change of perspective) where a head would be cut by the upper edge"""
    need = []; N = int(st.dur * 24)
    for f in range(1, N + 1, max(1, N // 14)):
        st.sc.frame_set(f)
        for n, a in st.actors.items():
            if a.kind != 'human': continue
            W = a.world['head']; p, G = W[min(len(W) - 1, f - 1)]; hz = a.H['head']; ez = a.eye_h; k = .8 if 'neck' in a.rig else 1.; q = lambda z, y=.008: w2c(st.sc, st.camera, p + G @ (V((0, y - .008, (z - 1.645) * k + ez)) - V((0, hz.y, hz.z)))); top, eye, chin = q(1.838), q(1.645, -.11), q(1.44, -.08)
            if eye.z > .1 and .02 < eye.x < .98 and .1 < eye.y < 1.05 and top.y - chin.y < .92: need.append((top.y, eye.y))
    if not need: return 0
    up = max(t for t, _ in need) - .945; low = min(c for _, c in need); s = float(np.clip(min(up, low - .30), 0, .20)); cd = st.camera.data; cd.shift_y += s * h_over_w; rest = up - s
    if rest > .01:          # still cut: open the lens a little
        k = max(.80, .465 / (.465 + rest)); fc = [c for l in cd.animation_data.action.layers for t in l.strips for b in t.channelbags for c in b.fcurves if c.data_path == 'lens'] if cd.animation_data else []; cd.lens *= k
        for c in fc:
            for p in c.keyframe_points: p.co.y *= k; p.handle_left.y *= k; p.handle_right.y *= k
            c.update()
        return s + 1 - k
    return s
def ready3(id, w, spp):
    st, d = make2(id); h = round(w * 9 / 16) if not id.endswith('p') else round(w * 1000 / 468); s = headroom(st, h / w); ext = any(c.name.startswith('Ext') for c in bpy.data.collections); st.setup(w, h, spp, exposure=st.expo, bounces=(6, 3, 3, 6), clamp=5, adaptive=.02); c = st.sc.cycles; c.denoising_quality = 'HIGH'; c.denoising_prefilter = 'ACCURATE'; st.sc.view_settings.look = 'AgX - Medium High Contrast'; st.sc.render.image_settings.file_format = 'PNG'; return st, d, s
if __name__ == '__main__':
    id, mode = sys.argv[1:3]; W_ = int(os.environ.get('WIDTH', 1920)); N_ = int(os.environ.get('SPP', 48)); t0 = time.time(); st, d, s = ready3(id, W_, N_); last = int(round(d['dur'] * 24)); print('BUILT', id, 'shift', round(s, 3), round(time.time() - t0, 1), flush=True)
    if mode == 'still': out = sys.argv[4]; J = [(max(1, int(last * float(q) / 100)), f'{out}/{id}_{q}.png') for q in sys.argv[3].split(',')]
    else: out = f'{SCR}/f3/{id}'; J = [(f, f'{out}/{f:04d}.png') for f in range(1, last + 1, int(os.environ.get('STEP', 1)))]
    os.makedirs(out, exist_ok=True)
    for f, o in J:
        if mode == 'seq' and os.path.exists(o): continue
        t1 = time.time(); st.sc.frame_set(f); st.sc.render.filepath = o[:-4] + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(o[:-4] + '.tmp.png', o); print('FRAME', id, f, round(time.time() - t1, 1), flush=True)
    print('DONE', id, round(time.time() - t0), flush=True)
