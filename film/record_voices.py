"""records every line several times with Chatterbox (MIT licence, synthetic reference voices). usage: record_voices.py <part> <parts>"""
import sys, os, time, torch, numpy as np, soundfile as sf; from pathlib import Path
from lines import L
from chatterbox.tts import ChatterboxTTS
S = os.environ.get('FILM_SCR', '/tmp/claude-0/s/888709046656/scratchpad'); O = S + '/vo2/takes'; os.makedirs(O, exist_ok=True); torch.set_num_threads(2); m = ChatterboxTTS.from_local(Path(S + '/hf/cb'), 'cpu'); R = dict(M='man', N='man', Y='young', H='hamudi'); a, n = int(sys.argv[1]), int(sys.argv[2])
ONLY = os.environ.get('ONLY', '').split(); T0 = int(os.environ.get('T0', 0))
for take in range(T0, T0 + int(os.environ.get('TAKES', 3))):
    for i, (k, (w, t, ex, cfg)) in enumerate(L.items()):
        p = f'{O}/{k}_{take}.wav'
        if ONLY and k not in ONLY: continue
        if (ONLY.index(k) if ONLY else i) % n != a or os.path.exists(p): continue
        torch.manual_seed(100 + take * 17 + i); t0 = time.time(); w_ = m.generate(t, audio_prompt_path=f'{S}/vo2/ref/{R[w]}.wav', exaggeration=ex + (0, .12, -.08)[take % 3], cfg_weight=cfg, temperature=.8); sf.write(p, w_.squeeze().numpy(), m.sr); print('LINE', k, take, round(w_.shape[-1] / m.sr, 2), round(time.time() - t0, 1), flush=True)
print('DONE', flush=True)
