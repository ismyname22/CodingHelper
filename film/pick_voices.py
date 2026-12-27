"""checks every take (Whisper: are all words there? tempo? long gaps?), keeps the best one per line, trims, processes and stores it with its length.
usage: pick_voices.py  -> $SCR/vo2/final/<id>.wav + index.json, prints weak lines"""
import os, sys, glob, json, re, difflib, warnings, numpy as np, soundfile as sf, librosa, torch; warnings.filterwarnings('ignore')
from transformers import WhisperProcessor, WhisperForConditionalGeneration; from lines import L
S = os.environ.get('FILM_SCR', '/tmp/claude-0/s/888709046656/scratchpad'); T, O = S + '/vo2/takes/', S + '/vo2/final/'; os.makedirs(O, exist_ok=True); C = O + 'judge.json'; J = json.load(open(C)) if os.path.exists(C) else {}
new = [p for p in sorted(glob.glob(T + '*.wav')) if os.path.basename(p) not in J]
if new: P = WhisperProcessor.from_pretrained(S + '/hf/wh'); M = WhisperForConditionalGeneration.from_pretrained(S + '/hf/wh')
norm = lambda t: re.sub(r'hamood[iy]|hamudi|hammood[iy]|hamuti|humudi', 'hamoody', re.sub(r"[^a-z0-9' ]", ' ', t.lower().replace('412', 'four hundred and twelve').replace('4000', 'four thousand').replace('4,000', 'four thousand').replace('10 years', 'ten years').replace('3 years', 'three years'))).split()
for p in new:
    a, sr = sf.read(p); x = librosa.resample(a.astype(np.float32), orig_sr=sr, target_sr=16000); k = os.path.basename(p).rsplit('_', 1)[0]
    with torch.no_grad(): t = P.batch_decode(M.generate(P(x, sampling_rate=16000, return_tensors='pt').input_features), skip_special_tokens=True)[0].strip()
    iv = librosa.effects.split(x, top_db=34, frame_length=1024, hop_length=256); b, e = iv[0][0] / 16000, iv[-1][1] / 16000; gap = max([0] + [(iv[i + 1][0] - iv[i][1]) / 16000 for i in range(len(iv) - 1)]); w, g = norm(L[k][1]), norm(t); J[os.path.basename(p)] = dict(m=round(difflib.SequenceMatcher(None, ' '.join(w), ' '.join(g)).ratio(), 2), wps=round(len(w) / (e - b), 2), gap=round(gap, 2), b=round(max(0, b - .04), 3), e=round(e + .12, 3), t=t)
json.dump(J, open(C, 'w'), indent=0); idx, weak = {}, []; RE = open(S + '/t/redo.txt').read().split(); import subprocess
for k, (w, t, ex, cfg) in L.items():
    if k in RE: J_ = {f: j for f, j in J.items() if int(f[:-4].rsplit('_', 1)[1]) >= 5}
    else: J_ = J
    c = [(j['m'] - .10 * max(0, j['wps'] - 3.2) - .25 * max(0, j['gap'] - 1.6), f) for f, j in J_.items() if f.rsplit('_', 1)[0] == k]
    if not c: weak.append(k); print(k, 'missing'); continue
    q, f = max(c); j = J[f]; a, sr = sf.read(T + f); a = a[int(j['b'] * sr):int(j['e'] * sr)].astype(np.float32)
    if w == 'H': a = librosa.resample(a, orig_sr=int(sr * 1.10), target_sr=sr); sf.write(S + '/t/_a.wav', a, sr); f_ = float(np.clip(3.0 / max(.1, j['wps'] * 1.1), .84, .97)); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', S + '/t/_a.wav', '-af', f'atempo={f_:.3f}', S + '/t/_b.wav'], check=True); a = sf.read(S + '/t/_b.wav')[0].astype(np.float32)          # a little higher and smaller, but in no hurry
    n = int(.012 * sr); a[:n] *= np.linspace(0, 1, n); a[-4 * n:] *= np.linspace(1, 0, 4 * n); r = librosa.feature.rms(y=a, frame_length=2048)[0]; a = a * (.085 / np.sqrt(np.mean(r[r > r.max() * .25] ** 2))); a = np.tanh(a * 1.05) / 1.05; sf.write(O + k + '.wav', a, sr); idx[k] = round(len(a) / sr, 3)
    if q < .86: weak.append(k)
    print(f"{k:4s} {f[-5]} q{q:.2f} {j['wps']:.1f}w/s gap{j['gap']:.1f} {idx[k]:5.2f}s | {j['t']}")
json.dump(idx, open(O + 'index.json', 'w'), indent=0); print('WEAK', ' '.join(weak)); print('speech total', round(sum(idx.values()), 1))
