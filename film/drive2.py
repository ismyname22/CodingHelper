"""render driver of the animation-film version. drive2.py list | info | <id> still f,f | <id> seq"""
import sys, os, time, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from film2 import *
import film2
def make2(id):
    d = F[id]; st = Stage(d['dur'], seed=sum(map(ord, id)) + 7); st.expo = 0; st.rime = float(os.environ.get('RIME', 42)) if os.environ.get('PIX') else float(os.environ.get('RIME', 95)); st.lines, st.cues = [], []; d['fn'](st); (__import__('look3').polish(st, id) if os.environ.get('PIX') else None); st.rimc = getattr(st, 'rimset', (.62, .78, 1)); os.makedirs(SCR + '/meta', exist_ok=True); json.dump(dict(dur=d['dur'], lines=st.lines, cues=st.cues), open(f'{SCR}/meta/{id}.json', 'w')); return st, d
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'list': print(' '.join(ORDER)); sys.exit()
    if a[1] == 'info':
        t = 0
        for i in ORDER: print(f"{i:5s} {F[i]['dur']:6.2f}  at {t:7.2f}"); t += F[i]['dur']
        print('total', round(t, 2)); sys.exit()
    if a[1] == 'timeline':          # builds every shot once: starts, lines, cues for sound, titles and subtitles
        import multiprocessing as mp; n, k = int(a[2]), int(a[3])
        for i in ORDER[k::n]: make2(i)
        sys.exit()
    if a[1] == 'collect':
        t = 0; T = {}
        for i in ORDER: m = json.load(open(f'{SCR}/meta/{i}.json')); assert abs(m['dur'] - F[i]['dur']) < 1e-6, i; T[i] = dict(start=t, len={k: D(k) for k, _ in m['lines']}, **m); t = round((t + m['dur']) * 24) / 24
        json.dump(T, open(SCR + '/timeline.json', 'w'), indent=1); used = [k for v in T.values() for k, _ in v['lines']]; print('timeline', len(T), 'shots', t, 's; lines', len(used), 'missing', set(lines.L) - set(used), 'double', len(used) - len(set(used))); sys.exit()
    id, mode = a[1], a[2]; t0 = time.time(); st, d = make2(id); PROTO = os.environ.get('PROTO') == '1'; d['step'] = max(2, d['step']) if PROTO else d['step'];          # PROTO=1: quick version of the whole film
    w, h = (1280, 720) if not id.endswith('p') else (468, 1000)
    outd = any(c.name.startswith('Ext') for c in bpy.data.collections); PX = bool(os.environ.get('PIX')); st.setup(w, h, int(os.environ.get('SPPX3', 2) if PX else os.environ.get('SPPX', 4)) if outd else ({'18b': 5, '22b': 7}[id] if PX and id in ('18b', '22b') else int(os.environ.get('SPP', 3))), exposure=st.expo, bounces=(3, 1, 2, 3), adaptive=.05); st.sc.cycles.adaptive_min_samples = 2; st.sc.render.resolution_percentage = int(100 * float(os.environ.get('SCALE', .75))); 

    if PX:
        from final3d import headroom; print('shift', round(headroom(st, h / w), 3)); d['step'] = max(d['step'], int(os.environ.get('MINSTEP', 1)), int(os.environ.get('CALM', 1)))
    if 'THREADS' in os.environ: st.sc.render.threads_mode = 'FIXED'; st.sc.render.threads = int(os.environ['THREADS'])
    print('built', id, d['dur'], round(time.time() - t0, 1), flush=True)
    if mode == 'still':
        os.makedirs(SCR + '/st2', exist_ok=True); last = int(d['dur'] * FPS)
        for f in a[3].split(','): f = max(1, min(last, int(float(f[:-1]) * last / 100) if f.endswith('%') else int(f))); t1 = time.time(); st.still(f, f'{SCR}/st2/{id}_{f:03d}.png'); print('still', f, round(time.time() - t1, 1), flush=True)
    else:
        out = f"{SCR}/{os.environ.get('FRDIR', 'fr2')}/{id}"; os.makedirs(out, exist_ok=True); last = int(round(d['dur'] * FPS)); fr = list(range(1, last + 1, d['step'])); fr += [last] if fr[-1] != last else []; cam = []
        for f in range(1, last + 1): st.sc.frame_set(f); cam.append(np.r_[np.array(st.camera.matrix_world).ravel(), st.camera.data.lens])
        np.savez(out + '/cam.npz', cam=np.array(cam), step=d['step'], expo=st.expo); import pack; st.pack = pack.pack; ok = st.seq(out, fr, float(os.environ.get('BUDGET', 1e9)))
        if ok and d['step'] > 1:        # quick motion: render the in-between frames for real
            import subprocess; r_ = subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__)) + '/post2.py', id, 'fast'], capture_output=True, text=True); assert 'FAST' in r_.stdout, r_.stderr[-600:]; ex = [int(q) for l in r_.stdout.splitlines() if l.startswith('FAST') for q in l.split()[1:]]; ex = sorted(set(ex) | {f for k, t in st.lines if not PROTO and lines.L[k][0] in 'YM' for f in range(max(2, int(t * 24)), min(last, int((t + D(k)) * 24) + 3)) if f not in fr and not (PX and d['step'] == 3 and f % 3 == 0)} | {f for a_ in st.actors.values() if a_.kind == 'human' for t in (a_.blinks or []) if PX for f in range(max(2, int(t * 24)), min(last, int(t * 24) + 6)) if f not in fr}); X_ = {k: v for k, v in (p_.split(':') for p_ in os.environ.get('REAL', '26c:60-132').split(',') if p_)}; ex = sorted(set(ex) | {f for f in range(*(lambda r: (int(r[0]), min(last, int(r[1]))))(X_[id].split('-'))) if f not in fr}) if PX and id in X_ else ex; print('fast motion', len(ex), 'of', last - len(fr), flush=True); ok = st.seq(out, ex)
        if ok: open(out + '/done', 'w').close()
        print('DONE' if ok else 'PARTIAL', id, len(fr), 'frames', round(time.time() - t0), 's', flush=True)
