"""Camera-shake meter. Use it to pick steady shots and to check vidstab results.

usage:
  shake.py <raw_dir> <glob_with_{c}> <rotate|none> key [key...]   raw clips, e.g.
      shake.py raw 'A_0021C{c}A*.MP4' transpose=2 753 754
  shake.py --file video.mp4 [--bg]                                   any rendered file / segment

Per 0.5 s window it prints  t:jitter/pan  in px at 1080 width.
  jitter = 2nd difference of the global frame shift (hand shake; < ~2.5 steady, 4-6 visible, > 8 unusable)
  pan    = speed of the global shift (a deliberate pan is high pan with low jitter)
--bg measures only the top third (background), so a moving athlete doesn't count as shake.
"""
import sys, glob, subprocess, numpy as np, cv2

def frames(path, rot):
    vf = "fps=25," + (rot + "," if rot and rot != "none" else "") + "scale=144:256"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-pix_fmt", "gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 256, 144).astype(np.float32)

def meter(fr, bg=False):
    if bg:
        fr = fr[:, :90, :]
    H, W = fr.shape[1:]
    win = cv2.createHanningWindow((W, H), cv2.CV_32F)
    sh = [(0.0, 0.0)]
    for a, b in zip(fr[:-1], fr[1:]):
        (dx, dy), _ = cv2.phaseCorrelate(a, b, win)
        sh.append((dx, dy))
    sh = np.array(sh) * 1080 / 144
    j = np.zeros(len(sh)); j[2:] = np.linalg.norm(sh[2:] - sh[1:-1], axis=1)
    sp = np.linalg.norm(sh, axis=1)
    rows = [f"{i/25:4.1f}:{np.mean(j[i:i+12]):4.1f}/{np.mean(sp[i:i+12]):4.1f}" for i in range(0, len(sh), 12)]
    return rows, float(np.mean(j[2:])), float(np.percentile(j[2:], 90))

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--file":
        rows, m, p = meter(frames(a[1], "none"), "--bg" in a)
        print(" ".join(rows)); print(f"mean {m:.1f}  p90 {p:.1f}")
    else:
        rdir, pat, rot, keys = a[0], a[1], a[2], a[3:]
        for k in keys:
            f = glob.glob(f"{rdir}/{pat.format(c=k)}")[0]
            rows, m, p = meter(frames(f, rot))
            print(k, f"mean {m:.1f} p90 {p:.1f} |", " ".join(rows))
