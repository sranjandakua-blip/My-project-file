import json, copy
W = "/tmp/claude-0/s/385846606383/scratchpad/W"
TH = f"{W}/thr/v1.mp4"; PH = f"{W}/photos_board"
def photos(names):
    zs = [[1.0, 1.08], [1.12, 1.2], [1.08, 1.16], [1.0, 1.06]]
    return [{"_": f"board photo {n}", "img": f"{PH}/2G2A{n}.jpg", "b": 0.5, "flash": 0.5, "z": z} for n, z in zip(names, zs)]
def bursts(lst):
    out = []
    for x in lst:
        c, t = x[0], x[1]
        d = {"_": "burst", "c": c, "in": t, "b": 0.5}
        if len(x) > 2: d.update(x[2])
        out.append(d)
    return out
SMOKE = {"_": "race start smoke", "c": "606", "in": 9.0, "b": 1, "flash": 0.5}
CFG = {
 "female": dict(b0=40, drop=64, intro=
   [{"_": "HYROX KUALA LUMPUR hyperlapse (threads start)", "ext": TH, "in": 0.0, "b": 2, "sp": [[0, 0.82], [1, 0.82]]}]
   + photos(["0223", "0229", "0225", "0220"]) +
   [{"_": "countdown", "c": "606", "in": 2.85, "b": 2.5, "sp": [[0, 1.7], [1, 1.7]]},
    {"_": "F tunnel run", "c": "657", "in": 2.6, "b": 2},
    {"_": "F tunnel 2", "c": "640", "in": 4.0, "b": 1},
    {"_": "F close run", "c": "638", "in": 6.6, "b": 1},
    {"_": "F smile run", "c": "618", "in": 7.6, "b": 1}]
   + bursts([("612", 2.6), ("622", 4.6), ("636", 16.1), ("675", 4.2)]) +
   [{"_": "HYROX letters (threads)", "ext": TH, "in": 5.73, "b": 3.5, "sp": [[0, 1.007], [1, 1.007]]},
    SMOKE,
    {"_": "F pass run", "c": "655", "in": 6.5, "b": 2}]
   + bursts([("610", 2.0), ("630", 0.1), ("627", 16.3), ("645", 3.1), ("648", 0.2), ("662", 7.2), ("664", 22.2), ("667", 0.2)])),
 "male": dict(b0=69, drop=89, intro=
   [{"_": "HYROX KUALA LUMPUR hyperlapse (threads start)", "ext": TH, "in": 0.0, "b": 1.5, "sp": [[0, 0.95], [1, 0.95]]}]
   + photos(["0224", "0228", "0226", "0218"]) +
   [{"_": "countdown", "c": "606", "in": 2.85, "b": 2, "sp": [[0, 1.9], [1, 1.9]]},
    {"_": "M run HYROX KL", "c": "631", "in": 1.0, "b": 1.5},
    {"_": "M run profile", "c": "608", "in": 7.8, "b": 1},
    {"_": "M tunnel", "c": "640", "in": 3.2, "b": 1}]
   + bursts([("614", 1.2), ("622", 16.7), ("636", 7.8, {"z": [1.38, 1.42], "y": 0.85}), ("673", 3.5)]) +
   [{"_": "HYROX letters (threads)", "ext": TH, "in": 5.73, "b": 3, "sp": [[0, 1.03], [1, 1.03]]},
    SMOKE,
    {"_": "M run 2", "c": "608", "in": 8.6, "b": 1.5}]
   + bursts([("617", 2.8), ("611", 13.0), ("630", 18.2), ("647", 7.6), ("662", 4.6), ("666", 4.8), ("675", 11.2)])),
}
for r, C in CFG.items():
    v4 = json.load(open(f"{W}/{r}_v4.json"))
    intro = copy.deepcopy(C["intro"])
    for s in intro:
        s["look"] = "bw"
    nb = sum(s["b"] for s in intro)
    assert nb == C["drop"] - C["b0"], (r, nb)
    assert sum(s["b"] for s in v4["shots"][:2]) == 8 and v4["b0"] + 8 == C["drop"]
    body = []
    for s in v4["shots"][2:]:
        s = copy.deepcopy(s); s.pop("look", None); s["grade"] = "body"; body.append(s)
    if r == "male":   # user: remove the drinking clip (688) at the finish
        i = [k for k, x in enumerate(body) if x["c"] == "688"][0]
        body[i - 1]["b"] += 1; body[i + 1]["b"] += 1; del body[i]
    E = dict(v4, out=f"out/{r}_trial7.mp4", b0=C["b0"], drop_beat=C["drop"], grade="none", finish=False, nearest=True, raw_dir="raw", clip_glob="A_0021C{c}A*.MP4",
         rotate="transpose=2", landscape=["651", "652", "653", "694"],
             mix=f"build/{r}_trial7/mix.wav", shots=intro + body)
    json.dump(E, open(f"{W}/{r}_trial7.json", "w"), indent=1)
    print(r, len(E["shots"]), nb, "intro beats")
