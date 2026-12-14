"""End card from the client's logo image: the white logo is lifted off its navy leather background
as a clean alpha matte and laid over a 9:16 version of the same navy texture.
Usage: logo_endcard.py <logo.jpg> <out.mp4> [duration]"""
import sys, os, subprocess
import numpy as np
from PIL import Image, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
DUR = float(sys.argv[3]) if len(sys.argv) > 3 else 2.8
W, H, FPS = 1080, 1920, 30
LOGO_W = 640                      # logo width on the 1080-wide frame

im = Image.open(SRC).convert("RGB")
a = np.asarray(im, np.float32)
lum = a @ np.array([0.299, 0.587, 0.114], np.float32)

# --- logo matte: bounding box of the bright pixels
ys, xs = np.where(lum > 150)
x0, x1, y0, y1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7
crop = Image.fromarray(lum[y0:y1, x0:x1].astype(np.uint8))
# upsample 4x, soften slightly, then re-threshold with a narrow ramp: crisp, anti-aliased edges
up = crop.resize((crop.width * 4, crop.height * 4), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
u = np.asarray(up, np.float32)
alpha = np.clip((u - 105) / (175 - 105), 0, 1)
alpha = alpha * alpha * (3 - 2 * alpha)
scale = LOGO_W / alpha.shape[1]
matte = Image.fromarray((alpha * 255).astype(np.uint8)).resize(
    (LOGO_W, int(round(alpha.shape[0] * scale))), Image.LANCZOS)
logo = np.asarray(matte, np.float32) / 255
lh, lw = logo.shape

# --- background: same navy leather with the logo filled in (normalised blur of the unmasked texture)
mask = (lum > 90).astype(np.float32)
mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)), np.float32) / 255
keep = 1 - mask
def fblur(x, r=45):
    """Gaussian blur in float (separable, edge-padded)."""
    sig = r / 2
    k = np.exp(-0.5 * (np.arange(-3 * int(sig), 3 * int(sig) + 1) / sig) ** 2)
    k /= k.sum()
    p = len(k) // 2
    x = np.pad(x.astype(np.float32), p, mode="reflect")
    x = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, x)
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, x)


num = np.stack([fblur(a[..., c] * keep) for c in range(3)], -1)
den = fblur(keep)[..., None]
fill = num / np.maximum(den, 1e-3)
# put leather grain back into the filled band: high frequencies of the texture 200px above
donor = np.roll(a, 200, axis=0)
hf = donor - np.stack([fblur(donor[..., c], 12) for c in range(3)], -1)
fill = fill + hf
bg_src = a * keep[..., None] + fill * mask[..., None]
# cover 9:16 with a little margin for a slow push-in
BW, BH = int(W * 1.08), int(H * 1.08)
s = BH / bg_src.shape[0]
big = Image.fromarray(np.clip(bg_src, 0, 255).astype(np.uint8)).resize(
    (int(bg_src.shape[1] * s), BH), Image.LANCZOS)
lx = (big.width - BW) // 2
bg = np.asarray(big, np.float32)[:, lx:lx + BW]
# restore some fine grain lost in the upscale, and a soft centre glow
rng = np.random.default_rng(3)
grain = np.asarray(Image.fromarray((rng.normal(128, 40, (BH, BW))).clip(0, 255).astype(np.uint8))
                   .filter(ImageFilter.GaussianBlur(0.8)), np.float32) - 128
bg = bg + grain[..., None] * 0.10
yy, xx = np.mgrid[0:BH, 0:BW]
d = ((xx - BW / 2) / (BW * 0.55)) ** 2 + ((yy - BH / 2) / (BH * 0.38)) ** 2
bg = bg * (0.82 + 0.26 * np.exp(-d))[..., None]

frames = os.path.splitext(OUT)[0] + "_frames"
os.makedirs(frames, exist_ok=True)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


n = int(round(DUR * FPS))
for f in range(n):
    t = f / FPS
    z = 1.0 + 0.06 * (1 - t / DUR)                      # background slowly settles
    cw, ch = int(round(W * z)), int(round(H * z))
    frame = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).crop(
        ((BW - cw) // 2, (BH - ch) // 2, (BW - cw) // 2 + cw, (BH - ch) // 2 + ch)).resize((W, H), Image.LANCZOS)
    out = np.asarray(frame, np.float32)
    p = ease_out((t - 0.12) / 0.7)                       # logo: fade, rise and settle
    if p > 0:
        ls = 0.94 + 0.06 * p
        mw, mh = int(round(lw * ls)), int(round(lh * ls))
        m = np.asarray(Image.fromarray((logo * 255).astype(np.uint8)).resize((mw, mh), Image.LANCZOS),
                       np.float32) / 255
        blur = (1 - p) * 6
        if blur > 0.3:
            m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)),
                           np.float32) / 255
        m = m * p
        cx, cy = W // 2, int(H * 0.47 + 18 * (1 - p))
        px, py = cx - mw // 2, cy - mh // 2
        region = out[py:py + mh, px:px + mw]
        out[py:py + mh, px:px + mw] = region * (1 - m[..., None]) + 255 * m[..., None]
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(f"{frames}/{f:04d}.png")

subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{frames}/%04d.png",
                "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", OUT], check=True)
print("wrote", OUT, n, "frames; logo", lw, "x", lh)
