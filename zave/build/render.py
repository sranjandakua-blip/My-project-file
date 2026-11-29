import json, os, subprocess, sys
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(R, "build", "assets"); T = json.load(open(os.path.join(A, "timeline.json")))
raw, phone = os.path.join(R, "src/raw_IMG_3230.mp4"), os.path.join(R, "src/phone2.mp4")
out = os.path.join(R, "Zave_ai_final_edit.mp4")
FPS = 30
TOT, RE = T["TOTAL"], T["RAW_END"]

# ---------- pass 1: cuts (one segment per ffmpeg call to keep memory low)
seg_dir = os.path.join(R, "build", "segs"); os.makedirs(seg_dir, exist_ok=True)
VENC = ["-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]
s0, s1 = os.path.join(seg_dir, "s0.mov"), os.path.join(seg_dir, "p2.mov")
base = os.path.join(R, "build", "base2.mov")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-t", str(RE), "-vf", f"scale=1080:1920,fps={FPS},setsar=1",
                "-af", f"afade=t=out:st={RE-0.04}:d=0.04", *VENC, s0], check=True)
# user's phone video, dead time cut out (see PHONE2_CUTS); its own natural audio kept, no music
segs = [s0]
cuts = T["PHONE2_CUTS"]; cuts = [(a, b) for a, b in cuts]
merged = []  # join touching ranges so continuous footage stays one clip
for a, b in cuts:
    if merged and abs(merged[-1][1] - a) < 1e-6: merged[-1] = (merged[-1][0], b)
    else: merged.append((a, b))
for i, (a, b) in enumerate(merged):
    si = os.path.join(seg_dir, f"p2_{i}.mov"); segs.append(si)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", phone, "-t", str(b - a),
                    "-vf", f"scale=1080:1920:flags=lanczos,fps={FPS},setsar=1", "-af", f"afade=t=in:d=0.03,afade=t=out:st={b-a-0.04}:d=0.04", *VENC, si], check=True)
lst = os.path.join(seg_dir, "list2.txt"); open(lst, "w").write("".join(f"file '{x}'\n" for x in segs))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base], check=True)

# ---------- pass 2: overlays (talking head only) + audio
inp = ["-i", base, "-i", os.path.join(A, "sfx.wav")]
fc = []; cur = "[0:v]"; k = 2
def add(png, a, b, x, y, fade):
    global cur, k
    inp.extend(["-loop", "1", "-t", f"{RE}", "-i", png])
    fc.append(f"[{k}:v]format=rgba" + (f",fade=t=in:st={a}:d=0.12:alpha=1" if fade else "") + f"[o{k}]")
    fc.append(f"{cur}[o{k}]overlay={x}:{y}:eof_action=pass:enable='between(t,{a},{b})'[x{k}]")
    cur = f"[x{k}]"; k += 1
ba, bb = T["BANNER"]; add(os.path.join(A, "banner.png"), ba, bb, "(W-w)/2", 200, True)
for i, (a, b, _) in enumerate(T["CAPS"]):
    png = os.path.join(A, f"cap{i:02d}.png")
    add(png, a, min(b, RE) - 0.001, 0, 1250, False)
# no background music; audio fully muted after the talking head (from RE); linear loudness so room noise isn't pumped up
fc.append("[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.45[s]")
fc.append(f"[0:a][s]amix=inputs=2:normalize=0:duration=first,afade=t=out:st={RE-0.03}:d=0.03,loudnorm=I=-14:TP=-1.5:LRA=20:linear=true[aout]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", cur, "-map", "[aout]",
                "-t", f"{TOT}", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
                "-r", str(FPS), "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out], check=True)
print(out)
