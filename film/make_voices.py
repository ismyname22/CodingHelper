"""dialogue: Kokoro-82M (Apache-2.0) + light 'speaker in a robot chest' processing for HAMUDI"""
import numpy as np, onnxruntime as ort, soundfile as sf, os, json
from scipy.signal import butter, sosfilt, fftconvolve
from kokoro_onnx.tokenizer import Tokenizer
A = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets'); O = A + '/vo'; os.makedirs(O, exist_ok=True)
tk = Tokenizer(); so = ort.SessionOptions(); so.intra_op_num_threads = 3; S = ort.InferenceSession(A + '/kokoro-q8.onnx', so)
def raw(t, v, sp):
    ids = tk.tokenize(tk.phonemize(t, 'en-us')); vs = v if isinstance(v, dict) else {v: 1}
    st = sum(w * np.fromfile(f'{A}/voices/{n}.bin', np.float32).reshape(-1, 1, 256)[len(ids)] for n, w in vs.items())
    a = S.run(None, {'input_ids': np.array([[0, *ids, 0]], np.int64), 'style': st.astype(np.float32), 'speed': np.array([sp], np.float32)})[0].ravel()
    e = np.where(np.abs(a) > .012)[0]; a = a[max(0, e[0] - 480): e[-1] + 1400]; a[-600:] *= np.linspace(1, 0, 600); return a
def robot(a):
    sr = 24000; n = np.arange(len(a)); hp = sosfilt(butter(2, 170, 'hp', fs=sr, output='sos'), a); d = int(.0062 * sr); comb = hp.copy(); comb[d:] += .36 * hp[:-d]; d2 = int(.0121 * sr); comb[d2:] += .16 * hp[:-d2]
    mod = comb * (1 + .10 * np.sin(2 * np.pi * 62 * n / sr)); bp = sosfilt(butter(2, [900, 4200], 'bp', fs=sr, output='sos'), comb); out = .82 * mod + .38 * np.tanh(3 * bp) * .5; return out
MAN = {'am_michael': .75, 'am_fenrir': .25}; YNG = {'am_michael': .6, 'am_adam': .4}; H = {'am_puck': .7, 'am_echo': .3}
L = {  # id: (who, text, speed)
 'n1': ('M', "Ten years ago, I took a picture of myself.", .90), 'n2': ('M', "There was nothing special about that day.", .90),
 'y1': ('Y', "Okay, HAMOODY. Wave.", 1.0), 'y2': ('Y', "It's okay. Again.", .92),
 'h1': ('H', "Good morning! It is Tuesday. I made you coffee.", 1.02), 'm1': ('M', "You made coffee. By yourself?", 1.0), 'm2': ('M', "HAMOODY... is this salt?", .92), 'h2': ('H', "The recipe said: to taste. I cannot taste.", 1.0),
 'h3': ('H', "Good morning, everyone!", 1.02), 'h4': ('H', "I taught them that.", 1.0), 'm3': ('M', "I can tell.", .95),
 'm4': ('M', "Small. Silent. A light that can fly.", .90), 'h5': ('H', "We have lamps.", .98), 'm5': ('M', "Lamps don't dance.", .92),
 'h6': ('H', "What is it for?", 1.0), 'm6': ('M', "I don't know yet.", .92), 'h7': ('H', "Ah. My favorite kind.", .98),
 'm7': ('M', "First flight. Nice and easy...", .95), 'h8': ('H', "I am fine. My dignity is not.", .96),
 'm8': ('M', "Screwdriver.", 1.0), 'm9': ('M', "This is a banana.", .95), 'h9': ('H', "You skipped lunch.", 1.0),
 'm10': ('M', "There you are.", .85), 
 'm11': ('M', "No, no, no, no!", 1.12), 'm12': ('M', "You're reading my controller!", 1.08), 'h10': ('H', "I am reading your face. It is much easier.", 1.0),
 'm13': ('M', "Best of three?", 1.0), 'h11': ('H', "It is already best of forty-one.", 1.0),
 'h12': ('H', "Was I really that small?", .92), 'm14': ('M', "You had one arm. And you fell over. Every single time.", .92), 'h13': ('H', "So... what changed?", .90), 'm15': ('M', "Nothing. I just kept picking you up.", .86),
 'h14': ('H', "All four thousand are awake.", .96), 'm16': ('M', "Go on. You press it.", .92), 'h15': ('H', "Me?", .92),
 'h16': ('H', "That... is me.", .84), 'm17': ('M', "That's you, buddy.", .88),
 'h17': ('H', "Is this how you imagined it?", .92), 'm18': ('M', "The robots, yes. The lab... yes.", .88), 'm19': ('M', "Not the friend.", .82),
 'h18': ('H', "Who is this picture for?", .96), 'm20': ('M', "For someone who doesn't believe it yet.", .86)}
D = {}
for k, (w, t, sp) in L.items():
    a = raw(t, {'M': MAN, 'Y': YNG, 'H': H}[w], sp); a = robot(a) if w == 'H' else a; r = np.sqrt((a[np.abs(a) > .02] ** 2).mean()); a = np.tanh(a / r * .11 * 1.0) ; sf.write(f'{O}/{k}.wav', a.astype(np.float32), 24000); D[k] = dict(who=w, text=t.replace('HAMOODY', 'HAMUDI'), dur=round(len(a) / 24000, 2))
json.dump(D, open(O + '/index.json', 'w'), indent=1); print({k: v['dur'] for k, v in D.items()})
