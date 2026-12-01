"""20s car-surprise reel: overlays on base.mov + lamp reveal / end card from the Kamna product photos."""
import sys, math, json, subprocess
import numpy as np
sys.path.insert(0, sys.argv[1]); import refcaps as R
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = sys.argv[1]                     # scratchpad
C = D + '/car/'
PREVIEW = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
W, H, FPS = 1080, 1920, 30
DUR = 54.2; N = int(DUR * FPS)
T_LAMP, T_END = 49.70, 52.00
ON = 49.98                          # switch click
FD = D + '/fonts/'
A = json.load(open(D + '/photos/align.json'))
HI = {n: Image.open(D + f'/photos/hi/{n}.png').convert('RGB') for n in ('05519', '05520')}
R.setup(D, 1080, 1920, lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3, lambda x: 1.0 if x >= 1 else 1 - math.exp(-6 * max(x, 0)) * math.cos(9 * max(x, 0)))
LOGO = Image.open(D + '/cap/logo_src.png').convert('RGBA')

def eout(x):
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease(x):
    x = min(max(x, 0), 1); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def spring(x):
    x = max(x, 0); return 1.0 if x >= 1 else 1 - math.exp(-6 * x) * math.cos(9 * x)
def lerp(a, b, u): return a + (b - a) * u

_f = {}
def F(n, s):
    if (n, s) not in _f: _f[(n, s)] = ImageFont.truetype(n if n.startswith('/') else FD + n, s)
    return _f[(n, s)]
POPX, POP = 'Poppins-800.ttf', 'Poppins-700.ttf'
IT, REG = 'PlayfairDisplay-900i.ttf', 'PlayfairDisplay-400.ttf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
YEL = (255, 216, 74)

# ---------- product photo framing (from the lamp film) ----------
def crop_pad(img, box, bg, out_size):
    l, t, r, b = box
    sx, sy = out_size[0] / (r - l), out_size[1] / (b - t)
    il, it, ir, ib = max(l, 0), max(t, 0), min(r, img.width), min(b, img.height)
    out = Image.new('RGB', out_size, bg)
    pw, ph = max(1, round((ir - il) * sx)), max(1, round((ib - it) * sy))
    part = img.resize((pw, ph), Image.BICUBIC, box=(il, it, ir, ib))
    mask = None
    if it > t + 1:
        fe = min(int(ph * 0.18), 260)
        g = np.ones((ph, pw), np.float32); g[:fe] = np.linspace(0, 1, fe)[:, None] ** 1.5
        mask = Image.fromarray((g * 255).astype(np.uint8))
    out.paste(part, (round((il - l) * sx), round((it - t) * sy)), mask)
    return out

def aligned(n, yb, Ht):
    im = HI[n]; a = A[n]
    bg = tuple(int(v) for v in np.asarray(im.crop((0, 0, im.width, 30))).reshape(-1, 3).mean(0))
    s = Ht / (a['base'] - a['top'])
    l = a['cx'] - 540 / s; t = a['base'] - yb / s
    return crop_pad(im, (l, t, l + W / s, t + H / s), bg, (W, H))

def bloom(arr, amt=0.3):
    hi = np.clip(arr - 150, 0, None) * 1.6
    hb = np.asarray(Image.fromarray(hi.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28)), np.float32)
    return arr + amt * hb

def level(t, t_on):
    x = t - t_on
    if x < 0: return 0.0
    keys = [(0, .0), (.02, .65), (.06, .12), (.11, .85), (.15, .35), (.21, 1.18), (.55, 1.0)]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if x < b: return va + (vb - va) * (x - a) / (b - a)
    return 1.0

# ---------- text helpers ----------
def shadowed(L, blur=10, alpha=170, off=(0, 6)):
    a = L.getchannel('A')
    sh = Image.new('RGBA', L.size, (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255))
    out = Image.new('RGBA', L.size, (0, 0, 0, 0)); out.alpha_composite(sh, off); out.alpha_composite(L); return out

def place(base, im, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.02 or alpha <= 0.01: return
    if scale != 1: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if alpha < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

_em = {}
def emoji_img(ch, size):
    k = (ch, size)
    if k not in _em:
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((80, 80), ch, font=ImageFont.truetype(EMOJI, 109), embedded_color=True, anchor='mm')
        im = im.crop(im.getbbox()); _em[k] = im.resize((size, int(im.height * size / im.width)), Image.LANCZOS)
    return _em[k]

def hook_box(base, t):
    """native-style white text box hook, pops in at 0"""
    if t >= 2.45: return
    f = F(POPX, 70)
    lines = ["She didn't expect", "THIS"]
    d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    ws = [d0.textlength(l, font=f) for l in lines]
    em = emoji_img('\U0001F97A', 84)
    bw = int(max(ws[0], ws[1] + 20 + em.width) + 80); bh = 2 * 92 + 50
    box = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(box)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), 30, fill=(255, 255, 255, 250))
    d.text((bw / 2, 25 + 46), lines[0], font=f, fill=(15, 15, 15), anchor='mm')
    x2 = bw / 2 - (ws[1] + 20 + em.width) / 2
    d.text((x2, 25 + 92 + 46), lines[1], font=f, fill=(15, 15, 15), anchor='lm')
    box.alpha_composite(em, (int(x2 + ws[1] + 20), int(25 + 92 + 46 - em.height / 2)))
    a = 1 - eout((t - 2.2) / 0.25) if t > 2.2 else 1
    place(base, shadowed(box, 16, 120, (0, 10)), W / 2, 215, spring(t / 0.45), a)

# captions: (start, end, [(word, highlight)])
CAPS = [
    (0.06, 1.00, [('Maine', 0), ('nahi', 0), ('socha', 0), ('tha', 0)]),
    (1.00, 2.45, [('aap', 0), ('mere', 0), ('liye', 0), ('aisa', 1), ('karoge', 0)]),
    (7.50, 8.85, [('Wow!', 1)]),
    (8.94, 10.65, [('Yeh', 0), ('kitna', 0), ('sundar', 1), ('hai!', 0)]),
    (10.70, 12.20, [('Haan,', 0), ('wow,', 0)]),
    (12.20, 13.20, [('mera', 0), ('NAAM!', 1)]),
    (13.22, 15.50, [('Kitna', 0), ('achha', 0), ('customise', 1), ('kiya', 0), ('hai!', 0)]),
    (18.30, 19.80, [('Thank', 0), ('you!', 0)]),
]
def captions(base, t, y=1470):
    for s, e, ws in CAPS:
        if not (s <= t < e): continue
        f = F(POPX, 76); sp = 22
        d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
        lens = [d0.textlength(w, font=f) for w, _ in ws]
        tw = sum(lens) + sp * (len(ws) - 1)
        lines = [ws] if tw < 960 else [ws[:len(ws) // 2 + 1], ws[len(ws) // 2 + 1:]]
        LH = 100
        L = Image.new('RGBA', (W, LH * len(lines) + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        for li, ln in enumerate(lines):
            ll = [d0.textlength(w, font=f) for w, _ in ln]; x = W / 2 - (sum(ll) + sp * (len(ln) - 1)) / 2
            for (w, hl), lw in zip(ln, ll):
                d.text((x, 30 + LH * li + LH / 2), w, font=f, fill=YEL if hl else (255, 255, 255), anchor='lm',
                       stroke_width=5, stroke_fill=(0, 0, 0))
                x += lw + sp
        k = spring((t - s) / 0.35)
        place(base, shadowed(L, 10, 160, (0, 5)), W / 2, y, 0.85 + 0.15 * k)
        return

def serif_word(base, txt, size, cx, y, t, t0, glow=0.5):
    if t < t0: return
    f = F(IT, size)
    bb = f.getbbox(txt, anchor='mm'); pad = 70
    L = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(L).text((L.width / 2, L.height / 2), txt, font=f, fill=(255, 255, 255, 255), anchor='mm')
    a = L.getchannel('A')
    g = Image.new('RGBA', L.size, (255, 190, 110, 0)); g.putalpha(a.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * glow)))
    out = shadowed(L, 14, 130, (0, 6)); out.alpha_composite(g); out.alpha_composite(L)
    k = eout((t - t0) / 0.2)
    place(base, out, cx, y, 1.12 - 0.12 * k, k)

LG = LOGO.resize((620, int(LOGO.height * 620 / LOGO.width)), Image.LANCZOS)
def tracked(d, cx, cy, text, f, fill, tr):
    ws = [d.textlength(c, font=f) for c in text]; tw = sum(ws) + tr * f.size * (len(text) - 1)
    x = cx - tw / 2
    for c, w in zip(text, ws): d.text((x, cy), c, font=f, fill=fill, anchor='lm'); x += w + tr * f.size

def styled(b, t):
    """captions in the reference style (serif + glow hero word, gold script + block band, yellow box, glass card)"""
    if t < 2.45:                                   # hook
        R.serif_in(b, "She didn't expect", t, 0.0, 540, 250, size=80)
        R.glow_word(b, 'THIS', t, 0.35, 500, 400, size=190)
        R.emoji(b, '\U0001F97A', t, 0.6, 880, 390, size=130, rot=8)
        R.serif_in(b, 'Maine nahi socha tha', t, 0.06, 540, 1440, size=70)
        R.script_line(b, 'aap mere liye aisa karoge', t, 1.0, 540, 1550, size=70)
    elif 12.4 <= t < 14.4:                       # Wow
        R.highlight(b, 'wow!!', t, 12.5, 540, 1480, size=78)
    elif 14.4 <= t < 17.04:                      # haan, yeh kitna SUNDAR hai
        R.script_line(b, 'yeh kitna', t, 14.6, 540, 1390, size=96)
        R.block_band(b, 'SUNDAR', t, 15.38, 1540, size=170)
        R.script_line(b, 'hai!', t, 15.92, 740, 1690, size=90)
    elif 17.04 <= t < 19.7:                      # yeh surprise sach mein?
        R.serif_in(b, 'yeh', t, 17.04, 300, 1360, size=96)
        R.glow_word(b, 'SURPRISE', t, 17.22, 540, 1500, size=170)
        R.script_line(b, 'sach mein?!', t, 17.72, 640, 1650, size=96)
    elif 20.9 <= t < 24.4:                      # ab ise khol ke dekhti hoon, kaisa hai
        R.glass_pill(b, [('Ab ise khol ke', 21.08), ('dekhti hoon…', 21.8), ('kaisa hai?', 22.7)], t, 20.9, 540, 1480, size=64, width=760)
    elif 25.6 <= t < 28.9:                     # haan, wow… mera NAAM!
        R.highlight(b, 'haan, wow…', t, 25.7, 540, 1320, size=64, t_end=27.28)
        R.serif_in(b, 'mera', t, 27.28, 300, 330, size=100)
        R.glow_word(b, 'NAAM!', t, 27.33, 540, 480, size=210)
    elif 28.9 <= t < 32.26:                    # customise
        R.glass_pill(b, [('Kitna achha', 28.95), ('customise kiya hai!', 29.75)], t, 28.9, 540, 1500, size=68, width=860)
    elif 32.26 <= t < 34.26:                   # so pretty
        R.highlight(b, 'bahut pyaara hai!', t, 32.35, 540, 1480, size=70)
    elif 34.26 <= t < 37.1:                    # maine nahi socha tha...
        R.serif_in(b, 'Maine nahi socha tha', t, 34.26, 540, 1440, size=74)
        R.script_line(b, 'aap mere liye aisa karoge', t, 35.2, 540, 1560, size=74)
    elif 37.1 <= t < 38.2:
        R.highlight(b, 'wow!', t, 37.15, 540, 1480, size=78)
    elif 38.24 <= t < 40.7:                    # aur isme kya hai?
        R.serif_in(b, 'aur isme', t, 38.3, 540, 1400, size=86)
        R.glow_word(b, 'KYA HAI?', t, 39.0, 540, 1540, size=160)
    elif 41.9 <= t < 44.32:                    # oh, isme charger hai
        R.script_line(b, 'oh, isme', t, 41.95, 540, 1390, size=96)
        R.block_band(b, 'CHARGER', t, 42.9, 1540, size=160)
        R.script_line(b, 'hai!', t, 43.5, 740, 1690, size=90)
    elif 44.32 <= t < 46.98:                   # achha, yahan se attach karna hai
        R.glass_pill(b, [('Achha, yahan se', 44.4), ('attach karna hai', 45.4)], t, 44.32, 540, 1500, size=66, width=800)
    elif 46.98 <= t < 48.46:
        R.serif_in(b, 'bahut', t, 47.0, 330, 1370, size=96)
        R.glow_word(b, 'SUNDAR', t, 47.45, 540, 1510, size=180)
        R.script_line(b, 'hai!', t, 47.9, 740, 1650, size=90)
    elif 48.46 <= t < T_LAMP:                       # thank you
        R.script_line(b, 'Thank you!', t, 48.48, 540, 1480, size=130)
    elif t >= T_END:
        R.highlight(b, 'giftyglow.com', t, T_END + 0.4, 540, 820, size=58)
        R.script_line(b, 'Personalise yours', t, T_END + 0.6, 540, 960, size=0) if False else None

# ---------- video ----------
src = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', C + 'base.mov', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
def frames():
    while True:
        b = src.stdout.read(W * H * 3)
        if len(b) < W * H * 3: return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
FR = frames()

def zoom(arr, z, cx, cy):
    if z <= 1.001: return arr
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); w, h = W / z, H / z
    l = min(max(cx - w / 2, 0), W - w); tp = min(max(cy - h / 2, 0), H - h)
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=(l, tp, l + w, tp + h)), np.float32)

def grade(a):
    a = (a - 128) * 1.06 + 128
    a[..., 0] *= 1.03; a[..., 2] *= 0.97
    return a

def frame(t, raw):
    if t < T_LAMP:
        a = grade(raw.astype(np.float32))
        # punch-ins on the key moments
        if 0 <= t < 2.45: a = zoom(a, 1.0 + 0.06 * ease(t / 2.45), 540, 800)
        elif 25.6 <= t < 28.9:
            z = 1.0 + (0.18 * eout((t - 27.28) / 0.25) if t >= 27.28 else 0.03 * (t - 25.6) / 1.68)
            a = zoom(a, z, 640, 1000)
        elif 7.0 <= t < 11.5: a = zoom(a, 1.0 + 0.05 * (t - 7.0) / 4.5, 560, 1000)
        # flash into the lamp reveal
        if t > T_LAMP - 0.12: a = a * (1 - (t - (T_LAMP - 0.12)) / 0.12)
    elif t < T_END:                               # her actual lamp: dark -> click -> glowing
        u = (t - T_LAMP) / (T_END - T_LAMP)
        a = bloom(np.asarray(aligned('05519', 1560, lerp(560, 600, ease(u))), np.float32))
        L = level(t, ON)
        off = a * 0.045 + a.mean(2, keepdims=True) * 0.06
        a = off * (1 - min(L, 1)) + a * L
    else:                                         # end card on the warm Kamna shot
        u = (t - T_END) / (DUR - T_END)
        a = bloom(np.asarray(aligned('05520', 1640, lerp(470, 500, ease(u))), np.float32)) * 0.9
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert('RGBA')
    styled(img, t)
    if T_LAMP <= t < T_END + 0.3:
        al = 1 - eout((t - T_END) / 0.3) if t > T_END else 1
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        serif_word(lay, 'Her name.', 170, W / 2, 470, t, ON + 0.15)
        serif_word(lay, 'In light.', 170, W / 2, 680, t, ON + 0.75)
        if al < 1: lay.putalpha(lay.getchannel('A').point(lambda v: int(v * al)))
        img.alpha_composite(lay)
    if t >= T_END:
        k = eout((t - T_END - 0.1) / 0.5)
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        L.alpha_composite(LG, ((W - LG.width) // 2, 300))
        d.text((W / 2, 600), 'Personalise yours', font=F(IT, 104), fill=(255, 236, 205, 255), anchor='mm')
        L.putalpha(L.getchannel('A').point(lambda v: int(v * k)))
        img.alpha_composite(L, (0, int(30 * (1 - k))))
    if t > DUR - 0.35:
        img = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), img, max((DUR - t) / 0.35, 0))
    return img.convert('RGB')

SHIFT, OPEN = 7.5, 4.0
N = int((DUR - SHIFT) * FPS)
def frame_new(tn, raw):
    if tn >= OPEN: return frame(tn + SHIFT, raw)
    a = grade(raw.astype(np.float32))
    a = zoom(a, 1.0 + 0.04 * tn / OPEN, 540, 900)
    if tn < 0.2: a = a * (tn / 0.2)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
    if tn < 2.75:                                     # text hook over the door opening
        R.serif_in(img, "She didn't expect", tn, 0.15, 540, 260, size=82)
        R.glow_word(img, 'THIS', tn, 0.55, 500, 410, size=200)
        R.emoji(img, '\U0001F97A', tn, 0.85, 880, 400, size=135, rot=8)
    return img.convert('RGB')

if PREVIEW:
    for n in range(N):
        t = n / FPS; raw = next(FR)
        for pt in PREVIEW:
            if abs(t - pt) < 0.5 / FPS: frame_new(t, raw).resize((360, 640)).save(C + f'pv_{pt:05.2f}.png')
    sys.exit()

enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                        '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', C + 'car_video.mp4'],
                       stdin=subprocess.PIPE)
for n in range(N):
    try: raw = next(FR)
    except StopIteration: pass
    enc.stdin.write(frame_new(n / FPS, raw).tobytes())
enc.stdin.close(); enc.wait()
