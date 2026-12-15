import json, copy
W = "/tmp/claude-0/s/385846606383/scratchpad/W"
v4 = json.load(open(f"{W}/couple_v4.json"))
HL = f"{W}/r/ref2.mp4"; TH = f"{W}/thr/v1.mp4"
intro = [
 {"_": "HYROX KUALA LUMPUR hyperlapse (threads start)", "ext": TH, "in": 0.0, "b": 2, "sp": [[0, 0.91], [1, 0.91]]},
 {"_": "board photo blur", "img": f"{W}/photos_board/2G2A0221.jpg", "b": 0.5, "flash": 0.5, "z": [1.0, 1.08]},
 {"_": "board photo colour", "img": f"{W}/photos_board/2G2A0228.jpg", "b": 0.5, "flash": 0.5, "z": [1.12, 1.2]},
 {"_": "board photo bw", "img": f"{W}/photos_board/2G2A0227.jpg", "b": 0.5, "flash": 0.5, "z": [1.12, 1.2]},
 {"_": "board photo runners", "img": f"{W}/photos_board/2G2A0218.jpg", "b": 0.5, "flash": 0.5, "z": [1.0, 1.06]},
 {"_": "countdown (steady part)", "c": "606", "in": 2.85, "b": 2.5, "sp": [[0, 1.6], [1, 1.6]]},
 {"_": "both run", "c": "624", "in": 1.6, "b": 2},
 {"_": "tunnel M", "c": "640", "in": 3.4, "b": 1},
 {"_": "tunnel F", "c": "640", "in": 4.4, "b": 1},
 {"_": "burst", "c": "616", "in": 1.0, "b": 0.5},
 {"_": "burst", "c": "622", "in": 5.4, "b": 0.5},
 {"_": "burst", "c": "636", "in": 26.0, "b": 0.5},
 {"_": "burst", "c": "673", "in": 3.8, "b": 0.5},
 {"_": "HYROX letters (threads)", "ext": TH, "in": 5.73, "b": 4, "sp": [[0, 0.975], [1, 0.975]]},
 {"_": "race start smoke", "c": "606", "in": 9.0, "b": 1, "flash": 0.5},
 {"_": "both run 2", "c": "624", "in": 2.8, "b": 1.5},
 {"_": "tunnel F close", "c": "657", "in": 3.4, "b": 1.5},
] + [{"_": "burst", "c": c, "in": t, "b": 0.5} for c, t in
     [("612", 2.4), ("614", 1.1), ("630", 9.0), ("659", 3.2), ("666", 12.6), ("675", 1.0), ("664", 6.2)]]
for s in intro:
    s["look"] = "bw"           # intro in black & white
assert sum(s["b"] for s in intro) == 24, sum(s["b"] for s in intro)
body = []
for s in v4["shots"][4:]:          # approved v4 couple sequence from the drop on (no fast cuts)
    s = copy.deepcopy(s); s.pop("look", None); s["grade"] = "body"
    body.append(s)
E = dict(v4, out="out/couple_trial7.mp4", b0=37, drop_beat=61, grade="none", finish=False, nearest=True, raw_dir="raw", clip_glob="A_0021C{c}A*.MP4",
         rotate="transpose=2", landscape=["651", "652", "653", "694"],
         mix="build/couple_trial7/mix.wav", shots=intro + body)
json.dump(E, open(f"{W}/couple_trial7.json", "w"), indent=1)
print(len(E["shots"]), sum(s["b"] for s in E["shots"]))
