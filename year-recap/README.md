# Year recap (4:3, 13.3 s)

One continuous pull-back: a walker cut out on white, a framed photo that grows into the full
background, photos flashing in and drifting outward, a 0-365 counter and 2026 rolling to 2027.

- `config.json`: text, size, length, photo layout (`seed`)
- `raws/photos/`: photos, used in filename order
- `raws/background.jpg`: the empty background from the walking clip
- `raws/walk/`: cut-out walking frames as transparent 4:3 PNGs, one per video frame. A drawn stand-in shows until these exist
- `node render.js` writes `out/recap.mp4`; `node render.js 0,120,399` writes stills to `frames/`

`raws/`, `frames/` and `out/` are not committed. Font: Anton (OFL).
