"""Render caption / label / banner PNGs and synthesize music + SFX for the Zave.ai reel."""
import json, os, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FONTS = os.path.join(ROOT, "fonts")
OUT = os.path.join(ROOT, "build", "assets")
os.makedirs(OUT, exist_ok=True)
W, H = 1080, 1920

SEMI = os.path.join(FONTS, "Poppins-SemiBold.ttf")
BOLD = os.path.join(FONTS, "Poppins-Bold.ttf")
EMOJI = {"💗": "1f497", "🎙️": "1f399", "✨": "2728", "🤑": "1f911", "😱": "1f631",
         "💸": "1f4b8", "🛍️": "1f6cd", "🔍": "1f50d", "😍": "1f60d"}

# ---------------------------------------------------------------- timeline
RAW_END = 16.45
# src/phone2.mp4 (user-supplied phone demo, 20.56s) tightened: dead time removed
PHONE2_CUTS = [
    (0.0, 0.9),    # Nykaa product page, tap Zave
    (4.4, 5.6),    # "Shop like you're talking to a friend"
    (9.0, 10.4),   # voice query lands ("Suggest me a good non-comedogenic sunscreen")
    (10.4, 20.557),  # results -> price comparison (Nykaa Man / Myntra / Nykaa / Flipkart)
]
PHONE2_DUR = sum(b - a for a, b in PHONE2_CUTS)
TOTAL = RAW_END + PHONE2_DUR

# talking-head captions (raw clip time == output time); *word* = yellow highlight
CAPS = [
    (0.00, 0.84, "Bhai *Nykaa* Pink Friday"),
    (0.84, 1.76, "sale is *live* now"),
    (1.76, 2.76, "*sale* ka naam sunte hi"),
    (2.76, 3.70, "poori *aurat* samaj ki"),
    (3.70, 5.10, "aankhon mein jo *chamak* aa jaati hai na"),
    (5.10, 5.64, "us *chakkar* mein tum"),
    (5.64, 6.22, "*products* le loge"),
    (6.22, 7.20, "aur baad mein *regret* karoge"),
    (7.20, 7.80, "ki *bhai* ye toh"),
    (7.80, 9.26, "dusri website pe *sasta* mil raha tha"),
    (9.26, 9.64, "toh *ladies*"),
    (9.64, 10.48, "main tumhara ye *jhanjhat*"),
    (10.48, 11.30, "*khatam* kar deti hoon"),
    (11.30, 12.04, "I have found an *app*"),
    (12.04, 13.36, "jo *saari* *websites* se"),
    (13.36, 14.36, "*price* *compare* karke"),
    (14.36, 15.80, "ek *second* ke andar de deta hai"),
    (15.80, RAW_END, "poori *video* dekho"),
]
LABELS = []  # no captions/labels after the talking head
BANNER = (0.0, 2.6)  # Nykaa Pink Friday image pop-up


# ---------------------------------------------------------------- drawing
def split_emoji(text):
    for e in EMOJI:
        if text.endswith(e):
            return text[: -len(e)].rstrip(), e
    return text, None


YELLOW = (255, 199, 38, 255)

def _nunito(size):
    f = ImageFont.truetype(os.path.join(FONTS, "Nunito.ttf"), size)
    f.set_variation_by_name("Black")
    return f


def caption_png(text, path, size=66, maxw=880):
    words = [(w.replace("*", ""), "*" in w) for w in text.split()]  # "*word*," keeps its punctuation
    font = _nunito(size)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    sp = d.textlength(" ", font=font)
    wl = [d.textlength(w, font=font) for w, _ in words]
    lines, cur, cw = [], [], 0
    for i, w in enumerate(wl):  # greedy wrap, then balance into <=2 lines
        if cur and cw + sp + w > maxw:
            lines.append(cur); cur, cw = [], 0
        cw = cw + (sp if cur else 0) + w; cur.append(i)
    lines.append(cur)
    if len(lines) == 2:
        tot = sum(wl) + sp * (len(wl) - 1); best = None
        for k in range(1, len(wl)):
            l1 = sum(wl[:k]) + sp * (k - 1); l2 = tot - l1 - sp
            if max(l1, l2) <= maxw and (best is None or abs(l1 - l2) < best[0]):
                best = (abs(l1 - l2), k)
        if best: lines = [list(range(best[1])), list(range(best[1], len(wl)))]
    asc, desc = font.getmetrics(); lh = int((asc + desc) * 1.0)
    stroke = max(4, size // 12)
    img = Image.new("RGBA", (W, 60 + lh * len(lines) + 60), (0, 0, 0, 0))
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(shadow)
    dd = ImageDraw.Draw(img)
    for li, ids in enumerate(lines):
        lw = sum(wl[i] for i in ids) + sp * (len(ids) - 1)
        x = (W - lw) / 2; y = 50 + li * lh
        for i in ids:
            w, hi = words[i]
            sd.text((x, y + 6), w, font=font, fill=(0, 0, 0, 160), stroke_width=stroke, stroke_fill=(0, 0, 0, 160))
            dd.text((x, y), w, font=font, fill=YELLOW if hi else (255, 255, 255, 255),
                    stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
            x += wl[i] + sp
    out = Image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)), img)
    out.save(path)


def label_png(text, path):
    words, emo = split_emoji(text)
    font = ImageFont.truetype(SEMI, 44)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = tmp.textlength(words, font=font)
    es = 50
    gap = 12 if emo else 0
    padx, pady = 30, 18
    asc, desc = font.getmetrics()
    th = asc + desc
    bw = int(tw + gap + (es if emo else 0) + 2 * padx)
    bh = int(max(th, es) + 2 * pady)
    img = Image.new("RGBA", (W, bh + 40), (0, 0, 0, 0))
    bx, by = (W - bw) // 2, 20
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([bx, by + 4, bx + bw, by + bh + 4], 24, fill=(0, 0, 0, 120))
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], 24, fill=(0, 0, 0, 245))
    d.text((bx + padx, by + (bh - th) / 2 - 2), words, font=font, fill="white")
    if emo:
        e = Image.open(os.path.join(FONTS, f"e_{EMOJI[emo]}.png")).convert("RGBA").resize((es, es), Image.LANCZOS)
        img.alpha_composite(e, (int(bx + padx + tw + gap), int(by + (bh - es) / 2)))
    img.save(path)


def banner_png(src, path, width=720):
    im = Image.open(src).convert("RGBA")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    pad = 30
    canvas = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([pad, pad + 6, pad + im.width, pad + im.height + 6], fill=(0, 0, 0, 110))
    canvas = Image.alpha_composite(canvas, sh.filter(ImageFilter.GaussianBlur(12)))
    canvas.alpha_composite(im, (pad, pad))
    canvas.save(path)


# ---------------------------------------------------------------- audio
SR = 44100

def write_wav(path, x):
    x = np.clip(x, -1, 1)
    st = np.stack([x, x], 1) if x.ndim == 1 else x
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def onepole_lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc; y[i] = acc
    return y


def music(dur):
    rng = np.random.default_rng(7)
    bpm = 104; beat = 60 / bpm
    n = int(dur * SR) + SR
    out = np.zeros(n)
    t_all = np.arange(n) / SR
    # Am  F  C  G  (two beats each -> one bar per chord pair)
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    bar = 4 * beat
    nbars = int(dur / bar) + 2
    for b in range(nbars):
        ch = prog[b % 4]; t0 = b * bar
        i0 = int(t0 * SR); L = int(bar * SR)
        if i0 >= n: break
        L = min(L, n - i0); t = np.arange(L) / SR
        env = np.minimum(1, t / 0.25) * np.minimum(1, (bar - t) / 0.3)
        pad = sum(np.sin(2 * np.pi * f(m) * t * d) for m in ch for d in (0.997, 1.003)) / 6
        out[i0:i0 + L] += 0.16 * pad * env
        # bass on root
        bt = np.sin(2 * np.pi * f(ch[0] - 12) * t) * np.exp(-t * 1.2)
        out[i0:i0 + L] += 0.22 * bt
        # pluck arpeggio 8ths
        for k in range(8):
            ts = t0 + k * beat / 2; j = int(ts * SR)
            if j >= n: break
            m = ch[[0, 1, 2, 1][k % 4]] + 12
            ln = min(int(0.4 * SR), n - j); tt = np.arange(ln) / SR
            pl = (np.sin(2 * np.pi * f(m) * tt) + 0.3 * np.sin(4 * np.pi * f(m) * tt)) * np.exp(-tt * 9)
            out[j:j + ln] += 0.10 * pl
    nbeats = int(dur / beat) + 4
    for k in range(nbeats):
        j = int(k * beat * SR)
        if j >= n: break
        if k % 2 == 0:  # kick
            ln = min(int(0.3 * SR), n - j); tt = np.arange(ln) / SR
            fr = 50 + 90 * np.exp(-tt * 30)
            out[j:j + ln] += 0.55 * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 10)
        else:  # snap
            ln = min(int(0.15 * SR), n - j); tt = np.arange(ln) / SR
            nz = rng.standard_normal(ln); nz = nz - onepole_lp(nz, 1500)
            out[j:j + ln] += 0.18 * nz * np.exp(-tt * 28)
        for h in (0, 0.5):  # hats
            jj = int((k + h) * beat * SR)
            if jj >= n: continue
            ln = min(int(0.05 * SR), n - jj); tt = np.arange(ln) / SR
            nz = rng.standard_normal(ln); nz = nz - onepole_lp(nz, 7000)
            out[jj:jj + ln] += 0.05 * nz * np.exp(-tt * 70)
    out = out[: int(dur * SR)]
    fade = int(1.0 * SR); out[-fade:] *= np.linspace(1, 0, fade)
    return out / np.max(np.abs(out)) * 0.8


def pop():
    ln = int(0.09 * SR); t = np.arange(ln) / SR
    fr = 350 + 900 * np.exp(-t * 60)
    return 0.6 * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 45)


def whoosh():
    ln = int(0.4 * SR); t = np.arange(ln) / SR
    nz = np.random.default_rng(3).standard_normal(ln)
    env = np.sin(np.pi * t / t[-1]) ** 2
    return 0.35 * (nz - onepole_lp(nz, 900)) * env


if __name__ == "__main__":
    for i, (a, b, txt) in enumerate(CAPS):
        caption_png(txt, os.path.join(OUT, f"cap{i:02d}.png"))
    for i, (a, b, txt, y) in enumerate(LABELS):
        label_png(txt, os.path.join(OUT, f"lab{i}.png"))
    banner_png(sys.argv[1], os.path.join(OUT, "banner.png"))
    write_wav(os.path.join(OUT, "music.wav"), music(TOTAL))
    sfx = np.zeros(int((TOTAL + 1) * SR))
    for t in [BANNER[0] + 0.02] + [l[0] for l in LABELS]:
        p = pop(); j = int(t * SR); sfx[j:j + len(p)] += p
    w = whoosh(); j = int((RAW_END - 0.2) * SR); sfx[j:j + len(w)] += w
    write_wav(os.path.join(OUT, "sfx.wav"), sfx)
    json.dump({"RAW_END": RAW_END, "PHONE2_DUR": PHONE2_DUR, "PHONE2_CUTS": PHONE2_CUTS, "TOTAL": TOTAL, "CAPS": CAPS,
               "LABELS": LABELS, "BANNER": BANNER}, open(os.path.join(OUT, "timeline.json"), "w"), indent=1)
    print("total", TOTAL)
