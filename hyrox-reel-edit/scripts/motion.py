#!/usr/bin/env python3
"""Per-frame motion (optical flow) + cut detection for a video, to read speed ramps.
usage: motion.py video.mp4 [out.json]"""
import cv2, numpy as np, sys, json

p = sys.argv[1]
cap = cv2.VideoCapture(p)
fps = cap.get(cv2.CAP_PROP_FPS)
prev = None
prevh = None
mot, cut = [], []
while True:
    ok, f = cap.read()
    if not ok:
        break
    h, w = f.shape[:2]
    s = 160 / w
    g = cv2.cvtColor(cv2.resize(f, (160, int(h * s))), cv2.COLOR_BGR2GRAY)
    hist = cv2.calcHist([g], [0], None, [32], [0, 256]).ravel()
    hist /= hist.sum() + 1e-9
    if prev is None:
        mot.append(0.0); cut.append(0.0)
    else:
        fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 15, 3, 5, 1.2, 0)
        m = np.linalg.norm(fl, axis=2)
        mot.append(float(np.median(m) + np.mean(m)) / 2)
        d = float(np.abs(hist - prevh).sum())
        cut.append(d)
    prev, prevh = g, hist
cuts = [0] + [i for i, d in enumerate(cut) if d > 0.45 or (i > 0 and mot[i] > 6 * (np.median(mot[max(0,i-6):i]) + 0.3))]
# merge cuts closer than 3 frames
cl = []
for c in cuts:
    if not cl or c - cl[-1] > 2:
        cl.append(c)
cl.append(len(mot))
print(f"{p} fps={fps:.2f} frames={len(mot)}")
for a, b in zip(cl, cl[1:]):
    seg = mot[a + 1:b] if b - a > 1 else mot[a:b]
    # motion per 4-frame block
    blocks = [np.mean(seg[i:i + 4]) for i in range(0, len(seg), 4)]
    print(f"{a / fps:6.2f}-{b / fps:6.2f} ({(b - a) / fps:4.2f}s) | " + " ".join(f"{x:4.1f}" for x in blocks))
if len(sys.argv) > 2:
    json.dump({"fps": fps, "mot": mot, "cut": cut, "cuts": cl}, open(sys.argv[2], "w"))
