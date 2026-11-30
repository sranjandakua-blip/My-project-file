"""Zave.ai reel #2: hook (talking head, Nunito captions) + tight phone demo (muted, no captions)."""
import os, subprocess, sys
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(R, "..", "zave", "build"))
from make_assets import caption_png  # same caption style as reel #1

SRC = os.path.join(R, "src"); OUTDIR = os.path.join(R, "build", "out"); os.makedirs(OUTDIR, exist_ok=True)
hook, pa, pb = (os.path.join(SRC, f) for f in ("hook_IMG_3349.mp4", "phoneA_180252.mp4", "phoneB_181027.mp4"))
final = os.path.join(R, "Zave_ai_2_final_edit.mp4")
FPS = 30
HOOK_END = 15.13

CAPS = [
    (0.00, 1.04, "Bhai, meri poori *feed*"),
    (1.04, 1.68, "bhari hui hai isi wali *ad* se"),
    (1.68, 2.54, "aur jab main ise *khareedne* gayi"),
    (2.54, 3.66, "toh *Amazon* pe mujhe realise hua"),
    (3.66, 4.88, "ki kitne *ghatiya* *reviews* hain"),
    (4.88, 5.52, "is *product* ke"),
    (5.52, 6.70, "aur jab main khud *product* khareedne gayi"),
    (6.70, 7.90, "toh itne saare *options* the"),
    (7.90, 9.60, "mera toh *dimaag* kharab ho gaya"),
    (9.60, 10.54, "And then I *realised*"),
    (10.54, 11.62, "ki main kitni badi *gadhi* hoon"),
    (11.62, 13.06, "jab mere paas ye wala *AI* *tool* hai"),
    (13.06, 13.68, "toh main *khud* jaake"),
    (13.68, HOOK_END, "*manually* ye mehnat kyun kar rahi hoon?"),
]

# (source, start, end) — dead time removed, price comparison kept whole.
# Dropped: dark Zave panel / "Thinking" screens (face reflection visible on the phone).
PHONE = [
    (pa, 0.2, 2.2),    # Amazon: endless magnetic phone holder options
    (pa, 36.0, 37.6),  # query on screen: "Read the reviews and suggest the best magnetic phone holder"
    (pb, 0.0, 1.3),    # results + suggestions (stops before the blurry scroll)
    (pb, 9.2, 10.8),   # review summary of the pick
    (pb, 34.0, 39.0),  # price comparison: JioMart 399 / Amazon 499 / Flipkart 499 / Reliance Digital 723
    (pb, 41.0, 42.9),  # back to the cheapest: JioMart 399
]
ZOOM_CROP = "crop=964:1714:58:103,"  # gentle 1.12x punch-in so the phone screen reads better

VENC = ["-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]

def run(args): subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)

# captions
caps = []
for i, (a, b, t) in enumerate(CAPS):
    p = os.path.join(OUTDIR, f"cap{i:02d}.png"); caption_png(t, p); caps.append((a, b, p))

# segments
segs = [os.path.join(OUTDIR, "s00.mov")]
run(["-i", hook, "-t", str(HOOK_END), "-vf", f"scale=1080:1920,fps={FPS},setsar=1",
     "-af", f"afade=t=out:st={HOOK_END-0.03}:d=0.03", *VENC, segs[0]])
for i, (src, a, b) in enumerate(PHONE, 1):
    p = os.path.join(OUTDIR, f"s{i:02d}.mov"); segs.append(p)
    run(["-ss", str(a), "-i", src, "-t", str(b - a),
         "-vf", f"scale=1080:1920,{ZOOM_CROP}scale=1080:1920:flags=lanczos,fps={FPS},setsar=1",
         "-af", "volume=0", *VENC, p])
lst = os.path.join(OUTDIR, "list.txt"); open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
base = os.path.join(OUTDIR, "base.mov")
run(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])

# overlays (hook only) + audio (voice only, silent after the hook)
inp = ["-i", base]; fc = []; cur = "[0:v]"
for k, (a, b, p) in enumerate(caps, 1):
    inp += ["-loop", "1", "-t", str(HOOK_END), "-i", p]
    fc.append(f"{cur}[{k}:v]overlay=0:1250:eof_action=pass:enable='between(t,{a},{min(b, HOOK_END) - 0.001})'[x{k}]")
    cur = f"[x{k}]"
fc.append("[0:a]loudnorm=I=-14:TP=-1.5:LRA=20:linear=true[aout]")
run([*inp, "-filter_complex", ";".join(fc), "-map", cur, "-map", "[aout]", "-c:v", "libx264", "-crf", "18",
     "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart",
     "-c:a", "aac", "-b:a", "192k", "-ar", "48000", final])
print(final)
