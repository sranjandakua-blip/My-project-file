"""Two minimal map animations for the Bluewind reel, in the reel's navy palette.

  boundaries : country borders around India dissolve outward, leaving one continuous landmass
               ("koi boundaries nahi hoti")
  route      : India lights up, a route draws to the destination country while the camera
               pulls out, the destination lights up ("ek country se doosri country tak")

Country outlines: Natural Earth 1:10m admin-0 countries, India point of view (public domain).
Usage: maps_gfx.py <countries.geojson> <mode> <out.mp4> [duration]"""
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

GEO, MODE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
DUR = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
W, H, FPS, SS = 1080, 1920, 30, 2
COSLAT = math.cos(math.radians(28))

ORIGIN = ("IND", (72.9, 19.1))     # Mumbai
DEST = ("DEU", (10.0, 53.5))       # Hamburg


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


# ------------------------------------------------------------------ data
def simplify(ring, step=0.06):
    out, last = [ring[0]], ring[0]
    for p in ring[1:]:
        if abs(p[0] - last[0]) + abs(p[1] - last[1]) >= step:
            out.append(p)
            last = p
    return np.array(out, np.float32) if len(out) >= 4 else None


countries = []
for f in json.load(open(GEO))["features"]:
    iso = f["properties"].get("ADM0_A3")
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    rings = []
    for poly in polys:
        r = simplify(poly[0])
        if r is not None:
            rings.append(r)
    if rings:
        allp = np.concatenate(rings)
        countries.append((iso, rings, allp.min(0), allp.max(0)))


# ------------------------------------------------------------------ drawing
def project(pts, cam):
    clon, clat, k = cam
    x = (pts[:, 0] - clon) * k * COSLAT + W / 2
    y = -(pts[:, 1] - clat) * k + H / 2
    return np.stack([x, y], 1) * SS


def lon_lat_to_px(lon, lat, cam):
    return project(np.array([[lon, lat]], np.float32), cam)[0]


def visible(bmin, bmax, cam):
    clon, clat, k = cam
    half_w = W / 2 / (k * COSLAT) + 2
    half_h = H / 2 / k + 2
    return not (bmax[0] < clon - half_w or bmin[0] > clon + half_w or
                bmax[1] < clat - half_h or bmin[1] > clat + half_h)


def layers(cam, only=None, width=1.4):
    """Return (land fill, border lines) as SS-resolution L images; only=iso limits to one country."""
    size = (W * SS, H * SS)
    fill, line = Image.new("L", size, 0), Image.new("L", size, 0)
    df, dl = ImageDraw.Draw(fill), ImageDraw.Draw(line)
    for iso, rings, bmin, bmax in countries:
        if only and iso != only:
            continue
        if not visible(bmin, bmax, cam):
            continue
        for r in rings:
            xy = [tuple(p) for p in project(r, cam)]
            df.polygon(xy, fill=255)
            dl.line(xy + [xy[0]], fill=255, width=max(1, int(width * SS)), joint="curve")
    return fill, line


def as_f(img, blur=0):
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(img, np.float32)[..., None] / 255


def background():
    yy = np.linspace(0, 1, H * SS, dtype=np.float32)[:, None, None]
    top, bot = np.array([5, 12, 30], np.float32), np.array([10, 27, 62], np.float32)
    return np.broadcast_to(top * (1 - yy) + bot * yy, (H * SS, W * SS, 3)).copy()


def downsample_save(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS).save(path)


LAND = np.array([22, 46, 98], np.float32)
BORDER = np.array([120, 175, 240], np.float32)
HILITE = np.array([60, 140, 235], np.float32)
GLOW = np.array([70, 160, 255], np.float32)
ROUTE = np.array([170, 222, 255], np.float32)


# ------------------------------------------------------------------ boundaries
def frame_boundaries(t):
    # slow pull-out over South Asia / Middle East / East Africa
    z = 16.5 - 2.0 * ease(t / DUR)
    cam = (66.0, 27.0, z)
    fill, line = layers(cam, width=1.6)
    img = background()
    land = as_f(fill)
    img = img * (1 - land) + LAND * land
    # soft light on the land, grows a little as the borders go
    p = ease((t - 0.25) / 0.65)
    img += as_f(fill, 24 * SS) * GLOW * (0.05 + 0.08 * p)
    # coastline stays: edge of the merged land
    coast = as_f(fill) - as_f(fill.filter(ImageFilter.MinFilter(3)))
    img = img * (1 - coast * 0.6) + BORDER * coast * 0.6
    # internal borders dissolve in a wave that runs outward from India
    yy, xx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
    cx, cy = lon_lat_to_px(78.0, 22.0, cam)
    r = np.hypot(xx - cx, yy - cy) / (H * SS * 0.6)
    wave = ease((t - 0.18) / 0.72)
    fade = np.clip((r - wave * 1.4) / 0.25 + 1, 0, 1)[..., None]   # 1 = border still there
    border = as_f(line) * fade
    img += as_f(line, 5 * SS) * fade * GLOW * 0.35
    img = img * (1 - border * 0.85) + BORDER * border * 0.85
    return img


# ------------------------------------------------------------------ route
def arc_points(a, b, cam, n=80, lift=0.22):
    pa, pb = lon_lat_to_px(*a, cam), lon_lat_to_px(*b, cam)
    d = pb - pa
    normal = np.array([d[1], -d[0]])
    if normal[1] > 0:            # bulge upward on screen
        normal = -normal
    s = np.linspace(0, 1, n)[:, None]
    return pa + d * s + normal * lift * np.sin(np.pi * s)


def frame_route(t):
    # camera: start close on India, pull out and drift toward the destination
    pan = ease((t - 0.15) / 1.4)
    clon = 72 + (49 - 72) * pan
    clat = 21 + (33 - 21) * pan
    k = 30 - 18 * pan
    cam = (clon, clat, k)
    fill, line = layers(cam, width=1.0)
    img = background()
    land = as_f(fill)
    img = img * (1 - land) + LAND * land
    lines = as_f(line)
    img = img * (1 - lines * 0.35) + BORDER * lines * 0.35

    def light(iso, amount):
        if amount <= 0:
            return
        nonlocal img
        f, l = layers(cam, only=iso, width=1.6)
        img += as_f(f, 26 * SS) * GLOW * 0.45 * amount
        m = as_f(f) * amount
        img = img * (1 - m) + HILITE * m
        lm = as_f(l) * amount
        img = img * (1 - lm) + ROUTE * lm

    light(ORIGIN[0], ease_out(t / 0.35))
    prog = ease((t - 0.3) / 1.15)
    light(DEST[0], ease_out((t - 1.35) / 0.35))

    # route arc
    pts = arc_points(ORIGIN[1], DEST[1], cam)
    route = Image.new("L", (W * SS, H * SS), 0)
    dr = ImageDraw.Draw(route)
    m = max(2, int(len(pts) * prog))
    if prog > 0:
        dr.line([tuple(p) for p in pts[:m]], fill=255, width=3 * SS, joint="curve")
    nodes = Image.new("L", (W * SS, H * SS), 0)
    dn = ImageDraw.Draw(nodes)
    ox, oy = pts[0]
    r0 = 9 * SS
    dn.ellipse([ox - r0, oy - r0, ox + r0, oy + r0], fill=255)
    if 0 < prog < 1:
        hx, hy = pts[m - 1]
        dn.ellipse([hx - 7 * SS, hy - 7 * SS, hx + 7 * SS, hy + 7 * SS], fill=255)
    arrive = ease_out((t - 1.35) / 0.3)
    if arrive > 0:
        dx, dy = pts[-1]
        dn.ellipse([dx - r0, dy - r0, dx + r0, dy + r0], fill=int(255 * arrive))
        # one expanding ring on arrival
        rr = (12 + 60 * ease_out((t - 1.38) / 0.6)) * SS
        ring_a = int(200 * (1 - ease((t - 1.38) / 0.6)))
        if ring_a > 0:
            dn.ellipse([dx - rr, dy - rr, dx + rr, dy + rr], outline=ring_a, width=2 * SS)
    img += as_f(route, 10 * SS) * GLOW * 1.2 + as_f(nodes, 14 * SS) * GLOW * 1.6
    rm = as_f(route)
    img = img * (1 - rm) + ROUTE * rm
    nm = as_f(nodes)
    img = img * (1 - nm) + 255 * nm
    return img


# ------------------------------------------------------------------ render
frames = os.path.splitext(OUT)[0] + "_frames"
os.makedirs(frames, exist_ok=True)
fn = {"boundaries": frame_boundaries, "route": frame_route}[MODE]
n = int(round(DUR * FPS))
for i in range(n):
    downsample_save(fn(i / FPS), f"{frames}/{i:04d}.png")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{frames}/%04d.png",
                "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", OUT], check=True)
print("wrote", OUT, n, "frames")
