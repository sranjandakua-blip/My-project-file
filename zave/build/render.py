import json, os, subprocess, sys
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(R, "build", "assets"); T = json.load(open(os.path.join(A, "timeline.json")))
raw, phone = os.path.join(R, "src/raw_IMG_3230.mp4"), os.path.join(R, "src/phone_20261128.mp4")
base = os.path.join(R, "build", "base.mp4"); out = os.path.join(R, "Zave_ai_final_edit.mp4")
FPS = 30
# ---------- pass 1: cuts (one segment per ffmpeg call to keep memory low)
seg_dir = os.path.join(R, "build", "segs"); os.makedirs(seg_dir, exist_ok=True)
VENC = ["-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]
segs = []
SKIP = os.path.exists(base.replace(".mp4", ".mov")) and "--rebuild" not in sys.argv
d0 = T["RAW_END"]
s0 = os.path.join(seg_dir, "s0.mov"); segs.append(s0)
SKIP or subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-t", str(d0), "-vf", f"scale=1080:1920,fps={FPS},setsar=1",
                "-af", f"afade=t=out:st={d0-0.04}:d=0.04", *VENC, s0], check=True)
for i, (a, b) in enumerate(T["PHONE"], 1):
    d = b - a; si = os.path.join(seg_dir, f"s{i}.mov"); segs.append(si)
    SKIP or subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", phone, "-t", str(d),
                    "-vf", f"crop=900:1600:30:220,scale=1080:1920:flags=lanczos,fps={FPS},setsar=1",
                    "-af", f"volume=1.6,afade=t=in:d=0.03,afade=t=out:st={d-0.04}:d=0.04", *VENC, si], check=True)
lst = os.path.join(seg_dir, "list.txt"); open(lst, "w").write("".join(f"file '{x}'\n" for x in segs))
SKIP or subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base.replace(".mp4", ".mov")], check=True)
base = base.replace(".mp4", ".mov")
# ---------- pass 2: overlays + audio
TOT = T["TOTAL"]
inp = ["-i", base, "-i", os.path.join(A, "music.wav"), "-i", os.path.join(A, "sfx.wav")]
fc = []; cur = "[0:v]"; k = 3
def add(png, a, b, x, y, fade):
    global cur, k
    inp.extend(["-loop", "1", "-t", f"{TOT}", "-i", png])
    f = f"[{k}:v]format=rgba" + (f",fade=t=in:st={a}:d=0.12:alpha=1" if fade else "") + f"[o{k}]"
    fc.append(f)
    fc.append(f"{cur}[o{k}]overlay={x}:{y}:enable='between(t,{a},{b})'[x{k}]")
    cur = f"[x{k}]"; k += 1
ba, bb = T["BANNER"]; add(os.path.join(A, "banner.png"), ba, bb, "(W-w)/2", 200, True)
for i, (a, b, _) in enumerate(T["CAPS"]):
    add(os.path.join(A, f"cap{i:02d}.png"), a, b - 0.001, 0, 1270, False)
for i, (a, b, _, y) in enumerate(T["LABELS"]):
    add(os.path.join(A, f"lab{i}.png"), a, b - 0.001, 0, y - 63, True)
re = T["RAW_END"]; p2a, p3b = T["PO"][1][0], T["PO"][2][1]
fc.append(f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume='if(lt(t,{re}),0.11,if(between(t,{p2a},{p3b}),0.13,0.45))':eval=frame[m]")
fc.append("[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.45[s]")
fc.append("[0:a][m][s]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fc), "-map", cur, "-map", "[aout]", "-t", f"{TOT}",
                "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out], check=True)
print(out)
