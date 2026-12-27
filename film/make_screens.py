"""UI screens, posters and the in-film racing game (pseudo-3D renderer)"""
import os, math, random, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = os.environ.get('FILM_ASSETS', '/tmp/claude-0/s/888709046656/scratchpad/assets') + '/screens'; os.makedirs(OUT + '/game', exist_ok=True)
import glob
F = [f for f in glob.glob('/usr/share/fonts/**/*.ttf', recursive=True)]
mono = next((f for f in F if 'Mono' in f and 'Bold' not in f and 'Obl' not in f), F[0]); sans = next((f for f in F if 'DejaVuSans-Bold.ttf' in f or 'LiberationSans-Bold.ttf' in f), F[0])
fm = lambda s: ImageFont.truetype(mono, s); fs = lambda s: ImageFont.truetype(sans, s)
C, O, W, G = (70, 200, 255), (255, 140, 50), (225, 235, 240), (90, 110, 125)
def base(w=960, h=540, c=(8, 13, 20)): im = Image.new('RGB', (w, h), c); return im, ImageDraw.Draw(im)
def code():
    im, d = base(); src = open(__file__).read().split('\n')[20:62]; rnd = random.Random(2); d.rectangle((0, 0, 960, 30), fill=(18, 26, 36)); d.text((16, 6), 'hamudi/core/personality.py', font=fm(16), fill=G)
    L = ['class Friend(Robot):', '    """version 412 — still terrible at coffee"""', '', '    def __init__(self, human):', '        self.human = human', '        self.humor = 0.92', '        self.patience = float("inf")', '        self.left_hand = "orange"   # never change this', '', '    def good_morning(self):', '        cup = self.make_coffee(sugar=False)', '        if self.confidence(cup) < 0.5:', '            self.say("statistically drinkable")', '        return cup', '', '    def when_falling(self):', '        while not self.standing:', '            self.human.pick_me_up()', '            self.try_again()', '', '    def play(self, game):', '        return self.win(politely=True)']
    for i, l in enumerate(L):
        d.text((18, 44 + i * 22), f'{i+1:3d}', font=fm(16), fill=(50, 64, 76)); col = (110, 135, 120) if '"""' in l else (O if l.strip().startswith(('class', 'def', 'while', 'if', 'return')) else (175, 205, 225)); d.text((66, 44 + i * 22), l, font=fm(16), fill=col)
    im.save(OUT + '/code.png')
def dash(name, seed, title):
    im, d = base(); rnd = random.Random(seed); d.text((24, 16), title, font=fs(24), fill=W); d.text((780, 20), 'ONLINE', font=fm(18), fill=(90, 230, 150))
    for k in range(3):
        x0 = 24 + k * 310; d.rounded_rectangle((x0, 60, x0 + 290, 230), 8, fill=(13, 22, 32)); y = 150; P = []
        for i in range(60): y += rnd.gauss(0, 9); y = min(210, max(90, y)); P.append((x0 + 10 + i * 4.6, y))
        d.line(P, fill=(C, O, (120, 230, 170))[k], width=3); d.text((x0 + 12, 68), ('TORQUE', 'POWER', 'YIELD')[k], font=fm(14), fill=G)
    d.rounded_rectangle((24, 250, 600, 515), 8, fill=(13, 22, 32)); cx, cy = 310, 382
    for r in (40, 70, 100, 120): d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(C if r != 100 else O), width=2)
    for a in range(0, 360, 15): r = math.radians(a); d.line((cx + 100 * math.cos(r), cy + 100 * math.sin(r), cx + 120 * math.cos(r), cy + 120 * math.sin(r)), fill=C, width=2)
    for i in range(4): a = math.pi / 4 + i * math.pi / 2; x, y = cx + 170 * math.cos(a), cy + 80 * math.sin(a); d.ellipse((x - 28, y - 28, x + 28, y + 28), outline=W, width=2); d.line((x, y, cx, cy), fill=G)
    for i in range(9): w = rnd.randint(60, 270); d.rectangle((625, 255 + i * 29, 925, 270 + i * 29), fill=(16, 28, 40)); d.rectangle((625, 255 + i * 29, 625 + w, 270 + i * 29), fill=(C if i % 3 else O))
    im.save(f'{OUT}/{name}.png')
def poster():
    im, d = base(600, 850, (222, 210, 188)); d.rectangle((30, 30, 570, 820), outline=(40, 40, 50), width=4)
    d.ellipse((150, 160, 450, 460), fill=(224, 92, 40)); d.rectangle((225, 330, 375, 560), fill=(35, 45, 62)); d.rectangle((240, 210, 360, 320), fill=(35, 45, 62)); [d.ellipse((x - 14, 248, x + 14, 280), fill=(235, 230, 215)) for x in (272, 328)]
    d.text((300, 650), 'BUILD', font=fs(86), fill=(35, 45, 62), anchor='mm'); d.text((300, 740), 'ANYWAY', font=fs(86), fill=(224, 92, 40), anchor='mm'); im.save(OUT + '/poster.png')
def selfie_placeholder():
    if not os.path.exists(OUT + '/selfie.png'): im, d = base(400, 860, (60, 60, 70)); im.save(OUT + '/selfie.png')
def game(n=300):
    """10 fps-ish drive, 640x360"""
    w, h = 640, 360; rnd = random.Random(7); hills = [(rnd.random() * w * 3, 30 + rnd.random() * 60, 60 + rnd.random() * 120) for _ in range(30)]
    trees = [(k * 7 + rnd.random() * 4, rnd.choice((-1, 1)) * (1.35 + rnd.random() * 1.6), rnd.random()) for k in range(500)]
    curve = lambda z: 1.7 * math.sin(z * .011) + 1.1 * math.sin(z * .027 + 1); hor = 150
    def car(d, x, y, s, c, lean, face=None):
        d.ellipse((x - 46*s, y - 6*s, x + 46*s, y + 9*s), fill=(30, 20, 45)); d.rounded_rectangle((x - 44*s, y - 24*s, x - 26*s, y + 4*s), 4*s, fill=(20, 20, 26)); d.rounded_rectangle((x + 26*s, y - 24*s, x + 44*s, y + 4*s), 4*s, fill=(20, 20, 26))
        d.rounded_rectangle((x - 36*s + lean, y - 32*s, x + 36*s + lean, y - 4*s), 9*s, fill=c); d.rounded_rectangle((x - 40*s + lean, y - 42*s, x + 40*s + lean, y - 34*s), 3*s, fill=tuple(int(q * .7) for q in c)); d.rectangle((x - 26*s + lean, y - 20*s, x - 14*s + lean, y - 12*s), fill=(255, 60, 40)); d.rectangle((x + 14*s + lean, y - 20*s, x + 26*s + lean, y - 12*s), fill=(255, 60, 40))
        if face == 'r': d.rounded_rectangle((x - 19*s + lean, y - 74*s, x + 19*s + lean, y - 44*s), 9*s, fill=(235, 232, 222)); d.line((x + 12*s + lean, y - 74*s, x + 15*s + lean, y - 90*s), fill=(90, 90, 90), width=max(1, int(2*s))); d.ellipse((x + 11*s + lean, y - 96*s, x + 19*s + lean, y - 88*s), fill=(255, 130, 30))
        else: d.ellipse((x - 16*s + lean, y - 76*s, x + 16*s + lean, y - 44*s), fill=(206, 150, 112)); d.rectangle((x - 14*s + lean, y - 50*s, x + 14*s + lean, y - 40*s), fill=(18, 18, 22))
    for fi in range(n):
        t = fi / 12; z0 = t * 34; im = Image.new('RGB', (w, h)); a = np.zeros((h, w, 3), np.float32); yy = np.arange(h)[:, None]; k = np.clip(yy / hor, 0, 1); sky = (1 - k)[..., None] * np.array([52, 24, 92]) + k[..., None] * np.array([255, 128, 84]); a[:] = sky
        im = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(im); d.ellipse((260 - curve(z0) * 14, 60, 380 - curve(z0) * 14, 180), fill=(255, 226, 130))
        for x, hh, ww in hills: xx = (x - curve(z0) * 60 - t * 6) % (w * 3) - w; d.polygon([(xx - ww, hor + 2), (xx, hor - hh), (xx + ww, hor + 2)], fill=(92, 44, 112))
        cx = 0; X = {}; dx = 0; prev = None
        for y in range(hor, h):
            zz = 1.0 * 130 / (y - hor + 1.2); X[y] = (w / 2 + (curve(z0 + zz) - curve(z0)) * 85 * min(1, zz / 26), 150 / zz * 1.5, zz)
        for y in range(hor, h):
            c, hw, zz = X[y]; s = int((z0 + zz) / 3) % 2; d.line((0, y, w, y), fill=((44, 120, 84) if s else (36, 104, 76))); d.line((c - hw * 1.12, y, c + hw * 1.12, y), fill=((240, 240, 240) if s else (228, 62, 50))); d.line((c - hw, y, c + hw, y), fill=(66, 58, 84))
            if s: d.line((c - hw * .02 - 1, y, c + hw * .02 + 1, y), fill=(240, 220, 160))
        for zt, sx, r in sorted(trees, reverse=True):
            zz = zt - z0
            if 1.3 < zz < 90:
                y = hor + 130 / zz - 1.2
                if y < h + 80: yi = int(min(h - 1, max(hor, y))); hw = 150 / zz * 1.5; x = X[yi][0] + sx * hw * 1.3; s = 150 / zz * 1.1; d.rectangle((x - s * .05, y - s * .5, x + s * .05, y), fill=(70, 40, 40)); d.polygon([(x - s * .34, y - s * .3), (x, y - s * 1.4), (x + s * .34, y - s * .3)], fill=(24 + int(r * 30), 88, 80))
        gap = 1.0 * math.sin(t * .55) + (1.3 if t > 17 else 0); my, ry = 318 - 0, 318 - gap * 34; o = [(ry, 'r'), (my, 'm')]; o.sort()
        for y, q in o:
            yi = int(min(h - 1, y)); s = (y - hor) / 168 * 1.05; x = X[yi][0] + (62 if q == 'r' else -62) * s * 1.1 + 16 * math.sin(t * (1.1 if q == 'r' else 1.4) + (0 if q == 'r' else 2)); car(d, x, y + 1.5 * math.sin(t * 40), s, (242, 112, 28) if q == 'r' else (28, 30, 40), 5 * math.sin(t * 1.3), q)
        d.rounded_rectangle((14, 12, 150, 64), 8, fill=(20, 14, 40)); d.text((24, 16), 'LAP 3/3', font=fs(18), fill=(255, 255, 255)); d.text((24, 38), f'{int(t//60)}:{t%60:05.2f}', font=fm(18), fill=(255, 210, 90)); lead = gap > 0
        d.rounded_rectangle((470, 12, 626, 64), 8, fill=(20, 14, 40)); d.text((480, 16), '1  ' + ('HAMUDI' if lead else 'BOSS'), font=fs(17), fill=(255, 160, 60) if lead else (255, 255, 255)); d.text((480, 38), '2  ' + ('BOSS' if lead else 'HAMUDI'), font=fs(17), fill=(255, 255, 255) if lead else (255, 160, 60))
        im.save(f'{OUT}/game/{fi+1:04d}.png')
    im = im.filter(ImageFilter.GaussianBlur(3)); d = ImageDraw.Draw(im); d.text((320, 130), 'HAMUDI WINS', font=fs(58), fill=(255, 170, 50), anchor='mm', stroke_width=4, stroke_fill=(30, 14, 50)); d.text((320, 200), '21 : 20', font=fs(44), fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(30, 14, 50)); im.save(OUT + '/win.png')
code(); dash('dash1', 1, 'CELL 04 / MOTION'); dash('dash2', 5, 'FIREFLY / SWARM CONTROL'); dash('dash3', 9, 'FABRICATION QUEUE'); poster(); selfie_placeholder(); game()
