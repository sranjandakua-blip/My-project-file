"""Bluewind Exports intro reel, v3 — styled after the reference reel:
full-bleed 9:16 B-roll on most lines, two-tier keyword captions (kept small, white only),
music bed with ducking, whooshes on B-roll cuts, soft clicks on keywords, logo-style end card."""
import subprocess, sys, os, wave
import numpy as np

ROOT = sys.argv[1]
OUT = sys.argv[2]
RAW = os.path.join(ROOT, "raw")
CM = os.path.join(ROOT, "stock", "cm")
SFX = os.path.join(ROOT, "stock", "sfx")
MUSIC = os.path.join(ROOT, "stock", "music", "606.mp3")   # Mixkit "Drawing the Sky"
MUSIC_LIFT = 14.80                                          # where the track opens up
W, H, FPS = 1080, 1920, 30
TARGET_LUFS = -16.0
ENDCARD = 2.8

# ---------------------------------------------------------------- A-roll
SEGMENTS = [  # (clip, src_in, src_out, punch-in zoom)
    ("IMG_5599", 0.97, 2.76, 1.00),
    ("IMG_5599", 3.06, 4.22, 1.10),
    ("IMG_5599", 4.56, 5.48, 1.00),
    ("IMG_5599", 5.76, 7.16, 1.10),
    ("IMG_5623", 0.00, 4.82, 1.00),
    ("IMG_5623", 4.82, 8.93, 1.08),
    ("IMG_5623", 9.13, 10.20, 1.18),   # ends on "kaam", before the side glance
    ("IMG_5687", 1.50, 6.83, 1.00),
    ("IMG_5687", 7.07, 8.72, 1.10),
    ("IMG_5691", 0.00, 0.77, 1.00),
    ("IMG_5691", 1.15, 4.36, 1.10),
    ("IMG_5698", 0.70, 4.08, 1.00),
    ("IMG_5641", 0.97, 3.95, 1.00),
]
LUFS = {"IMG_5599": -30.6, "IMG_5623": -27.7, "IMG_5641": -28.4,
        "IMG_5687": -24.3, "IMG_5691": -24.0, "IMG_5698": -24.0}

# ---------------------------------------------------------------- B-roll (full-bleed)
# (clip, src_from, src_to, file, file_offset, crop_x 0..1)  — anchored to the spoken words
BROLL = [
    ("IMG_5599", 3.14, 4.14, "c09_533", 1.0, 0.50),   # koi boundaries nahi hoti
    ("IMG_5599", 4.56, 5.41, "c06_91", 0.5, 0.45),    # opportunities
    ("IMG_5599", 5.76, 7.05, "c06_23", 0.5, 0.20),    # duniya ke har kone mein hain
    ("IMG_5623", 3.13, 4.80, "c05_36", 4.0, 0.50),    # sirf ek achhe product ki nahi -> goods on the move
    ("IMG_5623", 4.86, 6.12, "gfx_connections", 0.12, 0.50),  # balki right connections
                                                      # -> original motion graphic: trade routes fanning out
    ("IMG_5623", 6.48, 7.94, "d1_60", 4.90, 0.76),    # quality aur trust ki bhi -> documents being checked & signed
    ("IMG_5623", 7.94, 9.50, "d1_60", 13.0, 0.50),    # zaroorat hoti hai / Aur yahi -> cargo being strapped down
                                                      # (also covers a look-down)
    ("IMG_5687", 2.40, 3.98, "c04_166", 1.0, 0.40),   # international shipments tak
    ("IMG_5687", 5.56, 6.78, "c05_25", 1.0, 0.40),    # ki business smoothly
    ("IMG_5687", 7.12, 8.62, "c06_50", 0.5, 0.40),    # aur frequently move kare -> straddle carrier moving boxes
    ("IMG_5691", 1.15, 2.50, "c08_1", 0.5, 0.52),     # sirf products ko ek country se
    ("IMG_5691", 2.50, 3.18, "c07_19", 1.0, 0.50),    # doosri country tak
    ("IMG_5698", 1.54, 2.90, "c05_36", 0.3, 0.35),    # naye markets aur opportunities
    ("IMG_5698", 2.90, 4.00, "c15_40", 1.0, 0.45),    # se connect karna hai
]
ENDCARD_CLIP = ("c06_6", 0.5, 0.15)

# ---------------------------------------------------------------- captions
# "pre|KEY|post" → small line above, keyword line, small line below.  Plain text → one small line.
CAPS = [
    ("IMG_5599", 1.05, 1.80, "Aaj ke time mein"),
    ("IMG_5599", 1.80, 2.67, "business ki"),
    ("IMG_5599", 3.14, 4.14, "koi|BOUNDARIES|nahi hoti"),
    ("IMG_5599", 4.64, 5.41, "|OPPORTUNITIES|"),
    ("IMG_5599", 5.83, 7.05, "duniya ke|HAR KONE|mein hain"),
    ("IMG_5623", 0.02, 1.80, "Lekin in opportunities tak"),
    ("IMG_5623", 1.80, 2.75, "pahunchne ke liye"),
    ("IMG_5623", 3.13, 4.80, "sirf ek achhe|PRODUCT|ki nahi"),
    ("IMG_5623", 4.86, 6.12, "balki right|CONNECTIONS|"),
    ("IMG_5623", 6.48, 7.94, "|QUALITY aur TRUST|ki bhi"),
    ("IMG_5623", 7.94, 8.90, "zaroorat hoti hai"),
    ("IMG_5623", 9.20, 10.30, "Aur yahi humara|KAAM|"),
    ("IMG_5687", 1.55, 2.48, "|SOURCING|se lekar"),
    ("IMG_5687", 2.48, 3.98, "international|SHIPMENTS|tak"),
    ("IMG_5687", 4.12, 5.56, "hum log yahi ensure karte hain"),
    ("IMG_5687", 5.56, 6.78, "ki business|SMOOTHLY|"),
    ("IMG_5687", 7.12, 8.60, "aur|FREQUENTLY|move kare"),
    ("IMG_5691", 0.02, 0.74, "Humara focus"),
    ("IMG_5691", 1.20, 2.50, "sirf products ko|EK COUNTRY|se"),
    ("IMG_5691", 2.54, 3.18, "|DOOSRI COUNTRY|tak"),
    ("IMG_5691", 3.18, 4.30, "pahunchana hi nahi hai"),
    ("IMG_5698", 0.76, 1.54, "balki business ko"),
    ("IMG_5698", 1.54, 2.90, "naye|MARKETS|aur opportunities"),
    ("IMG_5698", 2.90, 4.00, "se|CONNECT|karna hai"),
    ("IMG_5641", 1.04, 2.48, "So, welcome to our company"),
    ("IMG_5641", 2.48, 3.95, "|BLUEWIND EXPORTS|"),
]

# On these clips her head sits where the captions normally go, so captions that play over her
# (not over B-roll) move up into the space above her head.
CAP_Y_DEFAULT = 1330
CAP_Y_FACE = {"IMG_5691": 880, "IMG_5698": 820}

# caption sizes (1080-wide canvas) — deliberately small, white only
SMALL, KEY, KEY_TRACK = 50, 74, 3


def qd(a, b):
    return round((b - a) * FPS) / FPS


def src_to_out(clip, t):
    acc = 0.0
    for c, a, b, _ in SEGMENTS:
        if c == clip and a - 1e-6 <= t <= b + 1e-6:
            return acc + min(t - a, qd(a, b))
        acc += qd(a, b)
    return None


def nearest_out(clip, t, prefer_after=True):
    o = src_to_out(clip, t)
    if o is not None:
        return o
    acc, best = 0.0, None
    for c, a, b, _ in SEGMENTS:
        if c == clip:
            if prefer_after and a >= t:
                return acc
            if not prefer_after and b <= t:
                best = acc + qd(a, b)
        acc += qd(a, b)
    return best


AROLL_LEN = sum(qd(a, b) for _, a, b, _ in SEGMENTS)
TOTAL = AROLL_LEN + ENDCARD


def ts(x):
    cs = int(round(x * 100))
    return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"


def cap_text(text):
    """Build ASS text for plain or pre|KEY|post captions. Returns (text, is_key)."""
    if "|" not in text:
        return f"{{\\fs{SMALL}\\fnInter Medium}}{text}", False
    pre, key, post = text.split("|")
    parts = []
    if pre:
        parts.append(f"{{\\fs{SMALL}\\fnInter\\fsp0\\alpha&H18&}}{pre}")
    parts.append(f"{{\\fs{KEY}\\fnInter SemiBold\\fsp{KEY_TRACK}\\alpha&H00&"
                 f"\\fscx94\\fscy94\\t(0,180,\\fscx100\\fscy100)}}{key}")
    if post:
        parts.append(f"{{\\fs{SMALL}\\fnInter\\fsp0\\alpha&H18&\\fscx100\\fscy100}}{post}")
    return "\\N".join(parts), True


def caption_events():
    outs = []
    for clip, s, e, text in CAPS:
        outs.append([nearest_out(clip, s, True), nearest_out(clip, e, False), text, clip])
    for i in range(len(outs) - 1):
        gap = outs[i + 1][0] - outs[i][1]
        if 0 < gap < 0.45:
            outs[i][1] = outs[i + 1][0]
    return outs


def caption_y(a, b, clip):
    """Default height over B-roll; above her head when the caption mostly plays over her."""
    cover = sum(max(0.0, min(b, t1) - max(a, t0)) for t0, t1 in broll_times())
    if cover >= 0.5 * (b - a):
        return CAP_Y_DEFAULT
    return CAP_Y_FACE.get(clip, CAP_Y_DEFAULT)


def write_ass(path):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Medium,{SMALL},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,80,80,0,1
"""
    ev = ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for a, b, text, clip in caption_events():
        y = caption_y(a, b, clip)
        body, _ = cap_text(text)
        mv = f"\\move(540,{y+10},540,{y},0,160)"
        glow = f"{{\\an5{mv}\\fad(110,70)\\1c&H000000&\\3c&H000000&\\bord9\\blur14\\1a&H6A&\\3a&H8C&}}"
        fx = f"{{\\an5{mv}\\fad(110,70)\\blur0.5}}"
        # glow layer must not inherit per-part alpha overrides that would make it opaque
        glow_body = body.replace("\\alpha&H18&", "").replace("\\alpha&H00&", "")
        ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{glow}{glow_body}")
        ev.append(f"Dialogue: 1,{ts(a)},{ts(b)},Cap,,0,0,0,,{fx}{body}")
    # end card title
    t0 = AROLL_LEN + 0.25
    ev.append(f"Dialogue: 0,{ts(t0)},{ts(TOTAL)},Cap,,0,0,0,,{{\\an5\\pos(540,1415)\\fad(250,0)\\p1\\1c&H000000&\\alpha&H80&\\bord0\\blur40}}"
              "m -470 -130 l 470 -130 l 470 130 l -470 130{\\p0}")
    ev.append(f"Dialogue: 1,{ts(t0)},{ts(TOTAL)},Cap,,0,0,0,,{{\\an5\\pos(540,1385)\\fad(250,0)"
              f"\\fnInter SemiBold\\fs{KEY-4}\\fsp8\\fscx92\\fscy92\\t(0,400,\\fscx100\\fscy100)}}BLUEWIND EXPORTS")
    ev.append(f"Dialogue: 1,{ts(t0+0.35)},{ts(TOTAL)},Cap,,0,0,0,,{{\\an5\\pos(540,1478)\\fad(300,0)"
              f"\\fnInter\\fs38\\fsp3\\alpha&H30&}}SOURCING  ·  INTERNATIONAL SHIPMENTS")
    ev.append(f"Dialogue: 0,{ts(t0+0.15)},{ts(TOTAL)},Cap,,0,0,0,,{{\\an5\\pos(540,1432)\\fad(300,0)"
              f"\\p1\\1c&HFFFFFF&\\alpha&H70&\\bord0}}m -80 0 l 80 0 l 80 2 l -80 2{{\\p0}}")
    open(path, "w").write(head + "\n".join(ev) + "\n")


# ---------------------------------------------------------------- SFX helpers
def load_mono(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "48000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


SFX_INFO = {}


def sfx_info(sid):
    if sid not in SFX_INFO:
        x = load_mono(os.path.join(SFX, f"{sid}.mp3"))
        env = np.convolve(np.abs(x), np.ones(480) / 480, mode="same")
        SFX_INFO[sid] = (float(np.argmax(env)) / 48000, float(20 * np.log10(np.max(np.abs(x)) + 1e-9)), len(x) / 48000)
    return SFX_INFO[sid]


MAX_GAP = 0.6


def broll_times():
    """Output-time (t0, t1) per B-roll; a short A-roll gap between two inserts is closed
    by extending the earlier insert up to the next one."""
    tt = [[nearest_out(c, s0, True), nearest_out(c, s1, False)] for c, s0, s1, *_ in BROLL]
    for i in range(len(tt) - 1):
        gap = tt[i + 1][0] - tt[i][1]
        if 0 <= gap < MAX_GAP:
            tt[i][1] = tt[i + 1][0]
    # a B-roll that ends just short of an A-roll cut would leave a sliver of the old shot
    # before the cut: run the B-roll on up to the cut instead
    cuts, acc = [], 0.0
    for _, a, b, _ in SEGMENTS:
        acc += qd(a, b)
        cuts.append(acc)
    for i, (t0, t1) in enumerate(tt):
        nxt = min((c for c in cuts if c >= t1 - 1e-6), default=None)
        if nxt is not None and nxt - t1 < MAX_GAP and (i + 1 == len(tt) or tt[i + 1][0] >= nxt - 1e-6):
            tt[i][1] = nxt
    return tt


def sfx_plan():
    """List of (sfx_id, start_time, peak_dBFS, max_len)."""
    plan = []
    whooshes = ["1492", "1490", "1461", "1471", "3115", "175", "166"]
    bro_starts = []
    for k, (t0, _t1) in enumerate(broll_times()):
        bro_starts.append(t0)
        sid = whooshes[k % len(whooshes)]
        pk, _, _ = sfx_info(sid)
        plan.append((sid, t0 - pk, -17.0, 1.2))       # whoosh peak lands on the cut
    # soft click on keyword captions that are not already on a B-roll cut
    clicks = ["2568", "1117"]
    n = 0
    for a, b, text, _clip in caption_events():
        if "|" in text and all(abs(a - t) > 0.25 for t in bro_starts):
            plan.append((clicks[n % 2], a - 0.01, -24.0, 0.4)); n += 1
    plan.append(("2655", 0.0, -16.0, 1.0))                                  # hook hit
    cut = section_cut()
    pk, _, ln = sfx_info("2608")
    plan.append(("2608", cut - pk, -19.0, 1.2))                              # air-zoom into the lift
    pk, _, _ = sfx_info("2902")
    plan.append(("2902", AROLL_LEN + 0.05 - pk, -14.0, 6.0))                 # end-card impact on the cut
    return plan


def section_cut():
    acc = 0.0
    for c, a, b, _ in SEGMENTS:
        if c == "IMG_5687":
            return acc
        acc += qd(a, b)


# ---------------------------------------------------------------- build
def fullbleed_chain(inp, cx, dur, label, zoom_to=1.07):
    """Crop a landscape clip to 9:16 at horizontal position cx, slow push-in, grade to match."""
    return (f"[{inp}:v]fps={FPS},setsar=1,crop=ih*9/16:ih:(iw-ih*9/16)*{cx}:0,"
            f"scale={W}:{H}:flags=lanczos,"
            f"scale=w='{W}*(1+{zoom_to-1:.3f}*t/{dur:.3f})':h=-2:eval=frame:flags=bicubic,crop={W}:{H},"
            f"unsharp=5:5:0.35,eq=saturation=0.92:contrast=1.03,setsar=1,format=yuv420p[{label}]")


def build():
    ass = os.path.join(ROOT, "captions_v3.ass")
    write_ass(ass)
    cmd = ["ffmpeg", "-v", "error", "-stats", "-y"]
    fc, idx = [], 0
    n = len(SEGMENTS)
    for i, (clip, a, b, z) in enumerate(SEGMENTS):
        cmd += ["-ss", f"{a:.3f}", "-t", f"{b-a+0.15:.3f}", "-i", os.path.join(RAW, clip + ".mov")]
        zw, zh = int(round(W * z / 2) * 2), int(round(H * z / 2) * 2)
        cy = int((zh - H) * 0.38)
        nf = round((b - a) * FPS)
        fc.append(f"[{idx}:v]scale={zw}:{zh}:flags=lanczos,crop={W}:{H}:(iw-{W})/2:{cy},fps={FPS},"
                  f"tpad=stop_mode=clone:stop_duration=0.2,trim=end_frame={nf},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{i}]")
        gain = TARGET_LUFS - LUFS[clip]
        d = qd(a, b)
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=end={d:.4f},"
                  f"asetpts=PTS-STARTPTS,volume={gain:.1f}dB,afade=t=in:d=0.012,afade=t=out:st={d-0.015:.3f}:d=0.015[a{i}]")
        idx += 1
    # end card video + silence
    ec, off, cx = ENDCARD_CLIP
    cmd += ["-ss", f"{off}", "-t", f"{ENDCARD+0.3}", "-i", os.path.join(CM, ec + ".mp4")]
    fc.append(fullbleed_chain(idx, cx, ENDCARD, "ecv0", 1.10))
    fc.append(f"[ecv0]trim=end_frame={round(ENDCARD*FPS)},setpts=PTS-STARTPTS,"
              f"eq=brightness=-0.13:saturation=0.85,fade=t=in:d=0.25,fade=t=out:st={ENDCARD-0.45:.2f}:d=0.45[ecv]")
    fc.append(f"anullsrc=r=48000:cl=stereo,atrim=end={ENDCARD:.3f}[eca]")
    idx += 1
    # video and audio are joined separately: a joint concat pads a segment out to its longest
    # stream, which slipped a frame of gap in after some 24fps clips and threw the B-roll cuts
    # off by one frame. Frames are renumbered so the timeline is exactly frame / FPS.
    fc.append("".join(f"[v{i}]" for i in range(n)) + "[ecv]" + f"concat=n={n+1}:v=1:a=0,setpts=N/({FPS}*TB)[vc0]")
    fc.append("".join(f"[a{i}]" for i in range(n)) + "[eca]" + f"concat=n={n+1}:v=0:a=1[vo_raw]")

    # B-roll overlays
    last = "vc0"
    for k, ((clip, s0, s1, f, off, cx), (t0, t1)) in enumerate(zip(BROLL, broll_times())):
        d = t1 - t0
        cmd += ["-ss", f"{off:.3f}", "-t", f"{d+0.3:.3f}", "-i", os.path.join(CM, f + ".mp4")]
        fc.append(fullbleed_chain(idx, cx, d, f"bf{k}"))
        fc.append(f"[bf{k}]setpts=PTS-STARTPTS+{t0:.4f}/TB[br{k}]")
        fc.append(f"[{last}][br{k}]overlay=enable='between(t,{t0:.4f},{t1-0.001:.4f})':eof_action=pass[ov{k}]")
        last = f"ov{k}"
        idx += 1
    fc.append(f"[{last}]eq=contrast=1.04:saturation=0.95:gamma=0.99,vignette=angle=PI/5:mode=forward,"
              f"ass={ass}:fontsdir=/usr/share/fonts[vout]")

    # voice
    fc.append("[vo_raw]highpass=f=80,afftdn=nr=8:nf=-45,"
              "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=120:makeup=1,"
              "loudnorm=I=-16:TP=-2:LRA=9,aresample=48000,asplit=2[vo][vokey]")
    # music: lift lands on the cut into the container-yard section
    cut = section_cut()
    moff = MUSIC_LIFT - cut
    m_in = ["-ss", f"{max(moff,0):.3f}"] if moff >= 0 else []
    cmd += m_in + ["-i", MUSIC]
    delay = int(max(-moff, 0) * 1000)
    fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={delay}|{delay},"
              f"atrim=end={TOTAL:.3f},volume=-15dB,"
              f"afade=t=in:d=0.6,afade=t=out:st={TOTAL-1.6:.3f}:d=1.6[mus0]")
    fc.append("[mus0][vokey]sidechaincompress=threshold=0.04:ratio=6:attack=25:release=350:makeup=1[mus1]")
    # bring the bed up on the end card where there is no voice
    fc.append(f"[mus1]volume='if(gte(t,{AROLL_LEN-0.2:.2f}),1.8,1)':eval=frame[mus]")
    idx += 1
    # SFX
    sfx_labels = []
    for j, (sid, st, peak_db, maxlen) in enumerate(sfx_plan()):
        st = max(st, 0.0)
        _, pk_db, ln = sfx_info(sid)
        g = peak_db - pk_db
        cmd += ["-i", os.path.join(SFX, f"{sid}.mp3")]
        ms = int(st * 1000)
        fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=end={min(ln,maxlen):.3f},"
                  f"afade=t=out:st={max(min(ln,maxlen)-0.15,0):.3f}:d=0.15,volume={g:.1f}dB,"
                  f"adelay={ms}|{ms}[sx{j}]")
        sfx_labels.append(f"[sx{j}]")
        idx += 1
    fc.append("".join(sfx_labels) + f"amix=inputs={len(sfx_labels)}:normalize=0:duration=longest,"
              f"atrim=end={TOTAL:.3f}[sfx]")
    fc.append("[vo][mus][sfx]amix=inputs=3:normalize=0:duration=first,"
              "alimiter=limit=0.89:attack=3:release=60,loudnorm=I=-14:TP=-1.5:LRA=10,aresample=48000[aout]")

    cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT]
    print(f"A-roll {AROLL_LEN:.2f}s + end card {ENDCARD}s = {TOTAL:.2f}s; inputs={idx}; music offset {moff:+.2f}s")
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    build()
