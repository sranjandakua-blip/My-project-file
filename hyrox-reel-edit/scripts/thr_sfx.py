#!/usr/bin/env python3
"""Pull the letter-by-letter SFX layer out of the Threads reference: HPSS (percussive) + high-pass.
usage: thr_sfx.py in.mp4 t0 t1 speed out.wav"""
import sys, subprocess, numpy as np
from scipy import signal
from scipy.ndimage import median_filter
from scipy.io import wavfile
SR = 48000
src, t0, t1, sp, dst = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
a = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{t0-0.1}", "-t", f"{t1-t0+0.2}", "-i", src,
                  "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]), np.float32).reshape(-1, 2)
out = []
for ch in range(2):
    x = signal.sosfiltfilt(signal.butter(4, 1400, "high", fs=SR, output="sos"), a[:, ch])
    f, t, Z = signal.stft(x, SR, nperseg=2048, noverlap=1536)
    M = np.abs(Z)
    H = median_filter(M, size=(1, 17))   # horizontal = tonal music
    P = median_filter(M, size=(17, 1))   # vertical = clicks / transients
    mask = P ** 2 / (P ** 2 + H ** 2 + 1e-12)
    _, y = signal.istft(Z * mask, SR, nperseg=2048, noverlap=1536)
    out.append(y[:len(x)])
y = np.stack(out, 1)[int(0.1 * SR):int((t1 - t0 + 0.1) * SR)]
if abs(sp - 1) > 1e-6:      # match the picture's playback speed
    y = signal.resample(y, int(len(y) / sp), axis=0)
n = len(y); fade = int(0.01 * SR)
y[:fade] *= np.linspace(0, 1, fade)[:, None]; y[-fade:] *= np.linspace(1, 0, fade)[:, None]
y /= np.abs(y).max() + 1e-9
wavfile.write(dst, SR, (y * 0.95).astype(np.float32))
print(dst, n / SR)
