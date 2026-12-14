"""Minimal 'connections' motion graphic: dotted globe horizon, glowing trade arcs fanning out
from one home node. Renders 1080x1920 @30fps PNG frames, then encodes to MP4."""
import sys, os, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1]
FRAMES_DIR = OUT + "_frames"
os.makedirs(FRAMES_DIR, exist_ok=True)
W, H, FPS, DUR = 1080, 1920, 30, float(sys.argv[2]) if len(sys.argv) > 2 else 2.2
SS = 2                                    # supersampling
CX, CY, R = 540 * SS, 1660 * SS, 900 * SS   # sphere centre/radius: horizon near y=760
TILT = math.radians(-17)

rng = np.random.default_rng(7)
HOME = (21.0, 78.0)                        # lat/lon, roughly India
TARGETS = [(25, 55), (1, 104), (-1, 37), (31, 121), (51, 0), (14, 100), (-6, 107), (35, 139), (24, 46), (-33, 151)]


def unit(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)])


def project(p, yaw):
    # rotate around vertical axis (spin), then tilt so the northern face leans toward the viewer
    c, s = math.cos(yaw), math.sin(yaw)
    x, y, z = c * p[0] + s * p[2], p[1], -s * p[0] + c * p[2]
    ct, st = math.cos(TILT), math.sin(TILT)
    y, z = y * ct - z * st, y * st + z * ct
    return CX + R * x, CY - R * y, z


def slerp(a, b, t):
    om = math.acos(max(-1, min(1, float(np.dot(a, b)))))
    if om < 1e-6:
        return a
    return (math.sin((1 - t) * om) * a + math.sin(t * om) * b) / math.sin(om)


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


grid = [unit(la, lo) for la in range(-80, 81, 5) for lo in range(-180, 180, 5)]
home = unit(*HOME)
targets = [unit(*t) for t in TARGETS]
nframes = int(round(DUR * FPS))

for f in range(nframes):
    t = f / FPS
    yaw = math.radians(-78 + 6 * t)            # bring India to the front, slow spin
    # background gradient
    bg = np.zeros((H * SS, W * SS, 3), np.float32)
    yy = np.linspace(0, 1, H * SS)[:, None]
    top, bot = np.array([4, 10, 22]), np.array([9, 30, 60])
    bg[:] = (top * (1 - yy) + bot * yy)[:, None, :].reshape(H * SS, 1, 3)
    img = Image.fromarray(bg.astype(np.uint8))
    dots = Image.new("L", img.size, 0)
    dd = ImageDraw.Draw(dots)
    for p in grid:
        x, y, z = project(p, yaw)
        if z > 0.05:
            a = int(40 + 110 * z)
            r = SS * (1.2 + 1.3 * z)
            dd.ellipse([x - r, y - r, x + r, y + r], fill=a)
    lines = Image.new("L", img.size, 0)
    ld = ImageDraw.Draw(lines)
    heads = []
    for i, tg in enumerate(targets):
        prog = ease((t - 0.10 - i * 0.09) / 0.55)
        if prog <= 0:
            continue
        pts = []
        n = 48
        for k in range(int(n * prog) + 1):
            s = k / n
            q = slerp(home, tg, s) * (1 + 0.16 * math.sin(math.pi * s))
            x, y, z = project(q, yaw)
            pts.append((x, y, z))
        vis = [(x, y) for x, y, z in pts if z > -0.05]
        if len(vis) > 1:
            ld.line(vis, fill=230, width=3 * SS, joint="curve")
        if prog < 1 and pts and pts[-1][2] > -0.05:
            heads.append(pts[-1][:2])
        if prog >= 1:
            x, y, z = project(tg, yaw)
            if z > 0:
                heads.append((x, y))
    nodes = Image.new("L", img.size, 0)
    nd = ImageDraw.Draw(nodes)
    for x, y in heads:
        r = 7 * SS
        nd.ellipse([x - r, y - r, x + r, y + r], fill=255)
    hx, hy, hz = project(home, yaw)
    pulse = 1 + 0.25 * math.sin(t * 6)
    r = 11 * SS * pulse
    nd.ellipse([hx - r, hy - r, hx + r, hy + r], fill=255)

    def tint(layer, rgb, blur=0, gain=1.0):
        L = layer.filter(ImageFilter.GaussianBlur(blur)) if blur else layer
        a = np.asarray(L, np.float32)[..., None] / 255 * gain
        return a * np.array(rgb, np.float32)

    base = np.asarray(img, np.float32)
    base = base + tint(dots, (90, 150, 220), 0, 0.9)
    base = base + tint(lines, (60, 170, 255), 18 * SS, 1.6) + tint(lines, (150, 215, 255), 0, 1.0)
    base = base + tint(nodes, (80, 180, 255), 22 * SS, 2.0) + tint(nodes, (255, 255, 255), 0, 1.0)
    # horizon glow
    yy2 = (np.arange(H * SS)[:, None] - (CY - R)) / (70 * SS)
    xx2 = (np.arange(W * SS)[None, :] - CX) / (900 * SS)
    glow = np.exp(-(yy2 ** 2) - xx2 ** 2)[..., None] * np.array([20, 60, 120], np.float32) * 0.8
    base = np.clip(base + glow, 0, 255).astype(np.uint8)
    Image.fromarray(base).resize((W, H), Image.LANCZOS).save(f"{FRAMES_DIR}/{f:04d}.png")

subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{FRAMES_DIR}/%04d.png",
                "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", OUT], check=True)
print("wrote", OUT, nframes, "frames")
