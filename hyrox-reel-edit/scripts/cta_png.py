#!/usr/bin/env python3
"""Render the centred HYROX / <CITY> CTA as a transparent 1080x1920 PNG.
usage: cta_png.py out.png ["KUALA LUMPUR"] ["HYROX"]
The top word is sized so its ink width equals the city line exactly (left/right edges aligned)."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920
BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
MED = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"

def layout(text, font, track):
    """return list of (char, x) and ink bbox (x0,y0,x1,y1) at origin"""
    x, items, x0, x1, y0, y1 = 0, [], 1e9, -1e9, 1e9, -1e9
    for ch in text:
        if ch != " ":
            b = font.getbbox(ch)
            x0, x1 = min(x0, x + b[0]), max(x1, x + b[2]); y0, y1 = min(y0, b[1]), max(y1, b[3])
        items.append((ch, x))
        x += font.getlength(ch) + track
    return items, (x0, y0, x1, y1)

def draw_line(d, items, bbox, font, cx, top, fill):
    ox = cx - (bbox[0] + bbox[2]) / 2
    oy = top - bbox[1]
    for ch, x in items:
        if ch != " ":
            d.text((ox + x, oy), ch, font=font, fill=fill)

SUB = (sys.argv[2] if len(sys.argv) > 2 else "KUALA LUMPUR").upper()
TOP = (sys.argv[3] if len(sys.argv) > 3 else "HYROX").upper()
sub_size = 58 if len(SUB) <= 14 else int(58 * 14 / len(SUB))
fs = ImageFont.truetype(MED, sub_size)
s_items, s_bb = layout(SUB, fs, sub_size * 0.32)
target = s_bb[2] - s_bb[0]
lo, hi = 60, 400
for _ in range(40):
    mid = (lo + hi) / 2
    fh = ImageFont.truetype(BOLD, int(round(mid)))
    h_items, h_bb = layout(TOP, fh, mid * 0.22)
    if h_bb[2] - h_bb[0] > target: hi = mid
    else: lo = mid
size = int(round(lo))
fh = ImageFont.truetype(BOLD, size)
# fine-tune tracking so widths match to the pixel
track = size * 0.22
for _ in range(60):
    h_items, h_bb = layout(TOP, fh, track)
    diff = target - (h_bb[2] - h_bb[0])
    if abs(diff) < 0.5: break
    track += diff / 4
hh, sh = h_bb[3] - h_bb[1], s_bb[3] - s_bb[1]
gap = 46
top = H / 2 - (hh + gap + sh) / 2 - 40
txt = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(txt)
draw_line(d, h_items, h_bb, fh, W / 2, top, 255)
draw_line(d, s_items, s_bb, fs, W / 2, top + hh + gap, 235)
shadow = txt.filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * 0.55))
out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
out.paste((0, 0, 0, 255), (0, 5), shadow)
white = Image.new("RGBA", (W, H), (255, 255, 255, 255))
out = Image.composite(white, out, txt)
out.save(sys.argv[1])
print(f"HYROX {size}px track {track:.1f}; width {h_bb[2]-h_bb[0]:.1f} vs KL {target:.1f}; "
      f"x {W/2-target/2:.0f}-{W/2+target/2:.0f}")
