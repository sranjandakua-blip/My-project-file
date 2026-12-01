import numpy as np, wave, os
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000; DUR = 34.0; N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)

def onepole_lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    # vectorised via scipy if present
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x)

from scipy.signal import lfilter, butter, sosfilt

def note(f): return 440 * 2 ** ((f - 69) / 12)

# ---- pad: Dm9 -> Bbmaj7 -> Fmaj7 -> C(add9) slow progression, 8.5s each ----
chords = [[50, 57, 60, 64, 65], [46, 53, 57, 62, 65], [41, 53, 57, 60, 64], [48, 55, 59, 62, 67]]
pad = np.zeros(N)
seglen = 8.5
for ci in range(5):
    ch = chords[ci % 4]; st = ci * seglen
    env_t = t - st
    env = np.clip(env_t / 2.5, 0, 1) * np.clip((seglen + 2.5 - env_t) / 2.5, 0, 1)
    env = np.where((env_t > -0.1) & (env_t < seglen + 2.6), env, 0)
    for m in ch:
        for det in (-0.07, 0.0, 0.07):
            f = note(m) * 2 ** (det / 12)
            ph = rng.uniform(0, 2 * np.pi)
            pad += env * (np.sin(2 * np.pi * f * t + ph) + 0.25 * np.sin(4 * np.pi * f * t + ph) + 0.08 * np.sin(6 * np.pi * f * t)) / (len(ch) * 3)
sos = butter(2, 1400, "low", fs=SR, output="sos"); pad = sosfilt(sos, pad)
# slow tremolo shimmer
pad *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.18 * t)
# soft felt-piano-like plucks on chord tones (sparse)
pl = np.zeros(N)
for ci in range(4):
    ch = chords[ci % 4]
    for k, m in enumerate([ch[2] + 12, ch[3] + 12, ch[4] + 12, ch[3] + 12]):
        st = ci * seglen + k * 2.125 + 0.3
        i0 = int(st * SR)
        if i0 >= N: continue
        L = min(N - i0, int(3.5 * SR)); tt = np.arange(L) / SR
        f = note(m)
        tone = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 3)) * np.exp(-tt * 1.6) * np.clip(tt / 0.01, 0, 1)
        pl[i0:i0 + L] += 0.35 * tone
pl = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), pl)
# sub bass root
sub = np.zeros(N)
for ci in range(5):
    ch = chords[ci % 4]; st = ci * seglen
    env_t = t - st
    env = np.clip(env_t / 1.0, 0, 1) * np.clip((seglen + 0.8 - env_t) / 0.8, 0, 1) * ((env_t > 0) & (env_t < seglen + 0.8))
    sub += env * np.sin(2 * np.pi * note(ch[0] - 12) * t) * 0.5
music = pad * 1.0 + pl * 0.8 + sub * 0.55
# music ends: fade out after 33
music *= np.clip((DUR - t) / 1.2, 0, 1)
music *= np.clip(t / 0.6, 0, 1)

# ---- SFX ----
sfx = np.zeros(N)
def place(sig, at, gain=1.0):
    i0 = int(at * SR); L = min(len(sig), N - i0)
    if i0 < 0 or L <= 0: return
    sfx[i0:i0 + L] += sig[:L] * gain

def whoosh(d=0.55, rev=False):
    L = int(d * SR); tt = np.arange(L) / SR
    n = rng.standard_normal(L)
    # sweeping bandpass via simple time-varying one-pole lp + hp
    fc = 300 + 5000 * (tt / d) ** 2
    y = np.zeros(L); s = 0
    a = np.exp(-2 * np.pi * fc / SR)
    for i in range(L):
        s = (1 - a[i]) * n[i] + a[i] * s; y[i] = s
    y = y - lfilter([1 - 0.995], [1, -0.995], y)
    env = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 2
    env *= (tt / d) ** 1.5 if not rev else 1
    y *= env
    return y / (np.abs(y).max() + 1e-9)

def boom(d=1.4, f0=58):
    L = int(d * SR); tt = np.arange(L) / SR
    f = f0 * (1 + 1.5 * np.exp(-tt * 18))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-tt * 3.2) * np.clip(tt / 0.004, 0, 1)
    click = rng.standard_normal(L) * np.exp(-tt * 90) * 0.25
    return y + sosfilt(butter(2, 3000, "low", fs=SR, output="sos"), click)

def tick(d=0.12):
    L = int(d * SR); tt = np.arange(L) / SR
    y = np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 60) + 0.5 * rng.standard_normal(L) * np.exp(-tt * 120)
    return sosfilt(butter(2, [800, 6000], "band", fs=SR, output="sos"), y)

def riser(d=1.6):
    L = int(d * SR); tt = np.arange(L) / SR
    n = sosfilt(butter(2, [1500, 9000], "band", fs=SR, output="sos"), rng.standard_normal(L))
    tone = np.sin(2 * np.pi * np.cumsum(200 + 600 * (tt / d) ** 2) / SR) * 0.3
    return (n * 0.6 + tone) * (tt / d) ** 3

# hits on power words / transitions
place(boom(), 8.23, 0.55)          # WORSE
place(whoosh(0.45), 12.95 - 0.40, 0.30)   # into B-cam
place(boom(1.0, 64), 13.53, 0.40)  # MILLIONAIRE
place(boom(0.8, 70), 14.81, 0.28)  # HUGE COMPANY
place(tick(), 16.16, 0.25)         # comparing
place(whoosh(0.5), 17.10 - 0.42, 0.28)    # into card
place(boom(1.2, 52), 17.38, 0.40)  # 3
place(boom(1.2, 46), 19.34, 0.50)  # 20
place(whoosh(0.4), 20.55 - 0.35, 0.22)    # out of card
place(boom(1.0, 60), 27.34, 0.40)  # USED TO BE
place(riser(1.3), 30.76 - 1.3, 0.12)
place(boom(2.0, 44), 31.18, 0.65)  # REMEMBERING

# ---- voice ----
w = wave.open(S + "/work/voice_proc.wav"); vs = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
voice = np.zeros(N); voice[:min(N, len(vs))] = vs[:N]
# sidechain duck music under voice
env = np.abs(voice); env = lfilter([1 - np.exp(-1 / (0.12 * SR))], [1, -np.exp(-1 / (0.12 * SR))], env)
duck = 1 - 0.45 * np.clip(env / 0.05, 0, 1)
mus_gain = 10 ** (-23 / 20) / (np.sqrt(np.mean(music ** 2)) + 1e-9) * 0.5
mix = voice + music * mus_gain * duck * 2.0 + sfx * 0.9
# lift music slightly at end card after voice
mix += music * mus_gain * 1.2 * np.clip((t - 32.1) / 0.8, 0, 1)
peak = np.abs(mix).max(); mix = mix / max(peak, 1e-9) * 0.97 if peak > 0.97 else mix
st = np.stack([mix, mix], 1)
with wave.open(S + "/work/mix.wav", "w") as o:
    o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR)
    o.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())
print("mix ok", peak)
