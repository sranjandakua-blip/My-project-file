"""v2 mix: processed voice + SFX from the user's '450 cinematic sound effects' pack + a driving, minimal music bed."""
import numpy as np, wave, os, json, subprocess
from scipy.signal import butter, sosfilt, lfilter

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WK = S + "/work/"; SFX = S + "/sfx/"
TM = json.load(open(WK + os.environ.get("TIMING", "timing2.json")))
SR = 48000; DUR = TM["DUR"]; N = int(SR * DUR); t = np.arange(N) / SR
rng = np.random.default_rng(3)

def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)

def peak_t(x):
    e = np.convolve(np.abs(x), np.ones(480) / 480, "same"); return e.argmax() / SR

sfx = np.zeros(N)
def place(name, at, gain, align="peak", maxlen=None, fade=0.0):
    x = load(SFX + name)
    if maxlen: x = x[:int(maxlen * SR)]
    if fade:
        L = int(fade * SR); x[-L:] *= np.linspace(1, 0, L)
    x = x / (np.abs(x).max() + 1e-9)
    off = peak_t(x) if align == "peak" else 0.0
    i0 = int((at - off) * SR); s0 = max(0, -i0); i0 = max(0, i0)
    L = min(len(x) - s0, N - i0)
    if L > 0: sfx[i0:i0 + L] += x[s0:s0 + L] * gain

SEC = TM["SEC"]
place("whoosh05.wav", 0.12, 0.30)                    # opening punch
for s in SEC[1:]:
    place("whoosh04.wav", s, 0.38)                   # whip transitions between sections
    place("click05.wav", s + 0.04, 0.16, align="start")  # section marker tick
place("subdrop03.wav", TM["T_WORSE"], 0.55)          # worse.
place("glitch1.wav", TM["T_MIL"], 0.26)              # MILLIONAIRE flash
place("click01.wav", TM["T_HUGE"], 0.40)             # HUGE COMPANY
place("camclick.mp3", TM["T_COMP"], 0.40)            # comparing
place("whoosh01.wav", TM["T_CH3"], 0.30)             # into chapter card
place("shutter.wav", TM["T_3"], 0.55, maxlen=1.2, fade=0.3)  # 03
place("click05.wav", TM["T_TO"], 0.14, align="start")       # rule draws
place("impact03.wav", TM["T_20"], 0.42)              # 20
place("subdrop01.wav", TM["T_USED"], 0.50)           # used to be.
place("whoosh03.wav", TM["T_END"], 0.22)             # end plate
place("impact01.wav", TM["T_END"], 0.50)             # worth
place("click05.wav", TM["T_REM"], 0.12, align="start")

# ---- music: 104 BPM minimal pulse (felt keys + sub + soft kick/shaker), stops on "worth" ----
BPM = 104; beat = 60 / BPM
def note(m): return 440 * 2 ** ((m - 69) / 12)
prog = [[50, 57, 62, 65], [46, 53, 58, 62], [41, 48, 57, 60], [48, 55, 60, 64]]   # Dm Bb F C
bar = 4 * beat
music = np.zeros(N)
def env_exp(L, d): tt = np.arange(L) / SR; return np.exp(-tt / d) * np.clip(tt / 0.004, 0, 1)
# pad
pad = np.zeros(N)
for ci in range(int(DUR / (2 * bar)) + 2):
    ch = prog[ci % 4]; st = ci * 2 * bar
    e = np.clip((t - st) / 0.6, 0, 1) * np.clip((st + 2 * bar + 0.4 - t) / 0.4, 0, 1)
    for m in ch:
        for dt_ in (-0.06, 0.06):
            pad += e * np.sin(2 * np.pi * note(m) * 2 ** (dt_ / 12) * t) / 8
pad = sosfilt(butter(2, 1100, "low", fs=SR, output="sos"), pad)
# 8th-note keys arpeggio
keys = np.zeros(N)
step = beat / 2; k = 0
while k * step < DUR:
    st = k * step; ci = int(st / (2 * bar)) % 4; ch = prog[ci]
    m = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12][k % 4]
    i0 = int(st * SR); L = min(int(0.6 * SR), N - i0); tt = np.arange(L) / SR
    keys[i0:i0 + L] += (np.sin(2 * np.pi * note(m) * tt) + 0.3 * np.sin(4 * np.pi * note(m) * tt)) * env_exp(L, 0.16) * (0.9 if k % 2 == 0 else 0.6)
    k += 1
keys = sosfilt(butter(2, 2600, "low", fs=SR, output="sos"), keys)
# sub + kick + shaker
low = np.zeros(N); perc = np.zeros(N)
b = 0
while b * beat < DUR:
    st = b * beat; i0 = int(st * SR); ci = int(st / (2 * bar)) % 4
    L = min(int(0.45 * SR), N - i0); tt = np.arange(L) / SR
    if b % 2 == 0:
        f = 52 * (1 + 2.2 * np.exp(-tt * 30)); perc[i0:i0 + L] += np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(L, 0.12) * 0.9
    low[i0:i0 + L] += np.sin(2 * np.pi * note(prog[ci][0] - 12) * tt) * env_exp(L, 0.3) * 0.5
    j0 = int((st + beat / 2) * SR); Lh = min(int(0.06 * SR), N - j0)
    if Lh > 0: perc[j0:j0 + Lh] += sosfilt(butter(2, 7000, "high", fs=SR, output="sos"), rng.standard_normal(Lh)) * env_exp(Lh, 0.015) * 0.18
    b += 1
music = pad * 0.9 + keys * 0.55 + low * 0.5 + perc * 0.55
music *= np.clip(t / 0.15, 0, 1)
# drop out on "worth" for the payoff, short tail
cut = TM["T_END"]
music *= np.where(t < cut, 1.0, np.exp(-(t - cut) / 0.25))

# ---- voice ----
w = wave.open(WK + "voice_proc2.wav"); vs = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
voice = np.zeros(N); voice[:min(N, len(vs))] = vs[:N]
env = lfilter([1 - np.exp(-1 / (0.1 * SR))], [1, -np.exp(-1 / (0.1 * SR))], np.abs(voice))
duck = 1 - 0.5 * np.clip(env / 0.05, 0, 1)
mg = 10 ** (-24 / 20) / (np.sqrt(np.mean(music[: int(cut * SR)] ** 2)) + 1e-9)
mix = voice + music * mg * duck + sfx * 0.85
pk = np.abs(mix).max()
if pk > 0.97: mix = mix / pk * 0.97
with wave.open(WK + os.environ.get("MIXOUT", "mix2.wav"), "w") as o:
    o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR)
    o.writeframes((np.clip(np.stack([mix, mix], 1), -1, 1) * 32767).astype(np.int16).tobytes())
print("mix2 ok", round(pk, 3))
