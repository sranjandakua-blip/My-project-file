"""v3 — editor-style captions: Montserrat Black, outline + shadow, yellow active word,
bouncy keyword pops with hand-drawn doodles and a few emojis. Same fast cut as v2."""
import sys, os, subprocess, json, math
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
DUR = round(T_SPEECH + 0.9, 3)
NF = int(DUR * FPS)
PREVIEW = [float(x) for x in sys.argv[1:]]

WHITE = (255, 255, 255); YEL = (255, 214, 10); DARK = (12, 12, 12)
F = S + "/fonts/"
def mont(size, wght=900):
    f = ImageFont.truetype(F + "Montserrat%5Bwght%5D.ttf", size); f.set_variation_by_axes([wght]); return f
EMOJI = ImageFont.truetype(F + "NotoColorEmoji.ttf", 109)

def to_arr(img): return np.array(img).astype(np.float32) / 255.0

def text_sprite(text, font, fill, stroke=5, shadow=0.75, pad=40, rot=0.0):
    tw = int(font.getlength(text)) + 2 * stroke; asc, desc = font.getmetrics()
    img = Image.new("RGBA", (tw + 2 * pad, asc + desc + 2 * pad + 2 * stroke), (0, 0, 0, 0))
    pos = (pad + stroke, pad + stroke)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text(pos, text, font=font, fill=(0, 0, 0, int(255 * shadow)), stroke_width=stroke + 2, stroke_fill=(0, 0, 0, int(255 * shadow)))
        sh = sh.filter(ImageFilter.GaussianBlur(7))
        sh = Image.fromarray(np.roll(np.array(sh), 7, axis=0)); img = Image.alpha_composite(img, sh)
    fg = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(fg).text(pos, text, font=font, fill=fill + (255,), stroke_width=stroke, stroke_fill=DARK + (255,))
    img = Image.alpha_composite(img, fg)
    if rot: img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    return to_arr(img)

def emoji_sprite(ch, size, rot=0):
    im = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=EMOJI, embedded_color=True)
    im = im.crop(im.getbbox()).resize((size, size), Image.LANCZOS)
    pad = Image.new("RGBA", (size + 40, size + 40), (0, 0, 0, 0)); pad.alpha_composite(im, (20, 20))
    sh = Image.new("RGBA", pad.size, (0, 0, 0, 0)); sh.putalpha(pad.getchannel("A").point(lambda v: v * 0.45))
    sh = sh.filter(ImageFilter.GaussianBlur(6)); out = Image.alpha_composite(Image.fromarray(np.roll(np.array(sh), 5, 0)), pad)
    if rot: out = out.rotate(rot, resample=Image.BICUBIC, expand=True)
    return to_arr(out)

def fit(maker, text, maxw, start, step=4):
    s = start
    while s > 20:
        f = maker(s)
        if f.getlength(text) <= maxw: return f
        s -= step
    return maker(s)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eoq(x): x = clamp(x); return 1 - (1 - x) ** 5
def eob(x, s=2.4): x = clamp(x) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2

# ---------- hand-drawn doodles (drawn on progressively) ----------
rng = np.random.default_rng(11)
def wobble(pts, amp=3.0):
    pts = np.array(pts, np.float32)
    n = len(pts); noise = gaussian_filter1d(rng.standard_normal((n, 2)), 3) * amp * 3
    return pts + noise
def underline_path(w):
    xs = np.linspace(0, w, 40); ys = 8 * np.sin(xs / w * math.pi * 1.2) - xs / w * 10
    p1 = np.stack([xs, ys], 1)
    xs2 = np.linspace(w * 0.95, w * 0.15, 30); ys2 = 22 + 5 * np.sin(xs2 / w * 3)
    return wobble(np.concatenate([p1, np.stack([xs2, ys2], 1)]))
def circle_path(rx, ry):
    a = np.linspace(-0.6, 2 * math.pi * 1.12 - 0.6, 70)
    r = 1 + 0.05 * np.sin(a * 2.3)
    return wobble(np.stack([rx * r * np.cos(a), ry * r * np.sin(a)], 1), 2.0)
def arrow_path(L):
    xs = np.linspace(0, L, 30); ys = -0.0025 * (xs - L / 2) ** 2 + 0.0025 * (L / 2) ** 2
    body = np.stack([xs, -ys * 0.5], 1)
    tip = body[-1]; head = [tip + [-34, -26], tip, tip + [-38, 18]]
    return wobble(np.concatenate([body, np.array(head)]), 1.2)
def draw_path(pts, frac, color, width=11):
    pts = np.array(pts); lo = pts.min(0) - 30; hi = pts.max(0) + 30
    size = (int(hi[0] - lo[0]), int(hi[1] - lo[1]))
    im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    k = max(2, int(len(pts) * clamp(frac)))
    p = [tuple(v - lo) for v in pts[:k]]
    d.line(p, fill=(0, 0, 0, 150), width=width + 6, joint="curve")
    im = im.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(im); d.line(p, fill=color + (255,), width=width, joint="curve")
    for q in (p[0], p[-1]): d.ellipse((q[0] - width / 2, q[1] - width / 2, q[0] + width / 2, q[1] + width / 2), fill=color + (255,))
    return to_arr(im), lo + (hi - lo) / 2  # sprite, centre in path coords

# ---------- words ----------
WORDS = []
for s in json.load(open(WK + "words2.json")):
    for a, b, w in s["w"]: WORDS.append((w.strip(), a, b))
def wt(text, after=0.0):
    for w, a, b in WORDS:
        if a >= after - 1e-6 and w.lower().strip(".,!?") == text.lower(): return a
    raise KeyError(text)

ELS = []
def add(sp, cx, cy, t0, t1, anim="pop", layer=1, extra=None):
    ELS.append(dict(sp=sp, cx=cx, cy=cy, t0=t0, t1=t1, anim=anim, layer=layer, extra=extra or {}))

CAP_Y = 1200
CAPF = mont(74, 900)
def caption(words, t_end, cy=CAP_Y, font=CAPF):
    words = [(w.upper().rstrip(",."), t) for w, t in words]
    space = font.getlength(" ")
    widths = [font.getlength(w) for w, _ in words]
    lines = [[0]]; lw = widths[0]
    for i in range(1, len(words)):
        if lw + space + widths[i] > 880: lines.append([i]); lw = widths[i]
        else: lines[-1].append(i); lw += space + widths[i]
    lh = font.getmetrics()[0] * 1.05
    for li, idxs in enumerate(lines):
        total = sum(widths[i] for i in idxs) + space * (len(idxs) - 1)
        x = W / 2 - total / 2; y = cy + (li - (len(lines) - 1) / 2) * lh
        for i in idxs:
            w, t = words[i]; nt = words[i + 1][1] if i + 1 < len(words) else t_end
            add(text_sprite(w, font, WHITE), x + widths[i] / 2, y, t, t_end, "word", 1,
                dict(yel=text_sprite(w, font, YEL), ta=t, tb=nt))
            x += widths[i] + space

def pop_word(text, cy, t0, t1, size=170, color=YEL, rot=-3, cx=W / 2, maxw=960, layer=2):
    f = fit(lambda s: mont(s, 900), text, maxw, size)
    sp = text_sprite(text, f, color, stroke=7, rot=rot)
    add(sp, cx, cy, t0, t1, "bounce", layer)
    return f.getlength(text)

def emoji(ch, cx, cy, t0, t1, size=120, rot=8):
    add(emoji_sprite(ch, size, rot), cx, cy, t0, t1, "bounce", 3)

def doodle(kind, cx, cy, t0, t1, color=WHITE, **kw):
    if kind == "underline": pts = underline_path(kw["w"])
    elif kind == "circle": pts = circle_path(kw["rx"], kw["ry"])
    elif kind == "arrow": pts = arrow_path(kw["L"])
    if kw.get("rot"):
        a = math.radians(kw["rot"]); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        pts = pts @ R.T
    pts = pts - (pts.min(0) + pts.max(0)) / 2
    add(None, cx, cy, t0, t1, "doodle", 3, dict(pts=pts, color=color, dur=kw.get("dur", 0.25), width=kw.get("width", 11)))

# ---------------- TIMELINE ----------------
SEC = [IV[0][3], IV[4][3], IV[5][3], IV[6][3]]
T_END = wt("worth", 25); T_REM = wt("remembering")

caption([("I", 0.0), ("have", wt("have")), ("realized", wt("realized"))], wt("something"))
caption([("something", wt("something"))], wt("about"))
caption([("about", wt("about")), ("myself", wt("myself"))], wt("on"))
caption([("on", wt("on")), ("social", wt("social")), ("media", wt("media"))], wt("the"))
emoji("📱", 820, 1045, wt("social"), wt("the"), 120, 10)
caption([("the", wt("the")), ("better", wt("better"))], wt("everyone"))
caption([("everyone", wt("everyone")), ("else's", wt("else's"))], wt("life"))
caption([("life", wt("life")), ("looks", wt("looks"))], wt("the", 6.0))
caption([("the", wt("the", 6.0))], wt("worse"))
T_W = wt("worse")
caption([("the", T_W - 0.001)], wt("mine"), cy=1060, font=mont(56, 900))
wl = pop_word("WORSE", 1195, T_W, SEC[1], size=210)
doodle("underline", W / 2 + 10, 1320, T_W + 0.12, SEC[1], WHITE, w=wl * 0.9, dur=0.22)
emoji("😔", 860, 1060, T_W + 0.1, SEC[1], 110, -8)
caption([("mine", wt("mine")), ("sometimes", wt("sometimes")), ("feels", wt("feels"))], SEC[1], cy=1430, font=mont(56, 900))

caption([("Every", wt("every")), ("day", wt("day"))], wt("I", 9.0))
caption([("I", wt("I", 9.0)), ("see", wt("see")), ("someone", wt("someone"))], wt("my", 9.9))
caption([("my", wt("my", 9.9)), ("age", wt("age"))], wt("becoming"))
caption([("becoming", wt("becoming")), ("a", wt("a", 11.2))], wt("millionaire"))
T_MIL, T_BLD, T_HUGE = wt("millionaire"), wt("building"), wt("huge")
FLASHES = [(T_MIL, SEC[2])]
caption([("becoming a", T_MIL - 0.001)], T_BLD, cy=1010, font=mont(58, 900))
pop_word("MILLIONAIRE", 1150, T_MIL, T_BLD, size=150, rot=-2)
emoji("💰", 900, 980, T_MIL + 0.08, T_BLD, 130, 12)
caption([("building a", T_BLD)], SEC[2], cy=990, font=mont(58, 900))
pop_word("HUGE", 1110, T_HUGE, SEC[2], size=150, color=WHITE, rot=2)
pop_word("COMPANY", 1265, wt("company"), SEC[2], size=150, rot=-2)
emoji("🏢", 170, 1080, wt("company") + 0.05, SEC[2], 120, -10)

caption([("We", wt("we")), ("are", wt("are"))], wt("comparing"))
pop_word("COMPARING", 1195, wt("comparing"), wt("our"), size=150, rot=-3)
caption([("our", wt("our"))], wt("chapter", 14.0))
T_CH3 = wt("chapter", 14.0); T_TO = wt("to", 15.0); T_SOME = wt("someone", 15.2); T_20 = wt("20")
CARD = (T_CH3, SEC[3])
caption([("our chapter", T_CH3)], SEC[3], cy=760, font=mont(60, 900))
pop_word("3", 930, wt("3"), SEC[3], size=260, color=WHITE, rot=-4)
caption([("vs", T_TO)], SEC[3], cy=1090, font=mont(54, 900))
caption([("someone else's chapter", T_SOME)], SEC[3], cy=1230, font=mont(52, 900))
pop_word("20", 1410, T_20, SEC[3], size=260, rot=3)
doodle("circle", W / 2, 1405, T_20 + 0.1, SEC[3], WHITE, rx=200, ry=150, dur=0.3)

caption([("So", wt("so")), ("maybe", wt("maybe"))], wt("I'm"))
caption([("I'm", wt("I'm")), ("not", wt("not", 18.5))], wt("where", 18.9))
caption([("where", wt("where", 18.9)), ("I", wt("I", 19.3)), ("want", wt("want"))], wt("to", 20.0))
caption([("to", wt("to", 20.0)), ("be", wt("be", 20.2)), ("yet", wt("yet"))], wt("but"))
caption([("but", wt("but")), ("I", wt("I", 21.0)), ("am", wt("am"))], wt("definitely"))
pop_word("DEFINITELY", 1200, wt("definitely"), wt("not", 22.3), size=130, color=WHITE, rot=-2)
T_USED = wt("used")
caption([("not", wt("not", 22.3)), ("where", wt("where", 22.9)), ("I", wt("I", 23.2))], wt("and"), cy=1030, font=mont(58, 900))
pop_word("USED TO BE", 1180, T_USED, wt("and"), size=150, rot=-3)
doodle("arrow", 230, 1330, T_USED + 0.15, wt("and"), WHITE, L=170, rot=-30, dur=0.2)
caption([("And", wt("and")), ("honestly", wt("honestly"))], wt("that's"))
caption([("that's", wt("that's"))], T_END)
caption([("that's", T_END - 0.001)], DUR, cy=900, font=mont(60, 900))
pop_word("WORTH", 1050, T_END, DUR, size=170, color=WHITE, rot=-2)
rl = pop_word("REMEMBERING", 1215, T_REM, DUR, size=150, rot=-2)
doodle("underline", W / 2, 1335, T_REM + 0.2, DUR, WHITE, w=rl * 0.85, dur=0.25)
emoji("✨", 900, 920, T_REM + 0.15, DUR, 110, 10)

ELS.sort(key=lambda e: e["layer"])

# ---------------- footage (same fast cut as v2) ----------------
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

NAMES = sorted(set(s for s, *_ in IV))
READERS = {n: Reader(n) for n in NAMES}
TRACKS = {n: np.load(WK + f"{n}_face.npy") for n in NAMES}

def out2src(t):
    for seg, a, b, o0, o1 in IV:
        if t < o1: return seg, a + (max(t, o0) - o0) * SPEED
    seg, a, b, o0, o1 = IV[-1]
    return seg, b + (t - o1) * 0.35 * SPEED

cut_times = sorted(set([round(o0, 3) for *_, o0, o1 in IV] + [round(wt(w, a), 3) for w, a in [
    ("about", 0), ("on", 0), ("everyone", 0), ("life", 5), ("worse", 0), ("someone", 9), ("becoming", 0),
    ("comparing", 0), ("not", 18.5), ("to", 20.0), ("but", 0), ("definitely", 0), ("used", 0), ("that's", 0), ("worth", 25)]]))
cut_times = [c for i, c in enumerate(cut_times) if i == 0 or c - cut_times[i - 1] > 0.35]
CYCLE = [(1.40, 0), (1.72, -26), (1.50, 22), (1.95, 0), (1.42, -18), (1.80, 24)]
SHOTS = [(c, cut_times[i + 1] if i + 1 < len(cut_times) else DUR) + CYCLE[i % len(CYCLE)] for i, c in enumerate(cut_times)]
def shot_at(t):
    for s in SHOTS:
        if s[0] <= t < s[1]: return s
    return SHOTS[-1]

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.40) / (H * 0.62)) ** 2)
MULT = (np.clip(1 - 0.32 * np.clip(r, 0, 1.5) ** 2.2, 0.3, 1) * (1 - 0.35 * np.clip((yy - 1250) / (H - 1250), 0, 1) ** 1.4))[..., None].astype(np.float32)
x = np.linspace(0, 1, 256); film = x + 0.35 * (x * x * (3 - 2 * x) - x)
LUT8 = [(np.clip(v, 0, 1) * 255).astype(np.uint8) for v in (0.02 + 0.96 * film, 0.012 + 0.985 * film, 0.005 + 1.0 * film ** 0.98)]
def grade(bgr):
    b, g, rr = cv2.split(bgr)
    out = cv2.merge([cv2.LUT(b, LUT8[0]), cv2.LUT(g, LUT8[1]), cv2.LUT(rr, LUT8[2])]).astype(np.float32) / 255
    gray = out.mean(axis=2, keepdims=True)
    return np.clip((gray + (out - gray) * 1.04) * MULT, 0, 1)

def framed(t):
    seg, s = out2src(t)
    li = int(round((s - SEGSRC[seg]) * FPS)); fr = READERS[seg].get(li)
    sh = shot_at(t); p = (t - sh[0]) / max(0.01, sh[1] - sh[0])
    z = sh[2] * (1 + 0.03 * p) * (1 + 0.045 * (1 - eoq((t - sh[0]) / 0.16)))
    if t < 0.22: z *= 1 + 0.28 * (1 - eoq(t / 0.22))
    cw, ch = W / z, H / z
    tr = TRACKS[seg][min(li, len(TRACKS[seg]) - 1)]
    x0 = clamp(tr[0] + sh[3] / z - cw / 2, 0, W - cw); y0 = clamp(tr[1] - 0.37 * ch, 0, H - ch)
    img = cv2.warpAffine(fr, np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]), (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    img = cv2.addWeighted(img, 1.4, cv2.GaussianBlur(img, (0, 0), 1.6), -0.4, 0)
    return grade(img)

def whip(f, k):
    if k <= 0.01: return f
    n = int(3 + 60 * k) | 1; kern = np.full((n, 1), 1 / n, np.float32)
    f = cv2.filter2D(f, -1, kern)
    return cv2.warpAffine(f, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.10 * k), (W, H), borderMode=cv2.BORDER_REFLECT)

def blit(dst, sp, cx, cy, alpha, scale=1.0, dy=0.0):
    if alpha <= 0.002 or sp is None: return
    if abs(scale - 1) > 0.003: sp = cv2.resize(sp, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    h, w = sp.shape[:2]; x0 = int(round(cx - w / 2)); y0 = int(round(cy + dy - h / 2))
    sx0, sy0 = max(0, -x0), max(0, -y0); dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0: return
    s = sp[sy0:sy0 + dy1 - dy0, sx0:sx0 + dx1 - dx0]; a = s[..., 3:4] * alpha
    reg = dst[dy0:dy1, dx0:dx1]; reg *= (1 - a); reg += s[..., 2::-1] * a

def draw_el(dst, e, t):
    dt = t - e["t0"]
    if dt < 0 or t >= e["t1"]: return
    an = e["anim"]; ex = e["extra"]; sp = e["sp"]; alpha, scale, dy = 1.0, 1.0, 0.0
    if an == "word":
        g = t - e["t0"]; alpha = clamp(g / 0.05); scale = 0.7 + 0.3 * eob(g / 0.14, 2.0)
        if ex["ta"] <= t < ex["tb"]:
            sp = ex["yel"]; scale *= 1.08 + 0.06 * (1 - eoq((t - ex["ta"]) / 0.15))
    elif an == "bounce":
        alpha = clamp(dt / 0.05); scale = 0.35 + 0.65 * eob(dt / 0.2, 2.6)
        scale *= 1 + 0.025 * math.sin(dt * 5.0)  # tiny breathing so held words feel alive
    elif an == "doodle":
        sp, _ = draw_path(ex["pts"], eoq(dt / ex["dur"]), ex["color"], ex["width"])
        h, w = sp.shape[:2]
        pts = ex["pts"]; lo = pts.min(0) - 30; hi = pts.max(0) + 30
        blit(dst, sp, e["cx"] + (lo[0] + hi[0]) / 2, e["cy"] + (lo[1] + hi[1]) / 2, 1.0); return
    blit(dst, sp, e["cx"], e["cy"], alpha, scale, dy)

def render(n):
    t = n / FPS
    frame = framed(t)
    for sc in SEC[1:]:
        if sc - 1 / FPS <= t < sc + 0.12: frame = whip(frame, 1 - clamp((t - sc) / 0.12))
    dim = 0.0
    for a, b in FLASHES + [CARD]:
        if a <= t < b: dim = max(dim, 0.55 * eoq((t - a) / 0.1))
    if t >= T_END: dim = max(dim, 0.45 * eoq((t - T_END) / 0.25))
    if dim: frame = frame * (1 - dim)
    for a in (T_MIL, CARD[0], T_W):
        if a <= t < a + 2 / FPS: frame = np.clip(frame + 0.3 * (1 - (t - a) * FPS / 2), 0, 1)
    for e in ELS: draw_el(frame, e, t)
    if t < 0.06: frame *= t / 0.06
    if t > DUR - 0.2: frame *= clamp((DUR - t) / 0.2)
    return frame

if __name__ == "__main__":
    print("DUR", DUR, "SEC", [round(s, 2) for s in SEC])
    tm = json.load(open(WK + "timing2.json")); tm["DUR"] = DUR; json.dump(tm, open(WK + "timing3.json", "w"))
    if PREVIEW:
        for tt in PREVIEW:
            for k in READERS: READERS[k] = Reader(k)
            cv2.imwrite(S + f"/frames/v3_{tt:05.2f}.jpg", (np.clip(render(int(round(tt * FPS))), 0, 1) * 255).astype(np.uint8))
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", WK + "video3_noaudio.mp4"], stdin=subprocess.PIPE)
    for n in range(NF):
        p.stdin.write((np.clip(render(n), 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        if n % 120 == 0: print("frame", n, flush=True)
    p.stdin.close(); p.wait(); print("done")
