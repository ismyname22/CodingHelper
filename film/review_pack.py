"""neutral test package of one 10 s segment for a tester who knows nothing. review_pack.py <segment 1..51> <version> -> blind/<random>/ (clip, sheets, voice measurements); the key is kept in rev/log.jsonl"""
import sys, os, json, subprocess as sp, secrets, numpy as np, cv2, soundfile as sf
SCR = os.environ.get('FILM_SCR', '/tmp/claude-0/s/888709046656/scratchpad'); n, ver = sys.argv[1], sys.argv[2]; SD = os.environ.get('SEGDIR', 'seg2'); T = json.load(open(SCR + '/timeline.json')); a, b = (lambda p: (T[p[0]]['start'], T[p[1]]['start'] + T[p[1]]['dur']))(n.split('-')) if '-' in n else ((int(n) - 1) * 10., int(n) * 10.); LEN = b - a; key = secrets.token_hex(4); O = f'{SCR}/blind/{key}'; os.makedirs(O); R = SCR + '/rev'; os.makedirs(R, exist_ok=True)
use = [k for k, v in T.items() if v['start'] < b - .01 and v['start'] + v['dur'] > a + .01]; miss = [k for k in use if not os.path.exists(f'{SCR}/{SD}/{k}.mp4')]
if miss: os.rmdir(O); sys.exit('missing ' + ' '.join(miss))
open(O + '/l.txt', 'w').write(''.join(f"file '{SCR}/{SD}/{k}.mp4'\n" for k in use)); s0 = T[use[0]]['start']; mix = SCR + '/mix2_raw.wav'
sp.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', O + '/l.txt', '-ss', str(a), '-t', str(LEN), '-i', mix, '-filter_complex', f'[0:v]trim=start={a - s0}:duration={LEN},setpts=PTS-STARTPTS[v]', '-map', '[v]', '-map', '1:a', '-af', 'volume=1.6dB,alimiter=limit=.85', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-t', str(LEN), O + '/clip.mp4'], check=True); os.remove(O + '/l.txt')
c = cv2.VideoCapture(O + '/clip.mp4'); F = []
while True:
    ok, f = c.read()
    if not ok: break
    F.append(f)
lab = lambda im, t: cv2.putText(im, t, (8, 24), 0, .65, (0, 255, 255), 2, cv2.LINE_AA); S = lambda f, w: cv2.resize(f, (w, w * 9 // 16), interpolation=cv2.INTER_AREA); N = len(F)
grid = lambda L, k: np.vstack([np.hstack((L[i:i + k] + [np.zeros_like(L[0])] * k)[:k]) for i in range(0, len(L), k)])
LEN < 15 and cv2.imwrite(O + '/overview_every_half_second.jpg', grid([lab(S(F[i], 480), f'{i / 24:.1f}s') for i in range(6, N, 12)], 4), [1, 90])
if LEN >= 15:
    G = [lab(S(F[i], 480), f'{i / 24:.1f}s') for i in range(6, N, 20)]
    for j in range(0, len(G), 24): cv2.imwrite(f'{O}/overview_{j // 24 + 1}.jpg', grid(G[j:j + 24], 4), [1, 90])
g = [S(cv2.cvtColor(f, 6), 240).astype(float) for f in F]; d = np.array([0] + [np.abs(g[i] - g[i - 1]).mean() for i in range(1, N)]); cuts = [i for i in range(2, N - 1) if d[i] > 12 and d[i] > 4 * max(d[i - 1], d[i + 1], .5)]; e = d.copy(); e[cuts] = 0; q = np.convolve(e, np.ones(8), 'same'); pk = []
for i in np.argsort(-q):
    if all(abs(i - p) > 30 for p in pk) and 5 <= i < N - 5: pk.append(int(i))
    if len(pk) == (3 if LEN < 15 else 5): break
cv2.imwrite(O + '/motion_consecutive_frames.jpg', np.vstack([np.hstack([lab(S(F[min(N - 1, max(0, p - 4 + k))], 400), f'{(p - 4 + k) / 24:.2f}s') for k in r]) for p in sorted(pk) for r in (range(0, 4), range(4, 8))]), [1, 90])
for j, i in enumerate(np.linspace(18, N - 19, 4 if LEN < 15 else 8).astype(int)): cv2.imwrite(f'{O}/still_{i / 24:.1f}s.jpg', F[i], [1, 92])
v, sr = sf.read(SCR + '/stem2_vo.wav'); x, _ = sf.read(mix); v = v[int(a * sr):int(b * sr)].mean(1); x = x[int(a * sr):int(b * sr)].mean(1); sub = [s for s in json.load(open(SCR + '/subs2.json')) if s[1] > a and s[0] < b]; import librosa; rep = dict(cuts_at_s=[round(i / 24, 2) for i in cuts], lines=[])
rms = lambda q: round(float(20 * np.log10(np.sqrt((q ** 2).mean()) + 1e-6)), 1)
for s in sub:
    i, j = max(0, int((s[0] - a) * sr)), min(len(v), int((s[1] - a) * sr)); y = librosa.resample(v[i:j].astype(np.float32), orig_sr=sr, target_sr=16000)
    if len(y) < 4000: continue
    f0, _, _ = librosa.pyin(y, fmin=70, fmax=500 if s[3] == 'H' else 320, sr=16000); f0 = f0[~np.isnan(f0)]; en = librosa.feature.rms(y=y)[0]
    rep['lines'].append(dict(speaker=dict(N='narrator', Y='man', M='man', H='robot')[s[3]], text=s[4].replace('Hamoody', 'Hamudi'), start_s=round(s[0] - a, 2), end_s=round(s[1] - a, 2), words_per_s=round(len(s[4].split()) / (s[1] - s[0]), 1), pitch_hz=round(float(np.median(f0))) if len(f0) else None, pitch_range_semitones=round(float(12 * np.log2(np.percentile(f0, 95) / np.percentile(f0, 5))), 1) if len(f0) > 5 else None, loudness_variation_db=round(float(np.std(20 * np.log10(en[en > en.max() * .05] + 1e-6))), 1), voice_db=rms(v[i:j]), everything_else_db=rms(x[i:j] - v[i:j])))
rep['total_loudness_db'] = rms(x); json.dump(rep, open(O + '/sound_measurements.json', 'w'), indent=1); sf.write(O + '/sound.wav', x * 1.2, sr)
open(R + '/log.jsonl', 'a').write(json.dumps(dict(key=key, segment=n, version=ver, shots=use)) + '\n'); print(n, ver, O, use)
