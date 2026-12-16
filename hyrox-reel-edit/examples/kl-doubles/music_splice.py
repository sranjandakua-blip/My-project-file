#!/usr/bin/env python3
"""Splice a track on the beat grid to skip a section (e.g. an explicit lyric), and write
the matching beat list.

usage: music_splice.py in.wav out.wav out_beats.json T0 P K_OUT K_IN [OFF] [FIRST_K]
  T0, P   beat grid: beat k is at T0 + k*P seconds (fit it on the kick, see SKILL.md)
  K_OUT   last beat kept from the first part (cut OFF s after it)
  K_IN    beat the music jumps to (same position in the 16-beat phrase as K_OUT)
  OFF     cut offset after the beat, default 0.10 (after the kick, before the next word)
  FIRST_K first beat index written to the beat list, default -16 (= b0 index 0)
KL Doubles: music_splice.py rtn.wav rtn_edit.wav rtn_edit_beats.json 11.73 0.70585 47 255
Check the seam afterwards with faster-whisper: the lyric should read naturally."""
import json, sys
import numpy as np, soundfile as sf

src, dst, bj = sys.argv[1:4]
T0, P = float(sys.argv[4]), float(sys.argv[5])
k_out, k_in = int(sys.argv[6]), int(sys.argv[7])
off = float(sys.argv[8]) if len(sys.argv) > 8 else 0.10
first = int(sys.argv[9]) if len(sys.argv) > 9 else -16
y, sr = sf.read(src)
a, b = T0 + k_out * P + off, T0 + k_in * P + off
xf = int(0.03 * sr)
A = y[:int(a * sr) + xf // 2]; B = y[int(b * sr) - xf // 2:]
w = np.linspace(0, 1, xf)[:, None] if y.ndim > 1 else np.linspace(0, 1, xf)
out = np.concatenate([A[:-xf], A[-xf:] * (1 - w) + B[:xf] * w, B[xf:]])
sf.write(dst, out, sr)
n = int((len(out) / sr - T0) / P)
json.dump([round(T0 + k * P, 4) for k in range(first, n)], open(bj, "w"))
print(f"wrote {dst} ({len(out) / sr:.1f} s) and {bj}: beats {first}..{n - 1}, splice at {a:.3f} -> {b:.3f}")
