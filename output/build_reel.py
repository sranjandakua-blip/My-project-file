"""Build the Bluewind Exports intro reel: cuts, punch-ins, grade, audio match, minimal captions."""
import subprocess, sys, os

ROOT = sys.argv[1]
RAW = os.path.join(ROOT, "raw")
OUT = sys.argv[2]
W, H, FPS = 1080, 1920, 30
TARGET_LUFS = -16.0

# (clip, src_in, src_out, zoom)  -- zoom alternation hides jump cuts
SEGMENTS = [
    ("IMG_5599", 0.97, 2.76, 1.00),
    ("IMG_5599", 3.06, 4.22, 1.10),
    ("IMG_5599", 4.56, 5.48, 1.00),
    ("IMG_5599", 5.76, 7.16, 1.10),
    ("IMG_5623", 0.00, 4.82, 1.00),
    ("IMG_5623", 4.82, 8.93, 1.08),
    ("IMG_5623", 9.13, 10.42, 1.18),
    ("IMG_5687", 1.50, 6.83, 1.00),
    ("IMG_5687", 7.07, 8.72, 1.10),
    ("IMG_5691", 0.00, 0.77, 1.00),
    ("IMG_5691", 1.15, 4.36, 1.10),
    ("IMG_5698", 0.70, 4.08, 1.00),
    ("IMG_5641", 0.97, 3.95, 1.00),
]

LUFS = {"IMG_5599": -30.6, "IMG_5623": -27.7, "IMG_5641": -28.4,
        "IMG_5687": -24.3, "IMG_5691": -24.0, "IMG_5698": -24.0}

# captions: (clip, src_start, src_end, text)   -- text follows what is actually spoken
CAPS = [
    ("IMG_5599", 1.05, 1.80, "Aaj ke time mein"),
    ("IMG_5599", 1.80, 2.67, "business ki"),
    ("IMG_5599", 3.14, 4.14, "koi boundaries nahi hoti"),
    ("IMG_5599", 4.64, 5.41, "opportunities"),
    ("IMG_5599", 5.83, 7.05, "duniya ke har kone mein hain"),
    ("IMG_5623", 0.02, 1.80, "Lekin in opportunities tak"),
    ("IMG_5623", 1.80, 2.75, "pahunchne ke liye"),
    ("IMG_5623", 3.13, 4.14, "sirf ek achhe product"),
    ("IMG_5623", 4.14, 4.80, "ki nahi"),
    ("IMG_5623", 4.86, 6.12, "balki right connections"),
    ("IMG_5623", 6.48, 7.94, "quality aur trust ki bhi"),
    ("IMG_5623", 7.94, 8.90, "zaroorat hoti hai"),
    ("IMG_5623", 9.20, 10.30, "Aur yahi humara kaam"),
    ("IMG_5687", 1.55, 2.48, "Sourcing se lekar"),
    ("IMG_5687", 2.48, 3.98, "international shipments tak"),
    ("IMG_5687", 4.12, 5.56, "hum log yahi ensure karte hain"),
    ("IMG_5687", 5.56, 6.78, "ki business smoothly"),
    ("IMG_5687", 7.12, 8.60, "aur efficiently move kare"),
    ("IMG_5691", 0.02, 0.74, "Humara focus"),
    ("IMG_5691", 1.20, 1.78, "sirf products ko"),
    ("IMG_5691", 1.78, 2.50, "ek country se"),
    ("IMG_5691", 2.54, 3.18, "doosri country tak"),
    ("IMG_5691", 3.18, 4.30, "pahunchana hi nahi hai"),
    ("IMG_5698", 0.76, 1.54, "balki business ko"),
    ("IMG_5698", 1.54, 2.90, "naye markets aur opportunities"),
    ("IMG_5698", 2.90, 4.00, "se connect karna hai"),
    ("IMG_5641", 1.04, 2.48, "So, welcome to our company"),
    ("IMG_5641", 2.48, 3.95, "{\\b1\\fsp6}BLUEWIND EXPORTS"),
]


def src_to_out(clip, t):
    """Map a source timestamp to the output timeline (None if it falls in a cut)."""
    acc = 0.0
    for c, a, b, _ in SEGMENTS:
        if c == clip and a - 1e-6 <= t <= b + 1e-6:
            return acc + (t - a)
        acc += b - a
    return None


def nearest_out(clip, t, prefer_after=True):
    o = src_to_out(clip, t)
    if o is not None:
        return o
    # inside a trimmed gap: snap to the next (or previous) kept segment edge
    acc = 0.0
    best = None
    for c, a, b, _ in SEGMENTS:
        if c == clip:
            if prefer_after and a >= t:
                return acc
            if not prefer_after and b <= t:
                best = acc + (b - a)
        acc += b - a
    return best


def ts(x):
    cs = int(round(x * 100))
    return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"


def write_ass(path):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Medium,50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,0.5,0,1,0,2,2,80,80,560,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    outs = []
    for clip, s, e, text in CAPS:
        a = nearest_out(clip, s, True)
        b = nearest_out(clip, e, False)
        outs.append([a, b, text])
    # hold each caption until the next one starts if the gap is short (no flicker)
    for i in range(len(outs) - 1):
        gap = outs[i + 1][0] - outs[i][1]
        if 0 < gap < 0.45:
            outs[i][1] = outs[i + 1][0]
    for a, b, text in outs:
        glow = "{\\fad(90,60)\\1c&H000000&\\3c&H000000&\\bord6\\shad0\\blur10\\1a&H70&\\3a&H90&}"
        fx = "{\\fad(90,60)\\blur0.6}"
        lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{glow}{text}")
        lines.append(f"Dialogue: 1,{ts(a)},{ts(b)},Cap,,0,0,0,,{fx}{text}")
    open(path, "w").write(head + "\n".join(lines) + "\n")


def build():
    ass = os.path.join(ROOT, "captions.ass")
    write_ass(ass)
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y"]
    fc = []
    for i, (clip, a, b, z) in enumerate(SEGMENTS):
        cmd += ["-ss", f"{a:.3f}", "-t", f"{b-a:.3f}", "-i", os.path.join(RAW, clip + ".mov")]
        zw, zh = int(round(W * z / 2) * 2), int(round(H * z / 2) * 2)
        cy = int((zh - H) * 0.38)  # bias crop upward so faces stay in frame
        fc.append(
            f"[{i}:v]scale={zw}:{zh}:flags=lanczos,crop={W}:{H}:(iw-{W})/2:{cy},"
            f"fps={FPS},setsar=1,format=yuv420p"
            + (f",fade=t=out:st={b-a-0.30:.3f}:d=0.30" if i == len(SEGMENTS) - 1 else "") + f"[v{i}]")
        gain = TARGET_LUFS - LUFS[clip]
        dur = b - a
        fc.append(
            f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain:.1f}dB,"
            f"afade=t=in:d=0.012,afade=t=out:st={dur-(0.35 if i == len(SEGMENTS) - 1 else 0.015):.3f}:d={0.35 if i == len(SEGMENTS) - 1 else 0.015}[a{i}]")
    n = len(SEGMENTS)
    total = sum(round((b - a) * FPS) for _, a, b, _ in SEGMENTS) / FPS
    fc.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    fc.append(
        "[vc]eq=contrast=1.04:saturation=0.94:gamma=0.99,"
        "vignette=angle=PI/5:mode=forward,"
        f"ass={ass}:fontsdir=/usr/share/fonts[vout]")
    fc.append(
        "[ac]highpass=f=80,afftdn=nr=8:nf=-45,"
        "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=1,"
        "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[aout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
    print(f"segments={n} total={total:.2f}s")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    build()
