#!/usr/bin/env python3
"""Render a beat-synced 9:16 HYROX reel from an EDL json.

EDL:
{
  "out": "build/female.mp4",
  "music": "mus3/female.wav", "beats": "mus3/female_beats.json", "b0": 60,   # music starts at beat index b0
  "pre": 0.0,               # seconds of music before beat b0 (lead-in), shot 0 starts at music time beats[b0]-pre
  "fade_out": 1.5,
  "shots": [
    {"c": "612", "in": 3.0, "b": 4, "sp": [[0,1],[1,1]], "look": "color", "z": [1.0,1.06], "y": 0.5, "x": 0.5, "flash": 0}
  ],
  "end": {"b": 6, "title": "HYROX", "sub": "KUALA LUMPUR"}
}
 c      clip number (C###)
 in     source in-point (s)
 b      length in beats (cuts land on tracked beats)
 sec    alternative to b: length in seconds (only for the first/last shots)
 sp     speed control points [u(0..1 of shot), speed]; speed 1 = real time, 0.25 = 4x slow-mo
 z      zoom start/end (1 = full frame)
 x,y    framing centre 0..1 inside the portrait frame when zoomed / for landscape clips
 look   color | bw
 flash  white flash at the cut (0..1 strength)
 stab   smoothing frames for a two-pass vidstab (e.g. 30) on handheld shots
 mblur  shutter motion blur on the FAST parts of a speed ramp (speed >= mb_thr, default 1.5):
        0..1 shutter (1 = 360 deg). The slow parts stay sharp (no blending).
 fit    photos only: [cx, cy, w] framing in the photo (centre 0..1, w = fraction of the photo
        width the 9:16 frame covers): line a photo up with the next/previous video for a match cut
"""
import json, math, os, subprocess, sys, glob

W, H, FPS = 1080, 1920, 25
RAW = None
# Per-job settings (set from the EDL in main()):
#   raw_dir    folder with the raw clips (default <edl dir>/raw)
#   clip_glob  pattern that turns a clip key into a file, e.g. "A_0021C{c}A*.MP4" (default: try
#              "*C{c}A*" then "*{c}*" over video files; must match exactly one file)
#   rotate     filter that makes the camera's sideways clips upright: "transpose=2" (KL Canon),
#              "transpose=1", "hflip,vflip" or "none" (already upright)
#   landscape  list of clip keys that are true landscape shots: not rotated, 9:16 centre-crop at x
LANDSCAPE = set()
CLIP_GLOB = None
ROTATE = "transpose=2"
VIDEO_EXT = (".mp4", ".mov", ".mxf", ".m4v", ".avi", ".mts")

G4 = "lut3d=file=/tmp/claude-0/s/385846606383/scratchpad/W/lut/aqpv.cube:interp=tetrahedral,curves=all='0/0.02 0.25/0.27 0.5/0.535 1/1'"
G4_LUT = G4
G_BODY = ("eq=contrast=1.12:brightness=-0.012,curves=all='0/0 0.08/0.055 0.5/0.5 0.92/0.95 1/1',"
          "vibrance=intensity=0.22")
NEAREST = False   # True: never blend frames (sharpest)
SHARP = "unsharp=5:5:0.9:5:5:0"
BW = ("hue=s=0,eq=contrast=1.32:brightness=-0.05,"
      "curves=all='0/0 0.2/0.09 0.55/0.5 1/0.96'")
FINISH = "vignette=angle=PI/7,noise=alls=2.5:allf=t"


def clip_path(c):
    c = str(c)
    pats = [CLIP_GLOB] if CLIP_GLOB else ["*C{c}A*", "*{c}*"]
    for pat in pats:
        g = sorted(x for x in glob.glob(os.path.join(RAW, pat.format(c=c)))
                   if x.lower().endswith(VIDEO_EXT) and not x.endswith(".part"))
        if len(g) == 1:
            return g[0]
        if len(g) > 1 and CLIP_GLOB:
            raise SystemExit(f"clip key {c!r} matches {len(g)} files with {pat}: {g[:3]}")
    raise SystemExit(f"clip key {c!r}: no unique file in {RAW} (set clip_glob in the EDL)")


def probe(p):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=r_frame_rate:format=duration", "-of", "json", p])
    j = json.loads(out)
    n, d = j["streams"][0]["r_frame_rate"].split("/")
    return float(n) / float(d), float(j["format"]["duration"])


def speed_at(sp, u):
    if u <= sp[0][0]:
        return sp[0][1]
    for (u0, s0), (u1, s1) in zip(sp, sp[1:]):
        if u <= u1:
            if u1 == u0:
                return s1
            k = (u - u0) / (u1 - u0)
            k = (1 - math.cos(math.pi * k)) / 2  # smooth ease
            return s0 + (s1 - s0) * k
    return sp[-1][1]


def time_map(sp, D, n=48):
    """list of (t_in, t_out) points; t_out in [0,D]"""
    pts = [(0.0, 0.0)]
    tin = 0.0
    steps = 400
    dt = D / steps
    for i in range(steps):
        u = (i + 0.5) / steps
        tin += speed_at(sp, u) * dt
        if (i + 1) % (steps // n) == 0:
            pts.append((tin, (i + 1) * dt))
    return pts


def fast_windows(sp, D, thr):
    """output-time intervals where the speed curve is >= thr"""
    out, a, steps = [], None, 200
    for i in range(steps + 1):
        u = i / steps
        f = speed_at(sp, u) >= thr
        if f and a is None:
            a = u * D
        if (not f or i == steps) and a is not None:
            out.append((max(0, a - 0.02), u * D + 0.02))
            a = None
    return out


def mblur_graph(s, sp, D, resamp, fmt="yuv422p10"):
    """split the retimed stream: sharp resample for slow parts, 200 fps + tmix (a real shutter)
    swapped in over the fast parts"""
    win = fast_windows(sp, D, s.get("mb_thr", 1.5))
    if not win:
        return resamp
    n = max(2, round(8 * float(s["mblur"])))
    en = "+".join(f"between(t\\,{a:.3f}\\,{b:.3f})" for a, b in win)
    return (f"split[mA][mB];[mA]{resamp}[m1];[mB]fps=200:round=near,tmix=frames={n},fps={FPS}:round=near[m2];"
            f"[m1][m2]overlay=format={fmt}:eof_action=pass:enable='{en}'")


def setpts_expr(pts):
    # piecewise linear map T(input) -> output seconds, nested ifs
    expr = None
    segs = list(zip(pts, pts[1:]))
    # build from the last segment backwards
    (a0, b0), (a1, b1) = segs[-1]
    k = (b1 - b0) / max(a1 - a0, 1e-6)
    expr = f"{b0:.5f}+(T-{a0:.5f})*{k:.5f}"
    for (a0, b0), (a1, b1) in reversed(segs[:-1]):
        k = (b1 - b0) / max(a1 - a0, 1e-6)
        expr = f"if(lt(T\\,{a1:.5f})\\,{b0:.5f}+(T-{a0:.5f})*{k:.5f}\\,{expr})"
    return expr


def ns_curve(s, D):
    """normal -> sudden slow (-> whip). drop time in seconds into the shot = s['_drop']"""
    pre = s.get("pre", 1.0)          # speed before the drop (real time)
    slow = s.get("slow", 0.25)        # slow-mo speed
    td = s["_drop"]
    tr = 0.16                        # 4-frame snap
    ud, ut = td / D, min((td + tr) / D, 0.98)
    pts = [[0, pre], [ud, pre], [ut, slow]]
    if s.get("whip"):
        uw = max(ut + 0.01, 1 - 0.16 / D)
        pts += [[uw, slow], [min(uw + 0.06 / D, 1), 5.0], [1, 5.0]]
    else:
        pts += [[1, slow]]
    return pts


def zoom_t(s, D):
    """zoom factor expression over the shot; "z_ease": "out" = fast snap that settles (punch),
    "in" = slow start that accelerates, default linear"""
    z0, z1 = s.get("z", [1.0, 1.0])
    u = f"min(t/{D:.4f}\\,1)"
    e = s.get("z_ease")
    if e == "out":
        u = f"(1-pow(1-{u}\\,3))"
    elif e == "in":
        u = f"pow({u}\\,3)"
    return f"({z0}+({z1}-{z0})*{u})"


def fx_chain(s, D):
    """intro effects, applied after the grade:
    mb_in / mb_out : {"dir": "h"|"v", "t": 0.12}  directional motion blur on the first / last frames
    invert         : seconds of inverted (negative) frames at the start, a glitch hit
    glow           : 0..1 bloom strength
    shake          : px amplitude of an impact shake that decays over the shot
    pulse          : n brightness pulses spread over the shot (strobe on the beat)
    (Style C "cinematic letterbox")
    echo           : 0..1 ghost trails on motion (lagfun decay), e.g. 0.82
    rgb            : px of red/blue channel split at the cut, decaying over ~0.25 s
    strobe         : n black flicker frames spread over the shot (film-gate flicker)
    bars           : letterbox: fraction of the height covered (top+bottom), e.g. 0.30,
                     or {"h": 0.30, "open": 0.4} = bars slide away over the last 0.4 s
                     (or {"h":..,"close":0.3} = slide in over the first 0.3 s)"""
    vf = []
    if s.get("echo"):
        vf.append(f"format=gbrp,lagfun=decay={float(s['echo']):.3f}")
    if s.get("rgb"):
        a = int(s["rgb"])
        # rgbashift takes constant shifts only: three decaying steps
        for k, (ta, tb) in enumerate(((0, 0.08), (0.08, 0.16), (0.16, 0.26))):
            sh = max(1, round(a * (1 - k / 3)))
            vf.append(f"rgbashift=rh={sh}:bh=-{sh}:enable='between(t\\,{ta}\\,{tb})'")
    for key, at_end in (("mb_in", False), ("mb_out", True)):
        m = s.get(key)
        if not m:
            continue
        m = m if isinstance(m, dict) else {}
        tt, hz, ks = m.get("t", 0.12), m.get("dir", "h") == "h", m.get("s", 1.0)
        for k, size in enumerate((44, 24, 10)):
            a, b = tt * k / 3, tt * (k + 1) / 3
            if at_end:
                a, b = D - tt * (3 - k) / 3, D - tt * (2 - k) / 3
                size = (10, 24, 44)[k]
            size = int(size * ks)
            sx, sy = (size, 1) if hz else (1, size)
            vf.append(f"avgblur=sizeX={sx}:sizeY={sy}:enable='between(t\\,{a:.3f}\\,{b:.3f})'")
    if s.get("invert"):
        vf.append(f"negate=enable='lt(t\\,{s['invert']:.3f})'")
    if s.get("pulse"):
        n = s["pulse"]
        vf.append(f"eq=brightness='0.28*lt(mod(t*{n}/{D:.4f}\\,1)\\,0.18)':eval=frame")
    if s.get("glow"):
        vf.append(f"split[gA][gB];[gB]gblur=sigma=28[gC];[gA][gC]blend=all_mode=screen:all_opacity={s['glow']}")
    if s.get("strobe"):
        n = s["strobe"]
        vf.append(f"eq=brightness='-0.9*gte(mod(t*{n}/{D:.4f}\\,1)\\,0.86)':contrast='1-0.9*gte(mod(t*{n}/{D:.4f}\\,1)\\,0.86)':eval=frame")
    if s.get("shake"):
        a = s["shake"]
        ov = 1 + 2.4 * a / W
        vf.append(f"scale=w='trunc({W}*{ov:.4f}/2)*2':h='trunc({H}*{ov:.4f}/2)*2'")
        ex = f"exp(-t*4)"
        vf.append(f"crop={W}:{H}:x='(iw-{W})/2+{a}*{ex}*sin(2*PI*t*13.1)*cos(2*PI*t*3.3)':"
                  f"y='(ih-{H})/2+{a}*{ex}*sin(2*PI*t*11.3+1.7)'")
    if s.get("bars"):
        b = s["bars"] if isinstance(s["bars"], dict) else {"h": s["bars"]}
        h = int(b.get("h", 0.3) * H / 2) // 2 * 2
        if b.get("open"):      # visible bar height, sliding away over the last "open" s
            hh = f"{h}*min(1\\,max(0\\,({D:.4f}-t)/{b['open']}))"
        elif b.get("close"):
            hh = f"{h}*min(1\\,t/{b['close']})"
        else:
            hh = f"{h}"
        vf.append(f"split[bA][bB];[bB]crop=iw:{h}:0:0,drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill,split[bT][bU];"
                  f"[bA][bT]overlay=x=0:y='-{h}+{hh}':eval=frame[bC];[bC][bU]overlay=x=0:y='H-({hh})':eval=frame")
    return vf


def render_ext(s, D, nframes, out):
    p = s["ext"]
    sp = s.get("sp", [[0, 1], [1, 1]])
    pts = time_map(sp, D)
    need = pts[-1][0]
    rs = f"fps={FPS}:round=near"
    if s.get("mblur"):
        rs = mblur_graph(s, sp, D, rs, "yuv420")
    vf = [f"setpts='{setpts_expr(pts)}/TB'", rs,
          f"scale={W}:{H}:flags=lanczos", "unsharp=5:5:0.8:5:5:0"]
    if s.get("z") and s["z"] != [1.0, 1.0]:
        zt = zoom_t(s, D)
        vf.append(f"scale=w='trunc({W}*{zt}/2)*2':h='trunc({H}*{zt}/2)*2':eval=frame:flags=bicubic")
        vf.append(f"crop={W}:{H}:'(in_w-{W})/2':'(in_h-{H})/2'")
    if s.get("look") == "bw":
        vf.append(BW)
    if s.get("flash"):
        vf.append(f"eq=brightness='{s['flash']}*max(0\\,1-t/0.16)':eval=frame")
    vf += fx_chain(s, D)
    vf += ["tpad=stop_mode=clone:stop_duration=2", "format=yuv420p"]
    script = out + ".vf"
    open(script, "w").write(",".join(vf))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['in']:.3f}", "-t", f"{need + 0.3:.3f}", "-i", p,
                    "-filter_script:v", script, "-frames:v", str(nframes), "-an",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(FPS), out], check=True)


def render_img(s, D, nframes, out):
    s = dict(s, z=s.get("z", [1.0, 1.07]))
    zt = zoom_t(s, D)
    if s.get("fit"):
        cx, cy, fw = s["fit"]
        cw = f"trunc(min(iw*{fw}\\,ih*9/16)/2)*2"
        ch = f"trunc(min(ih\\,iw*{fw}*16/9)/2)*2"
        base = [f"crop=w='{cw}':h='{ch}':x='max(0\\,min(iw-ow\\,iw*{cx}-ow/2))':y='max(0\\,min(ih-oh\\,ih*{cy}-oh/2))'",
                f"scale={W}:{H}:flags=lanczos"]
    else:
        base = [f"scale=-2:{H}:flags=lanczos", f"crop={W}:{H}"]
    vf = base + ["fps=25",
          f"scale=w='trunc({W}*{zt}/2)*2':h='trunc({H}*{zt}/2)*2':eval=frame:flags=bicubic",
          f"crop={W}:{H}:'(in_w-{W})/2':'(in_h-{H})/2'", "unsharp=5:5:0.6:5:5:0"]
    if s.get("look") == "bw":
        vf.append(BW)
    elif s.get("grade") == "body":
        vf.append(G_BODY)
    if s.get("flash"):
        vf.append(f"eq=brightness='{s['flash']}*max(0\\,1-t/0.10)':eval=frame")
    vf += fx_chain(s, D)
    vf.append("format=yuv420p")
    script = out + ".vf"
    open(script, "w").write(",".join(vf))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "25", "-i", s["img"],
                    "-filter_script:v", script, "-frames:v", str(nframes), "-an",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(FPS), out], check=True)


def render_shot(s, D, nframes, out):
    if "img" in s:
        return render_img(s, D, nframes, out)
    if "ext" in s:
        return render_ext(s, D, nframes, out)
    p = clip_path(s["c"])
    fps_in, dur = probe(p)
    if "_drop" in s:
        sp = ns_curve(s, D)
    else:
        sp = s.get("sp", [[0, 1], [1, 1]])
    pts = time_map(sp, D)
    need = pts[-1][0]
    if "peak" in s:   # source time of the action hit: land it exactly on the drop
        tin = s["peak"] - s.get("pre", 1.0) * s["_drop"]
    else:
        tin = s["in"]
    if tin < 0:
        print(f"  WARN {s['c']}: in<0 ({tin:.2f}), clamping", file=sys.stderr)
        tin = 0.0
    if tin + need > dur - 0.05:
        print(f"  WARN {s['c']}: needs {tin:.2f}+{need:.2f} > {dur:.2f}; clamping in", file=sys.stderr)
        tin = max(0, dur - 0.05 - need)
    z0, z1 = s.get("z", [1.0, 1.0])
    fx, fy = s.get("x", 0.5), s.get("y", 0.5)
    land = str(s["c"]) in LANDSCAPE
    rot = s.get("rot", "none" if land else ROTATE)
    exact = "_drop" in s and abs(s.get("slow", 0.25) * fps_in / FPS - round(s.get("slow", 0.25) * fps_in / FPS)) < 1e-6
    resamp = f"fps={FPS}:round=near" if exact else f"framerate=fps={FPS}:scene=100"
    realtime = "_drop" not in s and all(abs(v - 1) < 1e-6 for _, v in sp)
    if NEAREST:
        resamp = f"fps={FPS}:round=near"
    elif realtime:
        resamp = f"tmix=frames={max(1, round(fps_in / FPS / 2))},fps={FPS}:round=near"
    if s.get("mblur"):
        resamp = mblur_graph(s, sp, D, resamp)
    vf = [f"setpts='{setpts_expr(pts)}/TB'", resamp]
    if rot and rot != "none":
        vf.append(rot)  # make the clip upright (KL Canon: 2048x1080 -> 1080x2048)
    if s.get("stab"):
        # "stab": smoothing frames (e.g. 30): two-pass vidstab on exactly these frames, 5 % zoom hides the edges
        trf = out + ".trf"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tin:.3f}", "-t", f"{need + 0.3:.3f}", "-i", p,
                        "-vf", ",".join(vf + [f"vidstabdetect=shakiness=7:accuracy=15:result={trf}"]),
                        "-f", "null", "-"], check=True)
        vf.append(f"vidstabtransform=input={trf}:smoothing={int(s['stab'])}:zoom=5:interpol=bicubic")
    # biggest 9:16 window of whatever size the clip is, framed by x/y, then to 1080x1920
    vf.append(f"crop=w='trunc(min(iw\\,ih*9/16)/2)*2':h='trunc(min(ih\\,iw*16/9)/2)*2':"
              f"x='(iw-ow)*{fx}':y='(ih-oh)*{fy}'")
    vf.append(f"scale={W}:{H}:flags=lanczos")
    if z0 != 1.0 or z1 != 1.0:
        zt = zoom_t(s, D)
        vf.append("format=gbrp10le")
        vf.append(f"scale=w='trunc({W}*{zt}/2)*2':h='trunc({H}*{zt}/2)*2':eval=frame:flags=bicubic")
        vf.append(f"crop={W}:{H}:'(in_w-{W})*{fx}':'(in_h-{H})*{fy}'")
    vf.append(SHARP)
    lk = BW if s.get("look") == "bw" else {"lut": G4_LUT, "body": G_BODY}.get(s.get("grade"), G4)
    if lk:
        vf.append(lk)
    fl = s.get("flash", 0)
    if fl:
        vf.append(f"eq=brightness='{fl}*max(0\\,1-t/0.16)':eval=frame")
    if s.get("whip"):
        vf.append(f"avgblur=sizeX=36:sizeY=2:enable='gte(t\\,{D - 0.13:.3f})'")
    vf += fx_chain(s, D)
    if FINISH:
        vf.append(FINISH)
    vf.append("tpad=stop_mode=clone:stop_duration=2")
    vf.append("format=yuv420p")
    script = out + ".vf"
    open(script, "w").write(",".join(vf))
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{tin:.3f}", "-t", f"{need + 0.3:.3f}", "-i", p,
           "-filter_script:v", script, "-frames:v", str(nframes), "-an",
           "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(FPS), out]
    subprocess.run(cmd, check=True)


def render_end(e, D, nframes, out):
    font = "/usr/share/fonts/opentype/inter/Inter-Light.otf"
    if not os.path.exists(font):
        font = glob.glob("/usr/share/fonts/opentype/inter/Inter-*.otf")[0]
    t, sub = e.get("title", "HYROX"), e.get("sub", "")
    t_sp = " ".join(t)
    s_sp = " ".join(sub).replace("   ", "     ")
    a = "min(1\\,max(0\\,(t-0.15)/0.5))"
    if not t:
        vf = "noise=alls=4:allf=t,format=yuv420p"
    else:
      vf = (f"drawtext=fontfile={font}:text='{t_sp}':fontsize=104:fontcolor=white:alpha='{a}':"
          f"x=(w-text_w)/2:y=(h/2)-110,"
          f"drawtext=fontfile={font}:text='{s_sp}':fontsize=40:fontcolor=white@0.8:alpha='{a}':"
          f"x=(w-text_w)/2:y=(h/2)+30,noise=alls=4:allf=t,format=yuv420p")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x050505:s={W}x{H}:r={FPS}",
           "-vf", vf, "-frames:v", str(nframes), "-c:v", "libx264", "-preset", "medium", "-crf", "16", out]
    subprocess.run(cmd, check=True)


def main(edl_path, only=None):
    global RAW, G4, FINISH, NEAREST, LANDSCAPE, CLIP_GLOB, ROTATE
    base = os.path.dirname(os.path.abspath(edl_path))
    E = json.load(open(edl_path))
    if E.get("grade") == "none":
        G4 = ""
    NEAREST = bool(E.get("nearest"))
    if E.get("finish") is False:
        FINISH = ""
    RAW = os.path.join(base, E.get("raw_dir", "raw"))
    LANDSCAPE = {str(c) for c in E.get("landscape", [])}
    CLIP_GLOB = E.get("clip_glob")
    ROTATE = E.get("rotate", "transpose=2")
    beats = json.load(open(os.path.join(base, E["beats"])))
    b0 = E["b0"]
    t_music0 = beats[b0] - E.get("pre", 0.0)
    name = os.path.splitext(os.path.basename(edl_path))[0]
    seg_dir = os.path.join(base, "build", name)
    os.makedirs(seg_dir, exist_ok=True)
    # timeline
    items = list(E["shots"]) + ([dict(E["end"], end=True)] if E.get("end") else [])
    def bt(x):
        i = int(math.floor(x)); f = x - i
        return beats[i] + (beats[i + 1] - beats[i]) * f if f else beats[i]
    t = 0.0
    bi = b0
    bounds = []
    for i, s in enumerate(items):
        if "sec" in s:
            t1 = t + s["sec"]
            # snap bi to nearest beat after t1
            bi = float(min(range(len(beats)), key=lambda k: abs(beats[k] - t_music0 - t1)))
        else:
            if i == 0 and E.get("pre"):
                bi = b0
            bi += s["b"]
            t1 = bt(bi) - t_music0
        if "drop_b" in s:
            sb = bi - s["b"]
            s["_drop"] = bt(sb + s["drop_b"]) - t_music0 - t
        bounds.append((t, t1))
        t = t1
    total = t
    files = []
    for i, (s, (a, b)) in enumerate(zip(items, bounds)):
        f0, f1 = round(a * FPS), round(b * FPS)
        n = f1 - f0
        D = n / FPS
        out = os.path.join(seg_dir, f"s{i:02d}.mp4")
        files.append(out)
        if only is not None and i not in only and os.path.exists(out):
            continue
        tag = "END" if s.get("end") else s.get("c", "img" if "img" in s else "ext")
        print(f"{i:2d} {tag:>4} {a:6.2f}-{b:6.2f} ({D:4.2f}s) {s.get('_', '')}", flush=True)
        if s.get("end"):
            render_end(s, D, n, out)
        else:
            render_shot(s, D, n, out)
    json.dump({"t_music0": t_music0, "total": total, "drop_t": bt(E["drop_beat"]) - t_music0 if "drop_beat" in E else None,
               "shots": [dict({k: v for k, v in s.items()}, t0=a, t1=b) for s, (a, b) in zip(items, bounds)]},
              open(os.path.join(seg_dir, "timeline.json"), "w"), indent=1)
    lst = os.path.join(seg_dir, "list.txt")
    open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
    vid = os.path.join(seg_dir, "video.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True)
    fo = E.get("fade_out", 1.5)
    af = (f"atrim={t_music0:.3f}:{t_music0 + total:.3f},asetpts=PTS-STARTPTS,"
          f"afade=t=in:d=0.04,afade=t=out:st={total - fo:.3f}:d={fo},loudnorm=I=-14:TP=-1.2:LRA=11,aresample=48000")
    mix = os.path.join(base, E["mix"]) if E.get("mix") else None
    if mix and os.path.exists(mix):
        af = f"atrim=0:{total:.3f},afade=t=out:st={total - fo:.3f}:d={fo},loudnorm=I=-14:TP=-1.2:LRA=11,aresample=48000"
    out = os.path.join(base, E["out"])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", mix if (mix and os.path.exists(mix)) else os.path.join(base, E["music"]),
                    "-filter:a", af, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    print(f"done {out}  {total:.2f}s")


if __name__ == "__main__":
    only = None
    if len(sys.argv) > 2:
        only = {int(x) for x in sys.argv[2].split(",")}
    main(sys.argv[1], only)
