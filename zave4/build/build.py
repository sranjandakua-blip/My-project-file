"""Zave.ai reel #4 (Cult.fit): talking head with Nunito captions, then a tight muted phone demo
with reference-style white labels. No music."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FONTS = os.path.join(R, "..", "zave", "fonts")
sys.path.insert(0, os.path.join(R, "..", "zave", "build"))
from make_assets import caption_png  # shared talking-head caption style

SRC = os.path.join(R, "src"); OUT = os.path.join(R, "build", "out"); os.makedirs(OUT, exist_ok=True)
raw, phone = os.path.join(SRC, "raw_IMG_6120.mp4"), os.path.join(SRC, "phone2_182607.mp4")
final = os.path.join(R, "Zave_ai_4_final_edit.mp4")
FPS = 30
HOOK_END = 14.55
CAP_Y = 1250

CAPS = [
    (0.00, 0.98, "Girls, *2027* mein"),
    (0.98, 1.92, "tum bhi soch rahi ho ki"),
    (1.92, 3.16, "you will have a *hot* *body*,"),
    (3.16, 3.60, "*snatched* *waist*,"),
    (3.60, 4.52, "*stronger* *muscles*,"),
    (4.52, 5.44, "aur tum bhi soch rahi ho ki"),
    (5.44, 6.68, "you will start your *fitness* *journey*"),
    (6.68, 7.66, "Toh maine apni *Cult* ki"),
    (7.66, 8.62, "*membership* khareedi hai"),
    (8.62, 9.30, "kuch *15* *din* pehle"),
    (9.30, 10.88, "and I got it on *heavy* *discount*"),
    (10.88, 11.88, "Toh agar *2027* mein"),
    (11.88, 13.54, "you are also gonna take *fitness* seriously"),
    (13.54, HOOK_END, "toh ye video *end* tak dekho"),
]

# (src start, src end, label, label y-centre) -- dead time cut, phone audio muted
PHONE = [
    (0.4, 1.8, "Open Cult.fit 💪", 1180),
    (3.3, 4.6, "Click on Zave AI pop up 😂", 1180),
    (6.0, 8.4, "Enter bill amount ❤️", 1320),
    (10.3, 11.8, "Get instant discounts 😂😂‼️", 1320),
    (13.0, 16.0, "On top of existing offers 😤", 1500),
]
# hook title on the opening, reference style (white box, bold black text)
HOOK = (0.0, 3.16, "Get *DISCOUNT* on *CULT* membership with this *hack*", 120)  # caption style, larger; top y, above her head
EMOJI = {"💪": "1f4aa", "😂": "1f602", "❤️": "2764", "‼️": "203c", "😤": "1f624"}
ZOOM = ""  # this recording already fills the frame; its framing shifts, so no punch-in


def label_png(text, path):
    """Reference style: white rounded box, bold black text, emoji at the end."""
    words, emos = text, []
    while True:
        for e in EMOJI:
            if words.endswith(e):
                emos.insert(0, e); words = words[: -len(e)]; break
        else:
            break
    words = words.rstrip()
    font = ImageFont.truetype(os.path.join(FONTS, "Poppins-SemiBold.ttf"), 44)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = d.textlength(words, font=font); es = 46; gap = 8
    asc, desc = font.getmetrics(); th = asc + desc
    padx, pady = 24, 12
    bw = int(tw + (gap + len(emos) * es if emos else 0) + 2 * padx); bh = int(max(th, es) + 2 * pady)
    img = Image.new("RGBA", (1080, bh + 40), (0, 0, 0, 0))
    bx, by = (1080 - bw) // 2, 20
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([bx, by + 3, bx + bw, by + bh + 3], 16, fill=(0, 0, 0, 70))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(6)))
    dd = ImageDraw.Draw(img)
    dd.rounded_rectangle([bx, by, bx + bw, by + bh], 16, fill=(255, 255, 255, 255))
    dd.text((bx + padx, by + (bh - th) / 2 - 2), words, font=font, fill=(0, 0, 0, 255))
    x = bx + padx + tw + gap
    for e in emos:
        im = Image.open(os.path.join(FONTS, f"e_{EMOJI[e]}.png")).convert("RGBA").resize((es, es), Image.LANCZOS)
        img.alpha_composite(im, (int(x), int(by + (bh - es) / 2))); x += es
    img.save(path)
    return bh + 40


def hook_png(lines, path):
    font = ImageFont.truetype(os.path.join(FONTS, "Poppins-Bold.ttf"), 54)
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    asc, desc = font.getmetrics(); lh = asc + desc - 6
    ws = [d.textlength(l, font=font) for l in lines]
    padx, pady = 30, 16
    bw = int(max(ws) + 2 * padx); bh = int(lh * len(lines) + 2 * pady)
    img = Image.new("RGBA", (1080, bh + 40), (0, 0, 0, 0)); bx, by = (1080 - bw) // 2, 20
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([bx, by + 4, bx + bw, by + bh + 4], 20, fill=(0, 0, 0, 80))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(8)))
    dd = ImageDraw.Draw(img); dd.rounded_rectangle([bx, by, bx + bw, by + bh], 20, fill=(255, 255, 255, 255))
    for i, (l, w) in enumerate(zip(lines, ws)):
        dd.text(((1080 - w) / 2, by + pady + i * lh - 4), l, font=font, fill=(0, 0, 0, 255))
    img.save(path); return bh + 40

VENC = ["-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]
def run(a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)

overlays = []  # (start, end, png, y)
for i, (a, b, t) in enumerate(CAPS):
    p = os.path.join(OUT, f"cap{i:02d}.png"); caption_png(t, p); overlays.append((a, b, p, CAP_Y))

hp = os.path.join(OUT, "hook.png"); caption_png(HOOK[2], hp, size=84, maxw=940)
overlays.append((HOOK[0], HOOK[1], hp, HOOK[3]))

segs = [os.path.join(OUT, "s00.mov")]
run(["-i", raw, "-t", str(HOOK_END), "-vf", f"scale=1080:1920,fps={FPS},setsar=1",
     "-af", f"afade=t=out:st={HOOK_END-0.03}:d=0.03", *VENC, segs[0]])
t = HOOK_END
for i, (a, b, text, yc) in enumerate(PHONE, 1):
    p = os.path.join(OUT, f"s{i:02d}.mov"); segs.append(p)
    run(["-ss", str(a), "-i", phone, "-t", str(b - a),
         "-vf", f"scale=1080:1920,{ZOOM}scale=1080:1920:flags=lanczos,fps={FPS},setsar=1",
         "-af", "volume=0", *VENC, p])
    lp = os.path.join(OUT, f"lab{i}.png"); h = label_png(text, lp)
    overlays.append((t, t + (b - a), lp, yc - h // 2)); t += b - a
TOTAL = t
lst = os.path.join(OUT, "list.txt"); open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
base = os.path.join(OUT, "base.mov"); run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])

inp = ["-i", base]; fc = []; cur = "[0:v]"
for k, (a, b, p, y) in enumerate(overlays, 1):
    inp += ["-loop", "1", "-t", f"{TOTAL}", "-i", p]
    fc.append(f"{cur}[{k}:v]overlay=0:{y}:eof_action=pass:enable='between(t,{a},{b - 0.001})'[x{k}]")
    cur = f"[x{k}]"
# voice only; phone section is silent (no music)
fc.append(f"[0:a]afade=t=out:st={HOOK_END-0.03}:d=0.03,loudnorm=I=-14:TP=-1.5:LRA=20:linear=true[aout]")
run([*inp, "-filter_complex", ";".join(fc), "-map", cur, "-map", "[aout]", "-t", f"{TOTAL}",
     "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
     "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", final])
print(final, TOTAL)
