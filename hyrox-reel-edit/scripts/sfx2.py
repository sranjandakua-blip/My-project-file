#!/usr/bin/env python3
"""Sound design using the user's SFX library (dl_sfx/lib). Letter clicks from the Threads reference.
usage: sfx2.py edl.json"""
import json, os, sys, subprocess, numpy as np
from scipy.io import wavfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx as S   # music loader / filters / place()
SR = S.SR
LIB = os.environ.get("HYROX_SFX_LIB", "/tmp/claude-0/s/385846606383/scratchpad/dl_sfx/lib")
# Cue rules (labels come from each shot's "_" comment in the EDL):
#   first shot -> impact slam; "img" photos -> camera flash + shutter; "_" containing "letters" ->
#   whip hit + letter clicks (letters_sfx wav); "_" containing "smoke" -> steam burst;
#   other intro cuts: 0.5-beat -> click, longer -> whoosh; body: hit on each slow-mo snap,
#   whip sound on "whip" shots; riser + bass hit + slam on the drop.
_cache = {}
def L(name, maxdur=None):
    if name not in _cache:
        a = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", os.path.join(LIB, name), "-ac", "1",
                          "-ar", str(SR), "-f", "f32le", "-"]), np.float32).copy()
        if maxdur and len(a) > maxdur * SR:
            a = a[:int(maxdur * SR)]; f = int(0.3 * SR); a[-f:] *= np.linspace(1, 0, f)
        a /= np.abs(a).max() + 1e-9
        _cache[name] = (a, int(np.abs(a).argmax()))   # align the loudest point to the cue
    return _cache[name]

def radio_pump(mus, t, T, E, beats, t_m0, bl, drop):
    """Alternative intro music treatment (Partner reel):
    - intro: band-passed "radio" music (HP 450 Hz, LP 3.4 kHz, -2 dB) that pumps on every beat
      (sidechain-style dip of -6 dB recovering over ~0.3 s)
    - last 2 beats of the intro: the filter opens to full range, no pump
    - last half beat: tape-stop (the music slows to a halt) into the first orig-audio shot
    - after that: full-range music (ducked under any orig-audio shot), full from the drop"""
    from scipy import signal
    sos_h = signal.butter(2, 450, "high", fs=SR, output="sos")
    radio = S.lp(signal.sosfiltfilt(sos_h, mus, axis=0), 3400, 2) * 10 ** (-2 / 20)
    oa = [s["t0"] for s in T["shots"] if s.get("orig_audio") and s["t0"] < drop]
    ie = min(oa) if oa else drop                      # end of the intro
    o0 = ie - 2 * bl
    w = np.clip((t - o0) / (ie - o0), 0, 1)[:, None]  # 0 = radio, 1 = full
    pump = np.ones(len(t))
    for b in beats:
        tb = b - t_m0
        if 0 <= tb < o0:
            m = (t >= tb) & (t < tb + 0.6)
            pump[m] = np.minimum(pump[m], 1 - 0.5 * np.exp(-(t[m] - tb) / 0.11))
    out = radio * (1 - w) * pump[:, None] + mus * w
    if oa:                                             # tape stop into the orig-audio shot
        L_ = 0.5 * bl; i0, i1 = int((ie - L_) * SR), int(ie * SR)
        tau = np.arange(i1 - i0) / SR
        pos = (ie - L_) + tau - tau ** 2 / (2 * L_)    # speed falls linearly 1 -> 0
        for ch in range(out.shape[1]):
            out[i0:i1, ch] = np.interp(pos, t, mus[:, ch])
        fade = np.ones(i1 - i0); fade[-int(0.03 * SR):] = np.linspace(1, 0, int(0.03 * SR))
        out[i0:i1] *= fade[:, None]
    return out


def hp_gap(mus, t, E, bl, drop):
    """Style C intro music treatment ("cinematic letterbox"):
    - intro: thin, bass-less music (high-pass 280 Hz, -1.5 dB): the low end is held back
    - last 2 beats: the low end slides back in
    - "gap_b" beats (default 0.5) of silence right before the drop (SFX still play),
      so the drop lands out of nothing"""
    from scipy import signal
    sos_h = signal.butter(2, 280, "high", fs=SR, output="sos")
    thin = signal.sosfiltfilt(sos_h, mus, axis=0) * 10 ** (-1.5 / 20)
    gap = E.get("gap_b", 0.5) * bl
    o0, o1 = drop - gap - 2 * bl, drop - gap
    w = np.clip((t - o0) / (o1 - o0), 0, 1)[:, None] ** 2
    out = np.where((t < drop)[:, None], thin * (1 - w) + mus * w, mus)
    f = int(0.015 * SR)
    g = np.ones(len(t))
    g[(t >= drop - gap) & (t < drop)] = 0.0
    i0, i1 = int((drop - gap) * SR), int(drop * SR)
    g[i0:i0 + f] = np.linspace(1, 0, f)   # music comes back hard on the drop
    return out * g[:, None]


def main(edl):
    global LIB
    base = os.path.dirname(os.path.abspath(edl)); E = json.load(open(edl))
    if E.get("sfx_lib"):
        LIB = E["sfx_lib"] if os.path.isabs(E["sfx_lib"]) else os.path.join(base, E["sfx_lib"])
    mdir = os.path.join(base, os.path.dirname(E["music"]))
    name = os.path.splitext(os.path.basename(edl))[0]
    T = json.load(open(os.path.join(base, "build", name, "timeline.json")))
    beats = json.load(open(os.path.join(base, E["beats"])))
    total, t_m0, drop = T["total"], T["t_music0"], T["drop_t"]
    bl = beats[E["drop_beat"]] - beats[E["drop_beat"] - 1]
    n = int(round(total * SR)); t = np.arange(n) / SR
    mus = S.load(os.path.join(base, E["music"]), t_m0, total)
    # music lightly damped before the drop, opening over the last 2 beats
    stages = [S.lp(mus, 3800, 2), S.lp(mus, 6500, 2), S.lp(mus, 11000, 2), mus]
    o0 = drop - 2 * bl
    k = np.clip((t - o0) / (drop - o0), 0, 1) * 3
    out = np.zeros_like(mus)
    for i, st in enumerate(stages):
        w = np.clip(1 - np.abs(k - i), 0, 1)
        if i == 3: w = np.where(t >= drop, 1.0, w)
        if i == 0: w = np.where(t < o0, 1.0, w)
        out += st * w[:, None]
    out *= np.where(t < drop, 10 ** (-3 / 20) + (1 - 10 ** (-3 / 20)) * np.clip((t - o0) / (drop - o0), 0, 1) ** 2, 1.0)[:, None]
    if E.get("music_fx") == "radio_pump":
        out = radio_pump(mus, t, T, E, beats, t_m0, bl, drop)
    elif E.get("music_fx") == "hp_gap":
        out = hp_gap(mus, t, E, bl, drop)
    # shots with "orig_audio": play the clip's own camera sound, music ducked underneath
    #   "orig_db": loudness to bring the camera sound to (RMS dBFS, default -17)
    #   "duck_db": how far the music drops under it (default -12); it comes back over the
    #   shot's last 1.5 beats (into the drop when the shot ends on it)
    orig = np.zeros_like(mus)
    duck = np.ones(n)
    for s in T["shots"]:
        if not s.get("orig_audio") or "c" not in s:
            continue
        import reel as R
        R.RAW = os.path.join(base, E.get("raw_dir", "raw")); R.CLIP_GLOB = E.get("clip_glob")
        t0, t1 = s["t0"], s["t1"]; d = t1 - t0
        spd = s.get("sp", [[0, 1], [1, 1]])[0][1]
        a = np.frombuffer(subprocess.check_output([
            "ffmpeg", "-v", "error", "-ss", f"{s['in']:.3f}", "-t", f"{d * spd:.3f}", "-i", R.clip_path(s["c"]),
            "-vn", "-af", f"highpass=f=70,atempo={spd}" if abs(spd - 1) > 1e-3 else "highpass=f=70",
            "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]), np.float32).reshape(-1, 2).copy()
        rms = np.sqrt(np.mean(a ** 2)) + 1e-9
        a *= 10 ** (s.get("orig_db", -17) / 20) / rms
        fi, fo = int(0.04 * SR), int(min(0.35, d / 4) * SR)
        a[:fi] *= np.linspace(0, 1, fi)[:, None]; a[-fo:] *= np.linspace(1, 0, fo)[:, None]
        s0 = int(round(t0 * SR)); e = min(n, s0 + len(a)); orig[s0:e] += a[:e - s0]
        g = 10 ** (s.get("duck_db", -12) / 20)
        r0, r1 = t1 - 1.5 * bl, t1
        env = np.where((t >= t0) & (t < t1), g, 1.0)
        env = np.where((t >= r0) & (t < r1), g + (1 - g) * ((t - r0) / (r1 - r0)) ** 2, env)
        dn = (t >= t0 - 0.12) & (t < t0)
        env = np.where(dn, 1 - (1 - g) * (t - (t0 - 0.12)) / 0.12, env)
        duck = np.minimum(duck, env)
    out *= duck[:, None]
    out += orig
    fx = np.zeros_like(mus); P = S.place; rng = np.random.default_rng(3)
    whooshes = ["Whoosh_13_Quick_Deep.wav", "Whoosh_15_Quick_A.wav"]; wi = 0
    first_photo = True
    def letters(s, t0, gain=-3):
        lsp = s.get("sp", [[0, 0.975]])[0][1]
        lf = os.path.join(mdir, f"thr_letters_sfx_{lsp:.3f}.wav")
        if not os.path.exists(lf):
            lf = os.path.join(mdir, "thr_letters_sfx.wav")
        if E.get("letters_sfx"):
            lf = os.path.join(base, E["letters_sfx"])
        sr, ref = wavfile.read(lf)
        ref = ref[:int(round((s["t1"] - t0) * SR))]
        s0 = int(round(t0 * SR)); e = min(n, s0 + len(ref)); fx[s0:e] += ref[:e - s0] * 10 ** (gain / 20)
    for i, s in enumerate(T["shots"]):
        t0 = s["t0"]; lab = s.get("_", "")
        if "sfx" in s:
            # explicit cues: [file, offset s (or "end"/"end-0.05" = from shot end), gain dB, (max dur s), (pan)]
            # file "letters" = the letter clicks from the reference
            for c in s["sfx"]:
                at = s["t1"] + float(c[1][3:] or 0) if isinstance(c[1], str) else t0 + c[1]   # "end", "end-0.05"
                if c[0] == "letters":
                    letters(s, at, c[2]); continue
                P(fx, L(c[0], c[3] if len(c) > 3 and c[3] else None), at, c[2], pan=c[4] if len(c) > 4 else 0)
            if t0 >= drop - 1e-3:
                if "_drop" in s:
                    P(fx, L("Hits_Essential_Hit_2.wav"), t0 + s["_drop"], -16)
                if s.get("whip"):
                    P(fx, L("Whoosh_25_Cool_Whip_A.wav"), s["t1"] - 0.06, -12, pan=0.35)
            continue
        if i == 0:
            P(fx, L("Cinematic_SFX_Copy_of_Hit_Impact_Slam_01.wav"), 0.02, -7); continue
        if t0 < drop - 1e-3:
            if s.get("orig_audio"):
                P(fx, L(whooshes[0], 1.6), t0, -14)
            elif "img" in s:
                if first_photo:
                    P(fx, L("Camera_Effects_Camera_Flash.mp3"), t0, -9); first_photo = False
                P(fx, L("Camera_Effects_mixkit-camera-shutter-hard-click-1430.mp3"), t0, -8, pan=rng.uniform(-.3, .3))
            elif "letters" in lab:
                P(fx, L("Whoosh_23_Whip_Hit.wav"), t0 + 0.04, -11)
                letters(s, t0)
            elif "smoke" in lab:
                P(fx, L("Cinematic_SFX_Copy_of_H2W_Burst_Impact_Steam_Release_01.wav"), t0, -5)
            elif s["b"] <= 0.5:
                P(fx, L("Transition_SFX_click-for_transitions.MP3"), t0, -13, pan=rng.uniform(-.4, .4))
            else:
                P(fx, L(whooshes[wi % 2], 1.6), t0, -11, pan=rng.uniform(-.4, .4)); wi += 1
        else:
            if "_drop" in s:
                P(fx, L("Hits_Essential_Hit_2.wav"), t0 + s["_drop"], -16)
            if s.get("whip"):
                P(fx, L("Whoosh_25_Cool_Whip_A.wav"), s["t1"] - 0.06, -12, pan=0.35)
    drop_sfx = E.get("drop_sfx", [["Risers_Riser_Short_01.wav", 0, -7], ["Cinematic_SFX_Copy_of_Bass_Hit.wav", 0, -4, 3.0],
                                  ["Cinematic_SFX_Copy_of_Hit_Impact_Slam_01.wav", 0, -8]])
    for c in drop_sfx:
        P(fx, L(c[0], c[3] if len(c) > 3 else None), drop + c[1], c[2])
    mix = out + fx
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    dst = os.path.join(base, E["mix"]); wavfile.write(dst, SR, mix.astype(np.float32))
    print("wrote", dst)

if __name__ == "__main__":
    main(sys.argv[1])
