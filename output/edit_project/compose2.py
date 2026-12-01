"""v2 — original design system, fast pace.
Fonts: Archivo (wide 125, heavy) + Instrument Serif Italic. Palette: ivory / champagne gold / ink.
"""
import sys, os, subprocess, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import median_filter, gaussian_filter1d

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WK = S + "/work/"
W, H, FPS = 1080, 1920, 30
CUTS = json.load(open(WK + "cuts.json"))
SPEED = CUTS["speed"]; SEGSRC = CUTS["segsrc"]
IV = []; acc = 0.0
for seg, a, b in CUTS["intervals"]:
    d = (b - a) / SPEED; IV.append((seg, a, b, acc, acc + d)); acc += d
T_SPEECH = acc
DUR = round(T_SPEECH + 1.15, 3)
NF = int(DUR * FPS)
PREVIEW = [float(x) for x in sys.argv[1:]]

IVORY = (243, 237, 226); GOLD = (233, 185, 73); INK = (10, 9, 8)
F = S + "/fonts/"
def arch(size, wght=800, wdth=125):
    f = ImageFont.truetype(F + "Archivo%5Bwdth,wght%5D.ttf", size); f.set_variation_by_axes([wght, wdth]); return f
def serif(size):
    return ImageFont.truetype(F + "InstrumentSerif-Italic.ttf", size)

# ---------------- sprites ----------------
def text_sprite(text, font, fill, tracking=0, shadow=0.5, blur=10, pad=44, center_ink=False, parts=None):
    """parts: optional list of (substring, color) to colour runs (no tracking)."""
    chars = list(text)
    widths = [font.getlength(c) for c in chars] if tracking else None
    tw = int(sum(widths) + tracking * (len(chars) - 1)) if tracking else int(font.getlength(text))
    asc, desc = font.getmetrics()
    img = Image.new("RGBA", (tw + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    def draw_into(im, col):
        d = ImageDraw.Draw(im)
        if tracking:
            x = pad
            for c, w in zip(chars, widths):
                d.text((x, pad), c, font=font, fill=col); x += w + tracking
        elif parts and col is None:
            x = pad
            for sub, cc in parts:
                d.text((x, pad), sub, font=font, fill=cc + (255,)); x += font.getlength(sub)
        else:
            d.text((pad, pad), text, font=font, fill=col)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); draw_into(sh, (0, 0, 0, int(255 * shadow)))
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        sh = Image.fromarray(np.roll(np.array(sh), 4, axis=0)); img = Image.alpha_composite(img, sh)
    fg = Image.new("RGBA", img.size, (0, 0, 0, 0)); draw_into(fg, None if parts else fill + (255,))
    img = Image.alpha_composite(img, fg)
    a = np.array(img).astype(np.float32) / 255.0
    if center_ink:
        ys, xs = np.where(np.array(fg)[..., 3] > 8)
        icy, icx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        dy = int(round(2 * icy - (a.shape[0] - 1))); dx = int(round(2 * icx - (a.shape[1] - 1)))
        a = np.pad(a, ((max(0, -dy), max(0, dy)), (max(0, -dx), max(0, dx)), (0, 0)))
    return a

def rect_sprite(w, h, color, alpha=1.0):
    a = np.zeros((h, w, 4), np.float32); a[..., :3] = np.array(color) / 255.0; a[..., 3] = alpha; return a

def fit(maker, text, maxw, start, step=4):
    s = start
    while s > 20:
        f = maker(s)
        if f.getlength(text) <= maxw: return f
        s -= step
    return maker(s)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eoc(x): x = clamp(x); return 1 - (1 - x) ** 3
def eoq(x): x = clamp(x); return 1 - (1 - x) ** 5
def smooth(x): x = clamp(x); return x * x * (3 - 2 * x)

# ---------------- words (out timeline, from re-transcription of the cut) ----------------
WORDS = []
for s in json.load(open(WK + "words2.json")):
    for a, b, w in s["w"]: WORDS.append((w.strip(), a, b))
def wt(text, after=0.0):
    for w, a, b in WORDS:
        if a >= after - 1e-6 and w.lower().strip(".,!?") == text.lower(): return a
    raise KeyError(text)

ELS = []
def add(sp, cx, cy, t0, t1, anim="pop", layer=1, anchor="c", fade_out=0.0, extra=None):
    ELS.append(dict(sp=sp, cx=cx, cy=cy, t0=t0, t1=t1, anim=anim, layer=layer, anchor=anchor, fade_out=fade_out, extra=extra or {}))

CAP_Y = 1290
CAPF = arch(58, 800, 125)
CAP_TRACK = 1

def caption(words, t_end, cy=CAP_Y, font=CAPF):
    """All words of the group appear together; the spoken word turns gold with a scale bump."""
    words = [(w.upper(), t) for w, t in words]
    space = font.getlength(" ") * 0.9
    widths = [font.getlength(w) for w, _ in words]
    lines = [[0]]; lw = widths[0]
    for i in range(1, len(words)):
        if lw + space + widths[i] > 900: lines.append([i]); lw = widths[i]
        else: lines[-1].append(i); lw += space + widths[i]
    lh = font.getmetrics()[0] * 1.08
    g0 = words[0][1]
    for li, idxs in enumerate(lines):
        total = sum(widths[i] for i in idxs) + space * (len(idxs) - 1)
        x = W / 2 - total / 2
        y = cy + (li - (len(lines) - 1) / 2) * lh
        for i in idxs:
            w, t = words[i]; cx = x + widths[i] / 2
            nt = words[i + 1][1] if i + 1 < len(words) else t_end
            spI = text_sprite(w, font, IVORY, shadow=0.55, blur=9)
            spG = text_sprite(w, font, GOLD, shadow=0.55, blur=9)
            add(spI, cx, y, g0, t_end, anim="capword", layer=1, extra=dict(gold=spG, ta=t, tb=nt, g0=g0))
            x += widths[i] + space

def label(text, cx, cy, t0, t1, color=GOLD, size=30, anchor="c", layer=4, track=7):
    add(text_sprite(text, arch(size, 700, 125), color, tracking=track, shadow=0.45, blur=6), cx, cy, t0, t1, anim="label", layer=layer, anchor=anchor)

def hero_serif(text, cy, t0, t1, size=250, color=IVORY, gold_tail=None, layer=2):
    f = fit(serif, text, 960, size)
    parts = [(text, color)] if not gold_tail else [(text[:-len(gold_tail)], color), (gold_tail, GOLD)]
    add(text_sprite(text, f, color, shadow=0.6, blur=16, parts=parts, center_ink=True), W / 2, cy, t0, t1, anim="hero", layer=layer)

# ---------------- TIMELINE ----------------
SEC = [IV[0][3], IV[4][3], IV[5][3], IV[6][3]]  # section starts
T_END = wt("worth", 25)

# 01
caption([("I", 0.0), ("have", wt("have")), ("realized", wt("realized"))], wt("something"))
caption([("something", wt("something"))], wt("about"))
caption([("about", wt("about")), ("myself", wt("myself"))], wt("on"))
caption([("on", wt("on")), ("social", wt("social")), ("media.", wt("media"))], wt("the"))
caption([("The", wt("the")), ("better", wt("better"))], wt("everyone"))
caption([("everyone", wt("everyone")), ("else's", wt("else's"))], wt("life"))
caption([("life", wt("life")), ("looks,", wt("looks"))], wt("the", 6.0))
caption([("the", wt("the", 6.0))], wt("worse"))
hero_serif("worse.", 1170, wt("worse"), SEC[1], size=300, gold_tail=".")
caption([("mine", wt("mine")), ("sometimes", wt("sometimes")), ("feels.", wt("feels"))], SEC[1], cy=1420, font=arch(48, 800, 125))
# 02
caption([("Every", wt("every")), ("day", wt("day"))], wt("I", 9.0))
caption([("I", wt("I", 9.0)), ("see", wt("see")), ("someone", wt("someone"))], wt("my", 9.9))
caption([("my", wt("my", 9.9)), ("age,", wt("age"))], wt("becoming"))
caption([("becoming", wt("becoming")), ("a", wt("a", 11.2))], wt("millionaire"))
T_MIL, T_BLD, T_HUGE = wt("millionaire"), wt("building"), wt("huge")
FLASHES = [(T_MIL, T_BLD), (T_BLD, SEC[2])]
label("BECOMING A", W / 2, 840, T_MIL, T_BLD, color=IVORY, size=32)
f = fit(lambda s: arch(s, 900, 125), "MILLIONAIRE", 960, 160)
add(text_sprite("MILLIONAIRE", f, GOLD, shadow=0.5, blur=14, center_ink=True), W / 2, 960, T_MIL, T_BLD, anim="track", layer=3)
label("BUILDING A", W / 2, 760, T_BLD, SEC[2], color=IVORY, size=32)
f = fit(lambda s: arch(s, 900, 125), "COMPANY", 960, 200)
add(text_sprite("HUGE", f, IVORY, shadow=0.5, blur=14, center_ink=True), W / 2, 900, T_HUGE, SEC[2], anim="slide_up", layer=3)
add(text_sprite("COMPANY", f, GOLD, shadow=0.5, blur=14, center_ink=True), W / 2, 1085, wt("company"), SEC[2], anim="slide_up", layer=3)
# 03
T_CH3 = wt("chapter", 14.0); T_TO = wt("to", 15.0); T_SOME = wt("someone", 15.2); T_20 = wt("20")
label("WE ARE", W / 2, 1150, wt("we"), T_CH3, color=GOLD, size=30)
hero_serif("comparing", 1290, wt("comparing"), T_CH3, size=230)
CARD = (T_CH3, SEC[3])
label("YOUR CHAPTER", 110, 600, T_CH3, SEC[3], color=GOLD, size=30, anchor="l")
add(text_sprite("03", arch(430, 900, 125), IVORY, shadow=0.5, blur=18, center_ink=True), 110, 800, wt("3"), SEC[3], anim="slide_right", layer=3, anchor="l")
add(rect_sprite(860, 3, GOLD), 110, 1040, T_TO, SEC[3], anim="wipe", layer=3, anchor="l")
add(text_sprite("to", serif(86), IVORY, shadow=0.0, center_ink=True), W / 2, 1040, T_TO, SEC[3], anim="label", layer=4, extra=dict(knock=True))
label("THEIR CHAPTER", 970, 1180, T_SOME, SEC[3], color=GOLD, size=30, anchor="r")
add(text_sprite("20", arch(430, 900, 125), GOLD, shadow=0.5, blur=18, center_ink=True), 970, 1385, T_20, SEC[3], anim="slide_left", layer=3, anchor="r")
# 04
caption([("So", wt("so")), ("maybe", wt("maybe"))], wt("I'm"))
caption([("I'm", wt("I'm")), ("not", wt("not", 18.5))], wt("where", 18.9))
caption([("where", wt("where", 18.9)), ("I", wt("I", 19.3)), ("want", wt("want"))], wt("to", 20.0))
caption([("to", wt("to", 20.0)), ("be", wt("be", 20.2)), ("yet,", wt("yet"))], wt("but"))
caption([("but", wt("but")), ("I", wt("I", 21.0)), ("am", wt("am"))], wt("definitely"))
caption([("definitely", wt("definitely"))], wt("not", 22.3))
T_USED = wt("used")
label("NOT WHERE I", W / 2, 1150, wt("not", 22.3), wt("and"), color=GOLD, size=32)
hero_serif("used to be.", 1290, T_USED, wt("and"), size=210, gold_tail=".")
caption([("And", wt("and")), ("honestly,", wt("honestly"))], wt("that's"))
caption([("that's", wt("that's"))], T_END)
# end
hero_serif("worth", 860, T_END, DUR, size=230)
hero_serif("remembering.", 1060, wt("remembering"), DUR, size=200, gold_tail=".")
add(rect_sprite(140, 3, GOLD), W / 2, 1220, wt("remembering") + 0.25, DUR, anim="wipe_c", layer=3)

# section labels (top)
SECT = [("01", "THE FEED", SEC[0], SEC[1]), ("02", "THE GAP", SEC[1], SEC[2]), ("03", "THE MATH", SEC[2], CARD[0]), ("04", "THE PROOF", SEC[3], T_END)]
for n, name, a, b in SECT:
    label(f"{n}  /  {name}", W / 2, 168, a, b, color=IVORY, size=24, track=8, layer=5)

ELS.sort(key=lambda e: e["layer"])

# ---------------- footage ----------------
class Reader:
    def __init__(self, name):
        self.cap = cv2.VideoCapture(WK + f"{name}.mp4"); self.idx = -1; self.frame = None
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
    def get(self, i):
        i = max(0, min(i, self.n - 1))
        while self.idx < i:
            ok, fr = self.cap.read()
            if not ok: break
            self.frame = fr; self.idx += 1
        return self.frame

def face_track(name):
    cache = WK + f"{name}_face.npy"
    if os.path.exists(cache): return np.load(cache)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(WK + f"{name}.mp4"); pts = []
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
        col[~good] = np.interp(np.flatnonzero(~good), np.flatnonzero(good), col[good])
        a[:, k] = gaussian_filter1d(median_filter(col, 9, mode="nearest"), 12, mode="nearest")
    np.save(cache, a); return a

NAMES = sorted(set(s for s, *_ in IV))
READERS = {n: Reader(n) for n in NAMES}
TRACKS = {n: face_track(n) for n in NAMES}

def out2src(t):
    for seg, a, b, o0, o1 in IV:
        if t < o1: return seg, a + (max(t, o0) - o0) * SPEED
    seg, a, b, o0, o1 = IV[-1]
    return seg, b + (t - o1) * 0.35 * SPEED  # gentle slow drift after speech for end card

# shots: cut on every interval boundary + emphasis words; zoom levels cycle for a punchy rhythm
cut_times = sorted(set([round(o0, 3) for *_, o0, o1 in IV] + [round(wt(w, a), 3) for w, a in [
    ("about", 0), ("on", 0), ("everyone", 0), ("life", 5), ("worse", 0), ("someone", 9), ("becoming", 0),
    ("comparing", 0), ("not", 18.5), ("to", 20.0), ("but", 0), ("definitely", 0), ("used", 0), ("that's", 0), ("worth", 25)]]))
cut_times = [c for i, c in enumerate(cut_times) if i == 0 or c - cut_times[i - 1] > 0.35]
CYCLE = [(1.40, 0), (1.72, -26), (1.50, 22), (1.95, 0), (1.42, -18), (1.80, 24)]
SHOTS = []
for i, c in enumerate(cut_times):
    z, dx = CYCLE[i % len(CYCLE)]
    nxt = cut_times[i + 1] if i + 1 < len(cut_times) else DUR
    SHOTS.append((c, nxt, z, dx))
# overrides: hero-word shots slightly wider so face + big type breathe
def shot_at(t):
    for s in SHOTS:
        if s[0] <= t < s[1]: return s
    return SHOTS[-1]

# ---------------- grade ----------------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.40) / (H * 0.62)) ** 2)
vign = np.clip(1 - 0.38 * np.clip(r, 0, 1.5) ** 2.2, 0.3, 1)
bot = 1 - 0.55 * (np.clip((yy - 1150) / (H - 1150), 0, 1) ** 1.4)
top = 0.62 + 0.38 * np.clip(yy / 300, 0, 1)
MULT = (vign * bot * top)[..., None].astype(np.float32)
x = np.linspace(0, 1, 256)
film = x + 0.45 * (x * x * (3 - 2 * x) - x)
LUT8 = [(np.clip(v, 0, 1) * 255).astype(np.uint8) for v in (
    0.035 + 0.94 * film,                 # B: lifted, slightly cool blacks
    0.02 + 0.975 * film,                 # G
    0.01 + 1.0 * film ** 0.97)]          # R: warm mids

def grade(bgr):
    b, g, rr = cv2.split(bgr)
    out = cv2.merge([cv2.LUT(b, LUT8[0]), cv2.LUT(g, LUT8[1]), cv2.LUT(rr, LUT8[2])]).astype(np.float32) / 255
    gray = out.mean(axis=2, keepdims=True)
    out = gray + (out - gray) * 0.9
    return np.clip(out * MULT, 0, 1)

def framed(t):
    seg, s = out2src(t)
    li = int(round((s - SEGSRC[seg]) * FPS))
    fr = READERS[seg].get(li)
    sh = shot_at(t)
    p = (t - sh[0]) / max(0.01, sh[1] - sh[0])
    z = sh[2] * (1 + 0.03 * p)                       # slow push within shot
    z *= 1 + 0.045 * (1 - eoq((t - sh[0]) / 0.16))   # snap-in on every cut
    if t < 0.22: z *= 1 + 0.28 * (1 - eoq(t / 0.22))  # opening punch
    cw, ch = W / z, H / z
    tr = TRACKS[seg][min(li, len(TRACKS[seg]) - 1)]
    cx = tr[0] + sh[3] / z * 1.0
    cy0 = tr[1] - 0.37 * ch
    x0 = clamp(cx - cw / 2, 0, W - cw); y0 = clamp(cy0, 0, H - ch)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    img = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    blur = cv2.GaussianBlur(img, (0, 0), 1.6)
    img = cv2.addWeighted(img, 1.4, blur, -0.4, 0)
    return grade(img)

def soft_blur(f, k=0.12):
    sm = cv2.resize(f, (int(W * k), int(H * k)), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), 2.0)
    return cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR)

def whip(f, k):
    """motion-blur smear + scale for section transitions (k: 1 -> 0)."""
    if k <= 0.01: return f
    n = int(3 + 60 * k) | 1
    kern = np.zeros((n, 1), np.float32); kern[:, 0] = 1 / n
    f = cv2.filter2D(f, -1, kern)
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.10 * k)
    return cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT)

# ---------------- compositing ----------------
def blit(dst, sp, cx, cy, alpha, scale=1.0, dx=0.0, dy=0.0, anchor="c", xclip=None, xclip_from=None):
    if alpha <= 0.002: return
    if abs(scale - 1) > 0.003:
        sp = cv2.resize(sp, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    h, w = sp.shape[:2]
    if anchor == "l": cx = cx + w / 2 - 44 * scale
    elif anchor == "r": cx = cx - w / 2 + 44 * scale
    x0 = int(round(cx + dx - w / 2)); y0 = int(round(cy + dy - h / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0); dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0: return
    s = sp[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]
    a = s[..., 3:4] * alpha
    if xclip is not None:
        cols = np.arange(dx0, dx1)[None, :, None]
        lo = xclip_from if xclip_from is not None else -1e9
        a = a * ((cols <= xclip) & (cols >= lo))
    reg = dst[dy0:dy1, dx0:dx1]
    reg *= (1 - a); reg += s[..., 2::-1] * a

def draw_el(dst, e, t):
    dt = t - e["t0"]
    if dt < 0 or t >= e["t1"]: return
    an = e["anim"]; alpha, scale, dx, dy = 1.0, 1.0, 0.0, 0.0; xclip = xfrom = None
    sp = e["sp"]
    if an == "capword":
        ex = e["extra"]; g = t - ex["g0"]
        alpha = clamp(g / 0.06); scale = 0.9 + 0.1 * eoq(g / 0.12); dy = 10 * (1 - eoq(g / 0.12))
        if ex["ta"] <= t < ex["tb"]:
            sp = ex["gold"]; k = t - ex["ta"]
            scale *= 1.0 + 0.10 * (1 - eoq(k / 0.18)) + 0.03
    elif an == "label":
        alpha = eoq(dt / 0.15); dy = 12 * (1 - eoq(dt / 0.2))
    elif an == "hero":
        p = eoq(dt / 0.22); alpha = clamp(dt / 0.08); scale = 0.86 + 0.14 * p; dy = 26 * (1 - p)
        scale *= 1 + 0.02 * dt
    elif an == "track":
        p = eoq(dt / 0.25); alpha = clamp(dt / 0.06); scale = 1.18 - 0.18 * p + 0.03 * dt
    elif an == "slide_up":
        p = eoq(dt / 0.18); alpha = clamp(dt / 0.06); dy = 70 * (1 - p)
    elif an == "slide_right":
        p = eoq(dt / 0.22); alpha = clamp(dt / 0.08); dx = -90 * (1 - p)
    elif an == "slide_left":
        p = eoq(dt / 0.22); alpha = clamp(dt / 0.08); dx = 90 * (1 - p)
    elif an == "wipe":
        p = eoq(dt / 0.3); xclip = e["cx"] + sp.shape[1] * p
    elif an == "wipe_c":
        p = eoq(dt / 0.35); half = sp.shape[1] / 2 * p; xclip, xfrom = e["cx"] + half, e["cx"] - half
    if e["extra"].get("knock"):  # dark knock-out behind 'to' so it sits in a gap of the rule
        blit(dst, rect_sprite(int(sp.shape[1] * 0.55), 12, INK), e["cx"], e["cy"], 1.0 * alpha)
    blit(dst, sp, e["cx"], e["cy"], alpha, scale, dx, dy, e["anchor"], xclip, xfrom)

def render(n):
    t = n / FPS
    frame = framed(t)
    # whip transitions into sections 02/03/04
    for sc in SEC[1:]:
        if sc - 1 / FPS <= t < sc + 0.12:
            frame = whip(frame, 1 - clamp((t - sc) / 0.12))
    # dark, blurred plates for typographic moments
    plate = 0.0
    for a, b in FLASHES + [CARD]:
        if a <= t < b: plate = max(plate, eoq((t - a) / 0.08))
    if t >= T_END: plate = max(plate, 0.85 * eoq((t - T_END) / 0.3))
    if plate > 0:
        base = soft_blur(frame)
        frame = frame * (1 - plate) + base * plate * 0.32
    # flash frame at chapter card + millionaire
    for a in (T_MIL, CARD[0]):
        if a <= t < a + 2 / FPS: frame = np.clip(frame + 0.35 * (1 - (t - a) * FPS / 2), 0, 1)
    for e in ELS: draw_el(frame, e, t)
    # progress hairline (top)
    pw = int(W * clamp(t / T_END))
    if pw > 0: frame[0:6, :pw] = frame[0:6, :pw] * 0.15 + np.array(GOLD[::-1]) / 255 * 0.85
    if t < 0.06: frame *= t / 0.06
    if t > DUR - 0.25: frame *= clamp((DUR - t) / 0.25)
    return frame

if __name__ == "__main__":
    print("DUR", DUR, "T_SPEECH", round(T_SPEECH, 3), "SEC", [round(s, 2) for s in SEC], "shots", len(SHOTS))
    json.dump(dict(DUR=DUR, SEC=SEC, T_MIL=T_MIL, T_HUGE=T_HUGE, T_CH3=T_CH3, T_3=wt("3"), T_20=T_20, T_USED=T_USED,
                   T_END=T_END, T_REM=wt("remembering"), T_WORSE=wt("worse"), T_COMP=wt("comparing"), T_TO=T_TO),
              open(WK + "timing2.json", "w"))
    if PREVIEW:
        for tt in PREVIEW:
            for k in READERS: READERS[k] = Reader(k)
            fr = render(int(round(tt * FPS)))
            cv2.imwrite(S + f"/frames/v2_{tt:05.2f}.jpg", (np.clip(fr, 0, 1) * 255).astype(np.uint8))
        sys.exit()
    out = WK + "video2_noaudio.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-vf", "noise=alls=4:allf=t", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(NF):
        p.stdin.write((np.clip(render(n), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        if n % 120 == 0: print("frame", n, flush=True)
    p.stdin.close(); p.wait(); print("done")
