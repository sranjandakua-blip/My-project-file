"""Zave.ai reel #3 (Myntra sale): talking head with Nunito captions + coupon-code image pop-up.
Optional: pass a phone demo clip list in PHONE to append a muted, caption-free phone section."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(R, "..", "zave", "build"))
from make_assets import caption_png  # same caption style as reels #1 and #2

SRC = os.path.join(R, "src"); OUT = os.path.join(R, "build", "out"); os.makedirs(OUT, exist_ok=True)
raw = os.path.join(SRC, "raw_IMG_3706.mp4")
final = os.path.join(R, "Zave_ai_3_final_edit.mp4")
FPS = 30
END = 17.24  # end of "dekho"

CAPS = [
    (0.00, 0.68, "Bhai, *Myntra* ki"),
    (0.68, 1.72, "*sale* aaj se live hone wali hai"),
    (1.72, 2.36, "Ye *bag*,"),
    (2.36, 2.88, "ye *tank* *top*,"),
    (2.88, 3.28, "ye *shorts*"),
    (3.28, 3.98, "Maine sab *Myntra* se"),
    (3.98, 5.38, "khareeda hai *extreme* *discounts* mein"),
    (5.38, 5.98, "Ab in sab ke upar"),
    (5.98, 6.98, "tumhe *extra* *discount* chahiye?"),
    (6.98, 8.38, "Then you need an *AI* *assistant*"),
    (8.38, 9.34, "jo tumhari saari"),
    (9.34, 10.96, "*shopping* ekdum sort kar de"),
    (10.96, 11.98, "Tumhe jo *products* chahiye"),
    (11.98, 13.08, "wo tumhe *links* laake de"),
    (13.08, 14.00, "aur saare *platforms* pe"),
    (14.00, 15.26, "*price* *compare* karke tumhe de"),
    (15.26, 16.22, "So this is your *app*"),
    (16.22, END, "Poori video *end* tak dekho"),
]
COUPON = (5.38, 6.98)  # Myntra coupon codes pop up on "extra discount chahiye?"
CAP_Y = 1060
PHONE_START = 14.2  # reference video: phone demo starts here (after its talking head)
BANNER_Y = 1290  # End of Reason Sale banner (from the reference), whole talking head

def banner_png(src, path, width=860, border=10, radius=22):
    im = Image.open(src).convert("RGBA")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    w, h = im.size; pad = 40
    c = Image.new("RGBA", (w + 2 * (pad + border), h + 2 * (pad + border)), (0, 0, 0, 0))
    glow = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle([pad - 6, pad - 6, c.width - pad + 6, c.height - pad + 6], radius + 8, fill=(255, 255, 255, 200))
    c = Image.alpha_composite(c, glow.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(c).rounded_rectangle([pad, pad, c.width - pad, c.height - pad], radius, fill=(255, 255, 255, 255))
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w, h], radius - 6, fill=255); im.putalpha(m)
    c.alpha_composite(im, (pad + border, pad + border)); c.save(path)

def card_png(src, path, width=840, radius=28):
    im = Image.open(src).convert("RGBA")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, *im.size], radius, fill=255)
    im.putalpha(mask)
    pad = 36
    c = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 8, pad + im.width, pad + im.height + 8], radius, fill=(0, 0, 0, 130))
    c = Image.alpha_composite(c, sh.filter(ImageFilter.GaussianBlur(14)))
    c.alpha_composite(im, (pad, pad)); c.save(path)

def run(a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)

caps = []
for i, (a, b, t) in enumerate(CAPS):
    p = os.path.join(OUT, f"cap{i:02d}.png"); caption_png(t, p); caps.append((a, b, p))
coupon = os.path.join(OUT, "coupon.png"); card_png(os.path.join(SRC, "img.jpg"), coupon)
banner = os.path.join(OUT, "eors_banner.png"); banner_png(os.path.join(SRC, "eors_banner.png"), banner)

inp = ["-i", raw, "-loop", "1", "-t", str(END), "-i", coupon, "-loop", "1", "-t", str(END), "-i", banner]
fc = [f"[0:v]trim=0:{END},setpts=PTS-STARTPTS,scale=1080:1920,fps={FPS},setsar=1[v0]",
      f"[1:v]format=rgba,fade=t=in:st={COUPON[0]}:d=0.12:alpha=1[cp]",
      f"[v0][cp]overlay=(W-w)/2:110:enable='between(t,{COUPON[0]},{COUPON[1]})'[x1]",
      "[2:v]format=rgba,fade=t=in:st=0:d=0.15:alpha=1[bn]",
      f"[x1][bn]overlay=(W-w)/2:{BANNER_Y}[x2]"]
cur = "[x2]"
for k, (a, b, p) in enumerate(caps, 3):
    inp += ["-loop", "1", "-t", str(END), "-i", p]
    fc.append(f"{cur}[{k}:v]overlay=0:{CAP_Y}:eof_action=pass:enable='between(t,{a},{b - 0.001})'[x{k}]")
    cur = f"[x{k}]"
# phone demo from the reference, appended muted and caption-free
pk = len(caps) + 3
inp += ["-ss", str(PHONE_START), "-i", os.path.join(SRC, "ref.mp4")]
fc.append(f"[{pk}:v]scale=1080:1920:flags=lanczos,fps={FPS},setsar=1,format=yuv420p[pv]")
fc.append(f"{cur}format=yuv420p[thv]")
fc.append(f"[0:a]atrim=0:{END},asetpts=PTS-STARTPTS,afade=t=out:st={END-0.04}:d=0.04,"
          "loudnorm=I=-14:TP=-1.5:LRA=20:linear=true,aformat=sample_rates=48000:channel_layouts=stereo[tha]")
fc.append(f"[{pk}:a]volume=0,aformat=sample_rates=48000:channel_layouts=stereo[pa]")
fc.append("[thv][tha][pv][pa]concat=n=2:v=1:a=1[vout][aout]")
cur = "[vout]"
run([*inp, "-filter_complex", ";".join(fc), "-map", cur, "-map", "[aout]",
     "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS),
     "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", final])
print(final)
