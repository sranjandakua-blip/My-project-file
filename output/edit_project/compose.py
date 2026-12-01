import sys, os, subprocess, math, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = 34.0
NF = int(DUR * FPS)
PREVIEW = [float(x) for x in sys.argv[1:]]  # times for stills; empty => full render

F = S + "/fonts/"
def inter(size, wght=600):
    f = ImageFont.truetype(F + "Inter%5Bopsz,wght%5D.ttf", size); f.set_variation_by_axes([32, wght]); return f
def play(size, wght=600):
    f = ImageFont.truetype(F + "PlayfairDisplay-Italic%5Bwght%5D.ttf", size); f.set_variation_by_axes([wght]); return f
def anton(size):
    return ImageFont.truetype(F + "Anton-Regular.ttf", size)

RED = (229, 22, 43); BLUE = (36, 87, 230); WHITE = (255, 255, 255); IVORY = (241, 233, 223)

# ---------------- sprites ----------------
def text_sprite(text, font, fill, tracking=0, shadow=0.55, blur=10, pad=40, stroke=0, crop=False):
    # measure
    if tracking:
        widths = [font.getlength(c) for c in text]
        tw = int(sum(widths) + tracking * (len(text) - 1))
    else:
        tw = int(font.getlength(text))
    asc, desc = font.getmetrics()
    th = asc + desc
    img = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    def draw_into(im, col):
        d = ImageDraw.Draw(im)
        if tracking:
            x = pad
            for c, w in zip(text, widths):
                d.text((x, pad), c, font=font, fill=col); x += w + tracking
        else:
            d.text((pad, pad), text, font=font, fill=col, stroke_width=stroke, stroke_fill=col)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw_into(sh, (0, 0, 0, int(255 * shadow)))
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        sh = Image.fromarray(np.roll(np.array(sh), 5, axis=0))
        img = Image.alpha_composite(img, sh)
    fg = Image.new("RGBA", img.size, (0, 0, 0, 0)); draw_into(fg, fill + (255,))
    img = Image.alpha_composite(img, fg)
    a = np.array(img).astype(np.float32) / 255.0
    if crop:
        ink = np.array(fg)[..., 3] > 8
        ys, xs = np.where(ink)
        icy, icx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        dy = int(round(2 * icy - (a.shape[0] - 1))); dx = int(round(2 * icx - (a.shape[1] - 1)))
        a = np.pad(a, ((max(0, -dy), max(0, dy)), (max(0, -dx), max(0, dx)), (0, 0)))
    return a

def fit_font(maker, text, maxw, start):
    s = start
    while s > 20:
        f = maker(s)
        if f.getlength(text) <= maxw: return f
        s -= 4
    return maker(s)

def box_sprite(w, h, color, r=12, pad=40):
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 4, pad + w, pad + h + 4), r, fill=(0, 0, 0, 110))
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    img = Image.alpha_composite(img, sh)
    fg = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(fg).rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=color + (255,))
    img = Image.alpha_composite(img, fg)
    return np.array(img).astype(np.float32) / 255.0

def line_sprite(w, h, color):
    a = np.zeros((h, w, 4), np.float32); a[..., :3] = np.array(color) / 255.0; a[..., 3] = 1; return a

# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_out_back(x, s=1.7):
    x = clamp(x); x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)

# ---------------- elements ----------------
# element: dict(sp, cx, cy, t0, t1, anim, behind, layer, out)
ELS = []
def add(sp, cx, cy, t0, t1, anim="pop", behind=False, layer=1, out=None, scale=1.0, drift=0.0):
    ELS.append(dict(sp=sp, cx=cx, cy=cy, t0=t0, t1=t1, anim=anim, behind=behind, layer=layer, out=out, scale=scale, drift=drift))

CAP_Y = 1250
CAPF = inter(60, 620)

def caption(words, t_end, cy=CAP_Y, font=CAPF, highlight=True):
    """words: list of (text, t). Progressive reveal + blue box on active word."""
    space = font.getlength(" ")
    widths = [font.getlength(w) for w, _ in words]
    total = sum(widths) + space * (len(words) - 1)
    x = W / 2 - total / 2
    asc, desc = font.getmetrics()
    for i, ((w, t), ww) in enumerate(zip(words, widths)):
        cx = x + ww / 2
        nt = words[i + 1][1] if i + 1 < len(words) else t_end
        if highlight:
            bw, bh = int(ww + 26), int(asc + desc * 0.55 + 14)
            add(box_sprite(bw, bh, BLUE), cx, cy + 2, t, nt, anim="box", layer=0)
        add(text_sprite(w, font, WHITE, shadow=0.6, blur=8), cx, cy, t, t_end, anim="word", layer=1)
        x += ww + space

def small(text, cy, t0, t1, size=50, wght=600, anim="rise", color=WHITE, layer=2, cx=W / 2):
    add(text_sprite(text, inter(size, wght), color, shadow=0.6, blur=8), cx, cy, t0, t1, anim=anim, layer=layer)

# ---- Timeline (output seconds) ----
# A: out = src - 2.95
caption([("I", 0.0), ("have", 0.30), ("realized", 0.63), ("something", 1.05)], 1.49)
caption([("about", 1.49), ("myself", 2.05)], 2.71)
caption([("on", 2.71), ("social", 3.47), ("media.", 3.81)], 4.81)
caption([("The", 4.81), ("better", 5.05)], 5.51)
caption([("everyone", 5.51), ("else's", 6.09)], 6.93)
caption([("life", 6.93), ("looks,", 7.05)], 8.01)
caption([("the", 8.01)], 8.57)
f = fit_font(anton, "WORSE", 940, 400)
add(text_sprite("WORSE", f, RED, shadow=0.7, blur=18), W / 2, 470, 8.23, 10.2, anim="slam", behind=True, layer=0, drift=0.03)
caption([("mine", 8.57), ("sometimes", 8.99), ("feels.", 9.53)], 10.2)
# B: out = src - 10.55
caption([("Every", 10.26), ("day", 10.61)], 10.89)
caption([("I", 10.89), ("see", 11.11), ("someone", 11.49)], 11.93)
caption([("my", 11.93), ("age", 12.25)], 12.95)
# B-cam 12.95 - 15.6
small("becoming a", 1120, 13.09, 14.33, size=52)
f = fit_font(anton, "MILLIONAIRE", 960, 230)
add(text_sprite("MILLIONAIRE", f, RED, shadow=0.7, blur=16), W / 2, 1265, 13.53, 14.33, anim="slam", layer=2, drift=0.04)
small("building a", 1120, 14.33, 15.6, size=52)
f = fit_font(anton, "HUGE COMPANY", 960, 210)
add(text_sprite("HUGE COMPANY", f, WHITE, shadow=0.7, blur=16), W / 2, 1265, 14.81, 15.6, anim="slam", layer=2, drift=0.04)
# C: out = src - 138.25
small("We are", 1130, 15.6, 17.10, size=52)
add(text_sprite("comparing", play(170, 700), RED, shadow=0.65, blur=14), W / 2, 1270, 16.16, 17.10, anim="slam", layer=2, drift=0.03)
small("our", 1420, 16.76, 17.10, size=46, wght=500)
# Chapter card 17.10 - 20.55
CARD0, CARD1 = 17.10, 20.55
add(text_sprite("OUR CHAPTER", inter(38, 600), (200, 188, 178), tracking=12, shadow=0, crop=True), W / 2, 420, 17.10, CARD1, anim="rise", layer=2)
add(text_sprite("3", play(470, 600), IVORY, shadow=0.5, blur=20, crop=True), W / 2, 690, 17.38, CARD1, anim="slam", layer=2, drift=0.02)
add(text_sprite("to", play(64, 500), (200, 188, 178), shadow=0, crop=True), W / 2, 940, 17.80, CARD1, anim="rise", layer=2)
add(line_sprite(150, 3, RED), W / 2, 990, 17.80, CARD1, anim="wipe", layer=2)
add(text_sprite("SOMEONE ELSE'S CHAPTER", inter(38, 600), (200, 188, 178), tracking=12, shadow=0, crop=True), W / 2, 1090, 18.10, CARD1, anim="rise", layer=2)
add(text_sprite("20", play(470, 700), RED, shadow=0.5, blur=20, crop=True), W / 2, 1340, 19.34, CARD1, anim="slam", layer=2, drift=0.02)
# D: out = src - 192.30
caption([("So", 20.70), ("maybe", 20.86)], 21.06)
caption([("I", 21.06), ("am", 21.62), ("not", 21.68)], 21.90)
caption([("where", 21.90), ("I", 22.44), ("want", 22.84)], 23.12)
caption([("to", 23.12), ("be", 23.30), ("yet", 23.46)], 23.88)
caption([("but", 23.88), ("I", 24.44), ("am", 25.16)], 25.60)
caption([("definitely", 25.60)], 26.16)
small("not where I", 1120, 26.16, 28.10, size=54)
f = fit_font(anton, "USED TO BE", 900, 250)
add(text_sprite("USED TO BE", f, RED, shadow=0.7, blur=16), W / 2, 1270, 27.34, 28.10, anim="slam", layer=2, drift=0.04)
caption([("and", 28.10), ("honestly", 28.80)], 29.42)
caption([("that's...", 29.42)], 30.76)
# End card
add(text_sprite("WORTH", inter(96, 800), WHITE, tracking=4, shadow=0.6, blur=12), W / 2, 870, 30.76, DUR, anim="rise", layer=3)
f = fit_font(anton, "REMEMBERING", 940, 240)
add(text_sprite("REMEMBERING", f, RED, shadow=0.7, blur=18), W / 2, 1010, 31.18, DUR, anim="slam", layer=3, drift=0.025)

ELS.sort(key=lambda e: e["layer"])

# ---------------- footage map ----------------
SEGS = [("sA", 0.0, 10.2), ("sB", 10.2, 12.95), ("sBC", 12.95, 15.6), ("sC", 15.6, 20.55), ("sD", 20.55, 32.3)]
# shots: (t0, t1, z0, z1, face_y_target)
SHOTS = [
    (0.0, 4.81, 1.42, 1.55, 0.36),
    (4.81, 8.23, 1.78, 1.84, 0.36),
    (8.23, 10.2, 1.42, 1.48, 0.43),
    (10.2, 12.95, 1.62, 1.70, 0.37),
    (12.95, 15.6, 1.04, 1.16, None),
    (15.6, 17.10, 1.80, 1.86, 0.36),
    (17.10, 20.55, 1.5, 1.5, 0.36),
    (20.55, 23.88, 1.45, 1.56, 0.37),
    (23.88, 28.10, 1.82, 1.88, 0.36),
    (28.10, 34.0, 1.48, 1.75, 0.38),
]

class Reader:
    def __init__(self, name):
        self.cap = cv2.VideoCapture(S + f"/work/{name}.mp4"); self.idx = -1; self.frame = None
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
    def get(self, i):
        i = min(i, self.n - 1)
        while self.idx < i:
            ok, fr = self.cap.read()
            if not ok: break
            self.frame = fr; self.idx += 1
        return self.frame

# face tracks (computed once per segment, cached)
def face_track(name):
    cache = S + f"/work/{name}_face.npy"
    if os.path.exists(cache): return np.load(cache)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(S + f"/work/{name}.mp4"); pts = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        sm = cv2.cvtColor(cv2.resize(fr, (270, 480)), cv2.COLOR_BGR2GRAY)
        fs = casc.detectMultiScale(sm, 1.1, 5, minSize=(30, 30))
        if len(fs):
            x, y, w, h = max(fs, key=lambda r: r[2] * r[3]); pts.append((x + w / 2, y + h / 2, w))
        else: pts.append((np.nan, np.nan, np.nan))
    a = np.array(pts, np.float64) * 4
    for k in range(3):
        col = a[:, k]; good = ~np.isnan(col)
        col[~good] = np.interp(np.flatnonzero(~good), np.flatnonzero(good), col[good]) if good.any() else 540
    # robust smoothing: median then gaussian
    from scipy.ndimage import median_filter, gaussian_filter1d
    for k in range(3):
        a[:, k] = gaussian_filter1d(median_filter(a[:, k], 9, mode="nearest"), 12, mode="nearest")
    np.save(cache, a); return a

READERS = {n: Reader(n) for n, _, _ in SEGS}
TRACKS = {n: face_track(n) for n, _, _ in SEGS if n != "sBC"}

# ---------------- grade ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.42) / (H * 0.62)) ** 2)
vign = 1 - 0.55 * np.clip(r, 0, 1.4) ** 2.4 / 1.4 ** 2.4 * 1.4
vign = np.clip(vign, 0.25, 1)
top = 0.45 + 0.55 * np.clip(yy / 360, 0, 1) ** 0.8
bot = 1 - 0.88 * (np.clip((yy - 1080) / (H - 1080), 0, 1) ** 1.3)
MULT = (vign * top * bot)[..., None].astype(np.float32)

x = np.linspace(0, 1, 256)
s_curve = x + 0.55 * (x * x * (3 - 2 * x) - x)
LUT = np.stack([
    np.clip(0.015 + 0.97 * (s_curve ** 1.02) * 1.0, 0, 1),   # B (shadows slightly lifted -> cool)
    np.clip(0.008 + 0.985 * s_curve, 0, 1),                    # G
    np.clip(0.0 + 1.02 * s_curve ** 0.98, 0, 1),               # R warm highlights
], 0)
LUT8 = [(l * 255).astype(np.uint8) for l in LUT]

def grade(bgr, bw=False):
    b, g, rr = cv2.split(bgr)
    out = cv2.merge([cv2.LUT(b, LUT8[0]), cv2.LUT(g, LUT8[1]), cv2.LUT(rr, LUT8[2])]).astype(np.float32) / 255
    gray = out.mean(axis=2, keepdims=True)
    if bw:
        gg = np.clip((gray - 0.5) * 1.25 + 0.47, 0, 1)
        out = np.concatenate([gg * 1.0, gg * 0.99, gg * 0.97], 2)
    else:
        out = gray + (out - gray) * 0.86
    return np.clip(out * MULT, 0, 1)

def shot_at(t):
    for s in SHOTS:
        if s[0] <= t < s[1]: return s
    return SHOTS[-1]

def framed(t):
    for name, s0, s1 in SEGS:
        if s0 <= t < s1 or name == "sD": break
    li = int(round((t - s0) * FPS))
    fr = READERS[name].get(li)
    sh = shot_at(t)
    p = ease_out_cubic((t - sh[0]) / max(0.01, sh[1] - sh[0])) if sh[1] - sh[0] < 6 else smooth((t - sh[0]) / (sh[1] - sh[0]))
    z = sh[2] + (sh[3] - sh[2]) * p
    cw, ch = W / z, H / z
    if name == "sBC":
        cx, cy0 = W * 0.54, 0.0 + (H - ch) * 0.25
    else:
        tr = TRACKS[name][min(li, len(TRACKS[name]) - 1)]
        cx = tr[0]; cy0 = tr[1] - sh[4] * ch
    x0 = clamp(cx - cw / 2, 0, W - cw); y0 = clamp(cy0, 0, H - ch)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    img = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    # mild sharpen to counter upscale
    blur = cv2.GaussianBlur(img, (0, 0), 1.6)
    img = cv2.addWeighted(img, 1.45, blur, -0.45, 0)
    return grade(img, bw=(name == "sBC"))

# card background
def make_card():
    g = np.zeros((H, W, 3), np.float32)
    g[:] = np.array([12, 9, 11])[::-1] / 255  # BGR
    rr = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.47) / (H * 0.45)) ** 2)
    glow = np.clip(1 - rr, 0, 1) ** 1.8
    col = np.array([32, 18, 78], np.float32) / 255  # BGR maroon
    return g + glow[..., None] * col
CARD = make_card()

# ---------------- segmentation ----------------
SEG = None
def person_mask(rgb01_bgr):
    global SEG
    from ai_edge_litert.interpreter import Interpreter
    if SEG is None:
        SEG = Interpreter(model_path=S + "/models/selfie_multiclass.tflite"); SEG.allocate_tensors()
    rgb = cv2.cvtColor(np.clip(rgb01_bgr, 0, 1).astype(np.float32), cv2.COLOR_BGR2RGB)
    inp = cv2.resize(rgb, (256, 256), interpolation=cv2.INTER_AREA)[None]
    SEG.set_tensor(SEG.get_input_details()[0]["index"], inp); SEG.invoke()
    o = SEG.get_tensor(SEG.get_output_details()[0]["index"])[0]
    if o.min() < 0 or o.max() > 1.001:
        o = np.exp(o - o.max(-1, keepdims=True)); o /= o.sum(-1, keepdims=True)
    bg = o[..., 0]
    m = 1 - cv2.resize(bg, (W, H), interpolation=cv2.INTER_LINEAR)
    m = np.clip((m - 0.35) / 0.4, 0, 1)
    m = cv2.GaussianBlur(m, (0, 0), 2.2)
    return m[..., None].astype(np.float32)

# ---------------- compositing ----------------
def blit(dst, sp, cx, cy, alpha, scale=1.0, dy=0.0, xclip=None):
    if alpha <= 0.002: return
    if abs(scale - 1) > 0.002:
        sp = cv2.resize(sp, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR if scale < 1.6 else cv2.INTER_CUBIC)
    h, w = sp.shape[:2]
    x0 = int(round(cx - w / 2)); y0 = int(round(cy + dy - h / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0: return
    s = sp[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    a = s[..., 3:4] * alpha
    if xclip is not None:
        cols = np.arange(dx0, dx1)[None, :, None]
        a = a * (cols <= xclip)
    col = s[..., 2::-1]  # RGBA -> BGR
    reg = dst[dy0:dy1, dx0:dx1]
    reg *= (1 - a); reg += col * a

def draw_el(dst, e, t):
    dt = t - e["t0"]
    if dt < 0 or t >= e["t1"]: return
    an = e["anim"]; alpha, scale, dy, xclip = 1.0, 1.0, 0.0, None
    if an == "word":
        p = ease_out_cubic(dt / 0.14); alpha = clamp(dt / 0.08); dy = 14 * (1 - p)
    elif an == "box":
        p = ease_out_back(dt / 0.16, 2.2); scale = 0.82 + 0.18 * p; alpha = clamp(dt / 0.05)
    elif an == "slam":
        p = ease_out_cubic(dt / 0.22); scale = 1.38 - 0.38 * p; alpha = clamp(dt / 0.07)
        scale *= 1 + e["drift"] * dt  # slow continuous push
    elif an == "rise":
        p = ease_out_cubic(dt / 0.35); dy = 36 * (1 - p); alpha = p
    elif an == "wipe":
        p = ease_out_cubic(dt / 0.4); w = e["sp"].shape[1]; xclip = e["cx"] - w / 2 + w * p
    blit(dst, e["sp"], e["cx"], e["cy"], alpha, scale, dy, xclip)

def render(n):
    t = n / FPS
    if CARD0 <= t < CARD1:
        frame = CARD.copy()
        # dissolve in from speaker over 5 frames
        if t < CARD0 + 5 / FPS:
            k = (t - CARD0) / (5 / FPS); frame = framed(t) * (1 - k) + frame * k
    else:
        frame = framed(t)
    # whip-in punch for B-cam
    if 12.95 <= t < 13.15:
        k = 1 - ease_out_cubic((t - 12.95) / 0.2)
        frame = cv2.warpAffine(frame, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.12 * k), (W, H), borderMode=cv2.BORDER_REFLECT)
        frame = np.clip(frame + 0.25 * k, 0, 1)
    # end fade
    if t >= 30.9:
        frame *= 1 - smooth((t - 30.9) / 1.3)
    # opening fade-in (3 frames)
    if t < 0.1: frame *= t / 0.1
    behind = [e for e in ELS if e["behind"] and e["t0"] <= t < e["t1"]]
    if behind:
        orig = frame.copy(); m = person_mask(orig)
        for e in behind: draw_el(frame, e, t)
        frame = frame * (1 - m) + orig * m
    for e in ELS:
        if not e["behind"]: draw_el(frame, e, t)
    return frame

if PREVIEW:
    for tt in PREVIEW:
        # advance readers sequentially is required; re-open per preview
        for k in READERS: READERS[k] = Reader(k)
        fr = render(int(round(tt * FPS)))
        cv2.imwrite(S + f"/frames/pv_{tt:05.2f}.jpg", (np.clip(fr, 0, 1) * 255).astype(np.uint8))
    sys.exit()

out = S + "/work/video_noaudio.mp4"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-vf", "noise=alls=5:allf=t", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for n in range(NF):
    fr = render(n)
    p.stdin.write((np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    if n % 60 == 0: print("frame", n, flush=True)
p.stdin.close(); p.wait()
print("done")
