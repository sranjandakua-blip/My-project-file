#!/usr/bin/env python3
"""Build a reel EDL from a short per-job plan, and check it before rendering.

usage: build_edl.py plan.json            -> writes <W>/<name>.json (W = folder of the plan)

plan.json (all paths relative to W unless absolute):
{
  "name": "couple",                      # EDL / output name
  "music": "mus/couple.wav", "beats": "mus/couple_beats.json",
  "b0": 37, "drop_beat": 61,             # music start beat and drop beat (intro = drop - b0 beats)
  "raw_dir": "raw", "clip_glob": "A_0021C{c}A*.MP4", "rotate": "transpose=2",
  "landscape": ["651", "694"],           # clips that are real landscape shots
  "excluded": "usable_excluded.txt",     # from exclude.py: build fails if a shot uses one
  "no_footage": [6],                     # optional: stations not filmed in this raw folder (skipped, warned)
  "end_beats": 4,                        # black end card under the CTA
  "sfx_lib": "../dl_sfx/lib",            # optional: SFX library folder (else HYROX_SFX_LIB env)
  Label shots with "_": the SFX mixer puts letter clicks on a shot whose "_" contains "letters"
  and a steam burst on one whose "_" contains "smoke".
  "intro": [ ...shots... ],              # get look "bw" automatically
  "body":  [ ...shots... ]               # get grade "body" automatically; each needs "station":
                                         # 1 SkiErg, 2 Sled Push, 3 Sled Pull, 4 Burpee Broad Jumps,
                                         # 5 Rowing, 6 Farmers Carry, 7 Sandbag Lunges, 8 Wall Balls,
                                         # "finish", "cta" -- checked to be complete and in this order
}
Shot forms (b = length in beats):
  {"c":"612","in":2.4,"b":0.5}                                    real-time cut
  {"c":"606","in":2.85,"b":2.5,"sp":[[0,1.6],[1,1.6]]}            constant speed
  {"c":"622","peak":7.8,"b":4,"drop_b":1,"slow":0.25,"whip":true} hero: 1x -> snap to slow-mo on the beat
  {"ext":"thr/v1.mp4","in":5.73,"b":4,"sp":[[0,0.975],[1,0.975]]} external insert
  {"img":"photos/2G2A0228.jpg","b":0.5,"flash":0.5,"z":[1.12,1.2]} photo flash cut
  optional on any: "x"/"y" framing 0..1, "z":[z0,z1] push-in, "flash", "_" comment
"""
import json, os, sys

plan_path = sys.argv[1]
W = os.path.dirname(os.path.abspath(plan_path))
P = json.load(open(plan_path))


def absp(p):
    return p if os.path.isabs(p) else os.path.join(W, p)


errs = []
intro, body = [], []
for s in P.get("intro", []):
    s = dict(s); s["look"] = "bw"; s.pop("grade", None); intro.append(s)
for s in P.get("body", []):
    s = dict(s); s.pop("look", None); s["grade"] = "body"; body.append(s)
for s in intro + body:
    for k in ("ext", "img"):
        if k in s:
            s[k] = absp(s[k])
            if not os.path.exists(s[k]):
                errs.append(f"missing file {s[k]}")
    if "b" not in s:
        errs.append(f"shot without b: {s}")
    if "c" in s and "in" not in s and "peak" not in s:
        errs.append(f"clip {s['c']} needs in or peak")

import glob
raw = absp(P.get("raw_dir", "raw"))
VEXT = (".mp4", ".mov", ".mxf", ".m4v", ".avi", ".mts")
for s in intro + body:
    if "c" not in s:
        continue
    c = str(s["c"])
    if c.upper() == "CLIP":
        errs.append(f"placeholder CLIP not filled in: {s.get('_', s)}")
        continue
    if os.path.isdir(raw):
        pats = [P["clip_glob"]] if P.get("clip_glob") else ["*C{c}A*", "*{c}*"]
        found = []
        for pat in pats:
            found = [x for x in glob.glob(os.path.join(raw, pat.format(c=c))) if x.lower().endswith(VEXT)]
            if len(found) == 1:
                break
        if len(found) != 1:
            errs.append(f"clip {c}: {len(found)} files match in {raw}")

# fixed HYROX station order, the same for every edit
STATIONS = {1: "SkiErg", 2: "Sled Push", 3: "Sled Pull", 4: "Burpee Broad Jumps", 5: "Rowing",
            6: "Farmers Carry", 7: "Sandbag Lunges", 8: "Wall Balls", 9: "Finish", 10: "CTA"}
ORDER = {"finish": 9, "cta": 10}
seq = []
for s in body:
    st = s.get("station")
    k = ORDER.get(str(st).lower(), st) if st is not None else None
    if k not in STATIONS:
        errs.append(f"body shot needs \"station\" 1-8, \"finish\" or \"cta\": {s.get('_', s)}")
        continue
    seq.append(k)
if seq:
    if seq != sorted(seq):
        errs.append("body is out of station order: " + " > ".join(STATIONS[k] for k in seq))
    # "no_footage": [6] in the plan = that station was not filmed in this job's raw folder;
    # it is skipped with a warning instead of failing (say so to the user when delivering)
    nf = [int(k) for k in P.get("no_footage", [])]
    for k in nf:
        print(f"WARNING: no footage for station {k} {STATIONS[k]}: skipped in this reel")
    miss = [STATIONS[k] for k in range(1, 10) if k not in seq and k not in nf]
    if miss:
        errs.append("stations missing from the body: " + ", ".join(miss))
    if seq[-1] != 10:
        errs.append("the body must end with the CTA shot (station \"cta\")")

ib = sum(s["b"] for s in intro)
need = P["drop_beat"] - P["b0"]
if intro and abs(ib - need) > 1e-6:
    errs.append(f"intro is {ib} beats but drop_beat - b0 = {need}: change shot lengths")

if P.get("excluded"):
    bad = set(open(absp(P["excluded"])).read().split())
    used = [s["c"] for s in intro + body if "c" in s and str(s["c"]) in bad]
    if used:
        errs.append(f"EXCLUDED clips used: {sorted(set(used))}")

beats = json.load(open(absp(P["beats"])))
total_b = ib + sum(s["b"] for s in body) + P.get("end_beats", 4)
if P["b0"] + total_b + 1 >= len(beats):
    errs.append(f"music too short: needs beat {P['b0'] + total_b:.1f}, track has {len(beats)}")

name = P["name"]
E = {
    "out": f"out/{name}.mp4", "music": P["music"], "beats": P["beats"],
    "b0": P["b0"], "drop_beat": P["drop_beat"],
    "grade": "none", "finish": False, "nearest": True,
    "raw_dir": P.get("raw_dir", "raw"), "rotate": P.get("rotate", "transpose=2"),
    "landscape": [str(c) for c in P.get("landscape", [])],
    "end": {"b": P.get("end_beats", 4), "title": "", "sub": ""},
    "fade_out": P.get("fade_out", 1.4),
    "mix": f"build/{name}/mix.wav",
    "shots": intro + body,
}
if P.get("clip_glob"):
    E["clip_glob"] = P["clip_glob"]
for k in ("pre", "sfx_lib", "letters_sfx", "music_fx", "drop_sfx", "gap_b"):
    if k in P:
        E[k] = P[k]

if errs:
    print("PLAN ERRORS:\n  " + "\n  ".join(errs))
    sys.exit(1)
out = os.path.join(W, f"{name}.json")
json.dump(E, open(out, "w"), indent=1)
spb = (beats[P["b0"] + 8] - beats[P["b0"]]) / 8
print(f"wrote {out}: {len(intro)} intro + {len(body)} body shots, "
      f"intro {ib} b, total {total_b} b (~{total_b * spb:.1f} s)")
