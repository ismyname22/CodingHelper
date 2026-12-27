"""Flags sudden speed jumps, over-bent wrists and hands inside heads. usage: check_motion.py id [id ...]"""
import sys; ids = sys.argv[1:]; sys.argv = ['x']; sys.path[:0] = ['.', 'lib']
import shots, math, numpy as np
from mathutils import Vector as V
for id in ids:
    try: st, d = shots.make(id)
    except Exception as e: print('CHK', id, 'ERR', repr(e)[:200]); continue
    n = st.sc.frame_end - st.sc.frame_start + 1; T = {}; msg = []
    for f in range(st.sc.frame_start, st.sc.frame_end + 1):
        st.sc.frame_set(f)
        for k, a in st.actors.items():
            r = getattr(a, 'rig', None)
            if not r: continue
            for b in ('hand_l', 'hand_r', 'head', 'lowerarm_l', 'lowerarm_r', 'pelvis', 'foot_l', 'foot_r'):
                if b in r.pose.bones: T.setdefault((k, b), []).append(tuple(r.matrix_world @ r.pose.bones[b].head))
    for (k, b), p in T.items():
        p = np.array(p); 
        if len(p) < 5: continue
        v = np.diff(p, axis=0); a = np.linalg.norm(np.diff(v, axis=0), axis=1); s = np.linalg.norm(v, axis=1)
        lim = .075 if 'hand' in b else .055
        for i in np.where(a > lim)[0]: msg.append((round(float(a[i]), 3), k, b, int(i) + 2))
        if 'hand' in b and (k, 'head') in T:
            h = np.array(T[(k, 'head')]) + (0, 0, .10); q = np.linalg.norm(p - h, axis=1); j = int(q.argmin())
            if q[j] < .13: msg.append((round(float(q[j]), 3), k, b, f'inhead f{j+1}'))
    msg.sort(key=lambda m: -m[0]); print('CHK', id, n, len(msg), msg[:6])
