#!/usr/bin/env python3
"""Burn the centred HYROX / KUALA LUMPUR CTA over the end of a reel and export the final.
usage: cta.py in.mp4 out.mp4 cta_start
The CTA fades in at cta_start over the footage (which dims slightly) and holds to the end,
where the footage has already cut to the black end card, so the text stays put.
"""
import subprocess, sys, re, os

src, out, t0 = sys.argv[1], sys.argv[2], float(sys.argv[3])
PNG = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../W/gt/cta.png")
vf = (
    f"color=c=black:s=1080x1920:r=25,format=yuva420p,fade=t=in:st={t0:.3f}:d=0.45:alpha=1,"
    f"colorchannelmixer=aa=0.38[dk];"
    f"movie={PNG},loop=-1:1:0,setpts=N/25/TB,format=rgba,fade=t=in:st={t0 + 0.08:.3f}:d=0.45:alpha=1[tx];"
    f"[0:v][dk]overlay=shortest=1:format=auto[v1];[v1][tx]overlay=shortest=1:format=auto,format=yuv420p[v]"
)
# loudness: measure and match -14 LUFS
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", "ebur128", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
g = -14 - I
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
                "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "16M", "-bufsize", "32M",
                "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "25",
                "-af", f"volume={g:.2f}dB,alimiter=limit=0.89:level=false", "-c:a", "aac", "-b:a", "256k",
                "-movflags", "+faststart", out], check=True)
print("ok", out, f"gain {g:.2f}")
