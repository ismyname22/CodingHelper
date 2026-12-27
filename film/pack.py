"""Shrinks finished EXR frames in place (drops the noisy pass, half-float depth/motion). usage: pack.py [seconds to keep running]; FR=folder, one frame: pack.pack(path)"""
import OpenEXR, glob, os, sys, time, numpy as np
FR = os.environ.get('FR', '/tmp/claude-0/s/888709046656/scratchpad/fr')
def pack(p):
    with OpenEXR.File(p, separate_channels=True) as e:
        if all('Noisy' not in q.name() for q in e.parts): return
        ch = {k: v.pixels.copy() for q in e.parts if 'Noisy' not in q.name() for k, v in q.channels.items()}
    col = {k: v.astype(np.float16) for k, v in ch.items() if 'Combined' in k and not k.endswith('.A')}; fine = lambda k, v: np.round(v * 16) / 16 if 'Vector' in k else (np.clip(v, -6e4, 6e4).astype(np.float16).view(np.uint16) + 1 & 0xFFFE).view(np.float16); rest = {k: np.clip(fine(k, np.nan_to_num(v, posinf=6e4)), -6e4, 6e4).astype(np.float16) for k, v in ch.items() if 'Combined' not in k}
    P = [OpenEXR.Part({'compression': OpenEXR.DWAA_COMPRESSION, 'type': OpenEXR.scanlineimage}, col, 'col'), OpenEXR.Part({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, rest, 'rest')]
    t = p + '.pk'; OpenEXR.File(P).write(t); os.rename(t, p)
if __name__ == '__main__':
    end = time.time() + float(sys.argv[1]) if len(sys.argv) > 1 else 0; seen = set()
    while True:
        for p in sorted(glob.glob(FR + '/*/[0-9]*.exr')):
            if '.tmp.' in p or p in seen or time.time() - os.path.getmtime(p) < 60: continue
            try: pack(p); seen.add(p)
            except Exception as ex: print('skip', p, repr(ex)[:120], flush=True); seen.add(p)
        if time.time() > end: break
        time.sleep(30)
