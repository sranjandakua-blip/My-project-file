#!/usr/bin/env python3
"""Sound design for the trial reel: synthesized SFX + music muffled until the drop.
usage: sfx.py edl.json   (needs build/<name>/timeline.json from reel.py)"""
import json, os, sys, numpy as np
from scipy import signal
from scipy.io import wavfile
import subprocess
SR = 48000
rng = np.random.default_rng(7)

def load(path, t0, dur):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{t0:.4f}", "-t", f"{dur:.4f}", "-i", path,
                                   "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"])
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    n = int(round(dur * SR))
    return np.pad(a, ((0, max(0, n - len(a))), (0, 0)))[:n]

def lp(x, fc, order=4):
    return signal.sosfiltfilt(signal.butter(order, fc, "low", fs=SR, output="sos"), x, axis=0)

def env(n, a, d):  # attack/decay in samples-normalised shape
    t = np.linspace(0, 1, n)
    return np.where(t < a, (t / a) ** 2, np.exp(-(t - a) / d))

def sweep_noise(dur, f0, f1, q=1.2):
    n = int(dur * SR); x = rng.standard_normal(n)
    f, tt, Z = signal.stft(x, SR, nperseg=1024)
    fc = np.geomspace(f0, f1, Z.shape[1])
    mask = np.exp(-0.5 * (np.log(np.maximum(f[:, None], 1) / fc[None, :]) / (0.35 * q)) ** 2)
    _, y = signal.istft(Z * mask, SR, nperseg=1024)
    y = y[:n]; return y / (np.abs(y).max() + 1e-9)

def whoosh(dur=0.42):
    n = int(dur * SR)
    up = sweep_noise(dur, 250, 5000)
    e = np.sin(np.linspace(0, np.pi, n)) ** 3
    y = up * e
    return y, int(n * 0.55)          # (signal, offset of the 'peak' sample -> aligned to the cut)

def impact(dur=1.4, big=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 38 + 95 * np.exp(-t / 0.05)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.45 * big))
    crack = lp(rng.standard_normal(n), 3500) * np.exp(-t / 0.018) * 1.4
    tail = lp(rng.standard_normal(n), 900) * np.exp(-t / (0.35 * big)) * 0.25
    y = np.tanh(1.6 * (sub + crack + tail)); return y / np.abs(y).max(), 0

def tick():
    n = int(0.06 * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 2300 * t) * np.exp(-t / 0.008) + signal.sosfilt(
        signal.butter(2, 2500, "high", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t / 0.004) * 0.6
    return y / np.abs(y).max(), 0

def snap():
    n = int(0.12 * SR); t = np.arange(n) / SR
    y = lp(rng.standard_normal(n), 6000) * np.exp(-t / 0.012) + np.sin(2 * np.pi * 160 * t) * np.exp(-t / 0.03) * 0.7
    return y / np.abs(y).max(), 0

def riser(dur):
    n = int(dur * SR); t = np.linspace(0, 1, n)
    y = sweep_noise(dur, 200, 7000, q=1.6) * t ** 2.2
    y += 0.35 * np.sin(2 * np.pi * np.cumsum(np.geomspace(180, 900, n)) / SR) * t ** 3
    return y / np.abs(y).max(), n   # ends exactly at the placement time

def place(bus, sig, t, gain_db, pan=0.0):
    y, off = sig
    s = int(round(t * SR)) - off
    g = 10 ** (gain_db / 20)
    l, r = g * np.sqrt((1 - pan) / 2) * np.sqrt(2), g * np.sqrt((1 + pan) / 2) * np.sqrt(2)
    a, b = max(0, s), min(len(bus), s + len(y))
    if b <= a: return
    seg = y[a - s:b - s]
    bus[a:b, 0] += seg * l; bus[a:b, 1] += seg * r

def main(edl):
    base = os.path.dirname(os.path.abspath(edl)); E = json.load(open(edl))
    name = os.path.splitext(os.path.basename(edl))[0]
    T = json.load(open(os.path.join(base, "build", name, "timeline.json")))
    beats = json.load(open(os.path.join(base, E["beats"])))
    total, t_m0, drop = T["total"], T["t_music0"], T["drop_t"]
    bl = beats[E["drop_beat"]] - beats[E["drop_beat"] - 1]
    n = int(round(total * SR))
    mus = load(os.path.join(base, E["music"]), t_m0, total)
    # --- music: muffled & ducked until the drop, filter opens over the last 2 beats
    stages = [lp(mus, 3800, 2), lp(mus, 6500, 2), lp(mus, 11000, 2), mus]   # light damping only
    t = np.arange(n) / SR
    o0 = drop - 2 * bl
    k = np.clip((t - o0) / (drop - o0), 0, 1) * 3       # 0..3 across the stages
    out = np.zeros_like(mus)
    for i, st in enumerate(stages):
        w = np.clip(1 - np.abs(k - i), 0, 1)
        if i == 3: w = np.where(t >= drop, 1.0, w)
        if i == 0: w = np.where(t < o0, 1.0, w)
        out += st * w[:, None]
    duck = np.where(t < drop, 10 ** (-3 / 20) + (1 - 10 ** (-3 / 20)) * np.clip((t - o0) / (drop - o0), 0, 1) ** 2, 1.0)
    out *= duck[:, None]
    # --- sfx bus
    fx = np.zeros_like(mus)
    shots = T["shots"]
    for i, s in enumerate(shots):
        t0 = s["t0"]; pre = t0 < drop - 1e-3
        lab = s.get("_", "")
        if i == 0:
            place(fx, impact(1.6, 1.3), 0.0, -9)
            continue
        if pre:
            if s["b"] <= 0.5 or (shots[i - 1]["b"] <= 0.5 and "burst" in shots[i - 1].get("_", "")):
                place(fx, snap(), t0, -13, pan=rng.uniform(-0.4, 0.4))
            elif "letters" in lab:
                place(fx, whoosh(0.4), t0 + 0.06, -12)
                sr, ref = wavfile.read(os.path.join(base, "mus3", "thr_letters_sfx.wav"))
                ref = ref[:int(round((s["t1"] - t0) * SR))]   # letter SFX from the Threads reference
                s0 = int(round(t0 * SR)); e = min(len(fx), s0 + len(ref))
                fx[s0:e] += ref[:e - s0] * 10 ** (-3 / 20)
            elif "smoke" in lab:
                place(fx, impact(1.6, 1.2), t0, -6)
            else:
                place(fx, whoosh(), t0, -9, pan=rng.uniform(-0.5, 0.5))
        else:
            if "_drop" in s:   # hero: slam into slow-mo
                place(fx, impact(1.0, 0.8), t0 + s["_drop"], -18)
                place(fx, whoosh(0.3), t0 + s["_drop"] - 0.02, -20)
            if s.get("whip"):
                place(fx, whoosh(0.32), s["t1"] - 0.08, -11, pan=0.4)
            if "punch" in lab:
                place(fx, snap(), t0, -21)
    place(fx, riser(2 * bl), drop, -9)
    place(fx, impact(1.8, 1.5), drop, -3)
    mix = out + fx
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    dst = os.path.join(base, E["mix"])
    wavfile.write(dst, SR, mix.astype(np.float32))
    print("wrote", dst, f"{total:.2f}s drop@{drop:.2f}")

if __name__ == "__main__":
    main(sys.argv[1])
