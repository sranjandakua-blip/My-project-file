#!/usr/bin/env python3
"""Probe every raw clip and make one contact sheet per clip, to log shots by station.

usage: log_clips.py <raw_dir> <out_dir> [--rotate transpose=2] [--every 1.0]

Writes:
  out_dir/clips.tsv        key, file, width, height, fps, duration, codec/pix_fmt
  out_dir/sheets/<key>.jpg frames every N s (default 1 s), each labelled "<key> <time>",
                           rotated with --rotate so you see them upright (KL Canon: transpose=2;
                           use none for clips that are already upright)
Open the sheets (Read tool) and write a shot log: station, athlete, good moments (source
seconds), action peaks for slow-mo, and anything to avoid (blocked, shaky, out of frame).
"""
import json, os, re, subprocess, sys

VIDEO_EXT = (".mp4", ".mov", ".mxf", ".m4v", ".avi", ".mts")


def key_of(name):
    m = re.search(r"C(\d{3,4})A", name)
    if m:
        return m.group(1)
    return os.path.splitext(name)[0]


def probe(p):
    j = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,r_frame_rate,pix_fmt,codec_name:stream_side_data=rotation:format=duration",
        "-of", "json", p]))
    s = j["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    rot = next((sd.get("rotation") for sd in s.get("side_data_list", []) if "rotation" in sd), 0)
    return s["width"], s["height"], round(float(n) / float(d), 3), float(j["format"]["duration"]), \
        f'{s.get("codec_name")}/{s.get("pix_fmt")}', rot


def main():
    a = sys.argv[1:]
    rotate, every = "transpose=2", 1.0
    if "--rotate" in a:
        i = a.index("--rotate"); rotate = a[i + 1]; del a[i:i + 2]
    if "--every" in a:
        i = a.index("--every"); every = float(a[i + 1]); del a[i:i + 2]
    raw, out = a
    os.makedirs(f"{out}/sheets", exist_ok=True)
    rows = []
    for f in sorted(os.listdir(raw)):
        if not f.lower().endswith(VIDEO_EXT):
            continue
        p = os.path.join(raw, f)
        k = key_of(f)
        w, h, fps, dur, fmt, mrot = probe(p)
        rows.append((k, f, w, h, fps, round(dur, 2), fmt, mrot))
        n = max(1, int(dur / every))
        cols = min(n, 10)
        r = "" if rotate == "none" else rotate + ","
        vf = (f"fps=1/{every},{r}scale=-2:300,"
              f"drawtext=text='{k}  %{{eif\\:t\\:d}}s':x=4:y=4:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.6,"
              f"tile={cols}x{(n + cols - 1) // cols}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vf", vf, "-frames:v", "1",
                        "-q:v", "4", f"{out}/sheets/{k}.jpg"], check=False)
        print(k, f, w, h, fps, round(dur, 1), fmt, f"rot={mrot}" if mrot else "", flush=True)
    with open(f"{out}/clips.tsv", "w") as fh:
        fh.write("key\tfile\twidth\theight\tfps\tduration\tformat\tmeta_rotation\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    print(f"{len(rows)} clips -> {out}/clips.tsv, sheets in {out}/sheets/")


if __name__ == "__main__":
    main()
