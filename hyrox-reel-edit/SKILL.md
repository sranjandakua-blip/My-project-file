---
name: hyrox-reel-edit
description: Edit raw HYROX race footage into 9:16 beat-synced Instagram reels (couple, female, male) in the user's approved style. The intro is black and white with fast cuts, an event-banner hyperlapse, board-photo flash cuts, letter-by-letter HYROX and the race-start smoke. After the drop, the 8 stations always run in the fixed HYROX order (SkiErg → Sled Push → Sled Pull → Burpee Broad Jumps → Rowing → Farmers Carry → Sandbag Lunges → Wall Balls → Finish); each shot plays at normal speed and then snaps into slow-mo, with a subtle contrast and vibrance grade, SFX from the user's library, and a HYROX / <CITY> CTA. Every job brings its own raw Drive folder and its own "files not to use" list, and the shots are picked fresh from that footage. Use it for any new HYROX event edit, or to re-cut or fix one.
---

# HYROX reel edit: playbook

This is a reusable style and workflow. **Each new edit has its own raw folder and its own list of clips not to use.** So never reuse clip numbers from an earlier job: log the new footage, pick shots from it, and build the reels with the bundled tools. The first job (HYROX Kuala Lumpur, Dec 2026) is kept in `examples/kuala-lumpur/` as the worked reference.

```
hyrox-reel-edit/
  SKILL.md
  scripts/      lsdrive.py  exclude.py  dl.sh  log_clips.py  strips.sh  motion.py
                build_edl.py  reel.py  sfx.py  sfx2.py  thr_sfx.py  cta_png.py  cta.py  set_workdir.sh
  templates/    plan_template.json     (the approved reel structure with blanks to fill)
  assets/       cta.png (KL)  sfx_library_picks.tsv
  examples/kuala-lumpur/   final EDLs, generators, shot log, clip IDs (reference only)
```

---

## 0. Start of every job: collect the inputs

Get these from the user's message, or ask in one short question if any are missing:

| Input | Notes |
|---|---|
| **Raw folder** (Drive link) | It changes every job. It usually holds `Videos/` and maybe `Photos/`. |
| **Files not to use** | A PDF, list, screenshot or doc, usually in the edit folder. It changes every job. **Every clip on it is banned.** |
| Edit / reference folder | References, `Music`, SFX library link, sequence reference. |
| Music | One track per reel. Never reuse an earlier job's music unless asked. |
| Reels wanted + athletes | E.g. couple / female / male; how to recognise each athlete. |
| Event city | For the CTA (`HYROX` / `<CITY>`) and the banner / board shots. |
| Final file names | E.g. `couple reel final`, `<Name> final`. |

The **station sequence is fixed and the same for every edit** (§3a). You don't need to ask for it.

If the user says "wait for my command", prepare everything (download, log, plan) but don't render until they say go.

---

## 1. Job workflow (commands)

Use a work dir `W` (for example `<scratchpad>/W`). If you use the bundled KL example files, first run `bash scripts/set_workdir.sh <scratchpad>` to repoint their old absolute paths.

1. **List the raw folder:** `python3 -I scripts/lsdrive.py <rawFolderId> > W/listing.tsv`.
   - This works for public folders; it reads `embeddedfolderview`.
   - For private folders, use the Google Drive connector `search_files` with `'<folderId>' in ancestors`.
2. **Apply the "files not to use" list:**
   - Download the PDF or list (gdown, or the Drive connector's `download_file_content`).
   - Run `python3 -I scripts/exclude.py W/listing.tsv W/notuse.pdf -o W/usable.tsv`. It reads PDF text, scanned PDFs and images (via OCR) and plain text.
   - It matches by file name **and** clip number. It prints `N videos, X excluded, Y usable`, plus any names in the document that matched no file. **Show the user the excluded numbers if anything looks off.**
   - It writes `usable.tsv` and `usable_excluded.txt`. `build_edl.py` refuses any plan that uses an excluded clip.
3. **Download the usable clips:** `bash scripts/dl.sh W/usable.tsv W/raw`.
   - This works for public files (gdown, 4 at a time). Private files need the Drive connector, one at a time.
   - Download only the usable clips.
4. **Probe and log the footage:** `python3 -I scripts/log_clips.py W/raw W/log --rotate transpose=2`.
   - Read `W/log/clips.tsv` for size, fps, duration and codec, then view every `W/log/sheets/<key>.jpg`.
   - Choose the rotation from the first sheet: `transpose=2` for the KL Canon, otherwise `transpose=1` or `none`. Re-run if the sheets come out sideways.
   - Write `W/shotlog.md` grouped by the fixed station codes (§3a: SKI, PUSH, PULL, BBJ, ROW, FARM, LUNGE, WALL, plus RUN, START, FINISH) with: station → clips, athlete(s) in each, good moments (source seconds), action peaks, and the special shots: countdown, race-start smoke, event banner/board, finish board, celebration/CTA shot.
   - Note bad moments: bystander blocking, athlete out of frame, shaky, drinking/eating, unflattering.
   - Use `RAW=W/raw ROT=transpose=2 bash scripts/strips.sh out.jpg "<key> <start> <dur>" …` for 10 fps strips to find exact in/peak times.
5. **Music:**
   - Beat grid: `librosa.beat.beat_track` → JSON list of beat times (`W/mus/<reel>_beats.json`).
   - Pick `b0` (the beat where the reel starts, about 10–12 s before the track's drop) and `drop_beat` (the big drop). Intro = `drop_beat − b0` beats: 20–24 (at a slow tempo, e.g. 85 BPM, about 16 beats ≈ 11 s).
   - librosa can lock onto the wrong tempo (it said 112 BPM for an 85 BPM track). Check it against the kick: low-pass the track at 120 Hz, detect onsets and fit `t0 + k·P` over the whole track. A produced track has a constant grid. Write the beat list from that fit.
   - **Check the lyrics** with faster-whisper (`WhisperModel("small")`, `word_timestamps=True`; pass the audio as an array, because file decoding fails with this PyAV). **No explicit words in a reel.** If one falls inside the reel, splice the music on a phrase-aligned beat (same position in the 16-beat phrase) to a clean section, e.g. to the last chorus. Cut about 0.1 s after the beat, use a 30 ms crossfade, then transcribe the result to confirm the seam reads naturally. See `examples/kl-doubles/music_splice.py`.
   - A music file from YouTube: the user uploads it to the edit folder's Music folder (don't bypass YouTube sign-in or DRM). Tell the user that commercial tracks need rights or Instagram's licensed audio.
6. **Inserts and photos:**
   - Event banner hyperlapse and letter-by-letter HYROX clip: from the job's references, or the KL Threads video if the user wants the same ones.
   - Board photos: the city banner / board JPGs from the raw `Photos`, resized to ~1600 px wide.
   - Letter clicks: `python3 -I scripts/thr_sfx.py <letters.mp4> <t0> <t1> <speed> W/mus/thr_letters_sfx_<speed>.wav`.
7. **Plan each reel:**
   - Copy `templates/plan_template.json` to `W/<reel>_plan.json` and fill every `CLIP`, `in`, `peak` and photo from the shot log.
   - Set `clip_glob` (how a clip key maps to a file name), `rotate` and `landscape` for this camera.
   - Then run `python3 -I scripts/build_edl.py W/<reel>_plan.json`. It checks:
     - intro beats = drop − b0;
     - no excluded clips;
     - no placeholders left;
     - every station 1–8 is present and in the fixed order, followed by finish, then cta;
     - every clip key resolves to exactly one file;
     - the music is long enough.
8. **Render:** `python3 -I scripts/reel.py W/<reel>.json`. This takes 8–12 min per reel; run reels in parallel.
   - `reel.py W/<reel>.json 3,7` re-renders only segments 3 and 7.
   - `999` = re-concat and remux only.
9. **Sound:**
   - `HYROX_SFX_LIB=<lib dir> python3 -I scripts/sfx2.py W/<reel>.json` (or set `sfx_lib` in the plan).
   - Then `python3 -I scripts/reel.py W/<reel>.json 999` to mux the mix.
10. **CTA and final export:**
    - `python3 -I scripts/cta_png.py W/cta.png "<CITY>"`.
    - Then `python3 -I scripts/cta.py W/out/<reel>.mp4 "exports/<final name>.mp4" <cta_t0> W/cta.png`.
    - `cta_t0` = `t0` of the last shot before the end card, from `W/build/<reel>/timeline.json`.
11. **QA (§7), then send** with SendUserFile (`display: render`).

**Deleting a shot the user flags** (they often send a screenshot):
1. Find it by matching the frame to the contact sheets or the timeline.
2. Remove it from the plan and give its beats to the neighbouring shots, so the total and the intro beat count stay the same.
3. Rebuild the EDL.
4. Re-render from that segment index onwards, because later segment numbers shift. Then rerun sfx2 → `999` → cta.

Add the clip and moment to the job's "avoid" notes so it never comes back.

---

## 2. Output specs

| Item | Value |
|---|---|
| Format | 1080×1920, 25 fps, H.264 High, `-crf 18 -maxrate 16M -bufsize 32M -preset slow`, yuv420p, `+faststart` |
| Audio | AAC 256k 48 kHz, **−14 LUFS**, true peak ≈ −1 dB (done by `cta.py`) |
| Length | ~54–60 s: intro ~11 s, then 8 stations + finish + CTA, then a 4–6 beat black end card |
| CTA | "HYROX" above "<CITY>", centred. **The HYROX ink width must equal the city line width exactly** (`cta_png.py` does it). It fades in at the start of the last shot with a 38 % dim, and holds over the end card. |

Keep exports out of git (`exports/` in `.git/info/exclude`). Don't commit media.

---

## 3. The approved style (apply to every job)

### 3a. Station sequence: the same for every edit

The body always follows the HYROX race order below. It is never reordered or skipped, and it ends with finish → CTA. Every body shot in a plan carries `"station"` (1–8, `"finish"`, `"cta"`); `build_edl.py` rejects a plan that is out of order or missing a station. Use 1–3 shots per station (a hero, plus 1–2 other angles or athletes), 3–7 beats each. Give the first one or two stations the longest shots, because they land on the drop.

| # | Station (code) | What it looks like (for logging) | Slow-mo peak: put `peak` here | Good 2nd angles |
|---|---|---|---|---|
| 1 | **SkiErg** (SKI) | Athlete at the tall ski machine, pulling two handles down from overhead | Bottom of the double-arm pull: arms driven past the hips, body hinged, face straining | Face close-up, side profile, both partners side by side |
| 2 | **Sled Push** (PUSH) | Pushing a weighted sled by its two vertical poles, body low and leaning in | Full leg drive: back leg straight, body at ~45°, sled moving | Low angle from the front, the feet driving, a wide shot under the arch |
| 3 | **Sled Pull** (PULL) | Standing in a box and pulling the sled in hand over hand with a rope | The rope snapping tight on a big pull, body leaning back | Rope and hands close-up, the athlete walking the rope back |
| 4 | **Burpee Broad Jumps** (BBJ) | Chest to the floor, then a two-foot jump forward, repeated down the lane | The athlete in the air at the top of the jump, or the landing | Face at the bottom of the burpee, a wide shot down the lane |
| 5 | **Rowing** (ROW) | Seated on the rowing machine | End of the drive (legs straight, handle at the chest, lean back), or the exhausted face | Side-on stroke, face close-up |
| 6 | **Farmers Carry** (FARM) | Walking fast carrying two heavy kettlebells | A stride with the bells swinging and the grip and shoulders loaded | Hands and bells close-up, walking towards the camera |
| 7 | **Sandbag Lunges** (LUNGE) | Walking lunges with a sandbag on the shoulders | The bottom of the lunge (knee to the floor), or driving up out of it | Face under the bag, wristband or arm close-up |
| 8 | **Wall Balls** (WALL) | Squat, then throw the medicine ball up to the target on the wall | The release: arms fully extended, ball leaving the hands (or the ball hitting the target) | Squat depth, catch and re-squat, partner throws |
| — | **Finish** (FINISH) | Finish arch or results board, crossing the line | The board readable on screen, or the moment of crossing | Couple crossing together |
| — | **CTA shot** | Celebration: jump, hug, smile, breath | The jump or the smile, timed under the CTA fade | — |

Running and roxzone footage (RUN), the countdown and the start (START) are for the **intro only**. Intro bursts can use any station, in any order.

### 3b. Reel structure

#### Intro (b0 → drop): black and white, fast cuts, about 24 beats

The order is in `templates/plan_template.json`:
1. Event banner hyperlapse (1.5–2 beats).
2. **4 board-photo flash cuts** (0.5 beat each, white flash, slow push-in).
3. **Countdown**: steady part only, sped up 1.6–1.9×.
4. Athlete running / tunnel shots (1–2 beats each).
5. A burst of 4 × 0.5-beat station clips.
6. **Letter-by-letter HYROX** (3–4 beats).
7. Race-start smoke (1 beat, flash).
8. Running shot and close-up, then a burst of 6–8 × 0.5-beat station clips into the drop.

Rules for the intro:
- Each reel's intro uses **its own athlete's clips** and a **different photo set and order**.
- **Each reel's intro must also look and sound different.** This holds across jobs too: a new job's reel gets a style the user hasn't seen yet, or a clear variation. The user rejected intros that "look similar". Give each reel its own:
  - opening shot;
  - transition effect;
  - speed curves;
  - SFX palette;
  - music damping.

  Keep only the identity elements (B&W, banner, board photos, letters, countdown, smoke). Three intro styles exist so far, below. A further reel needs a fourth style or a clear variation. Mix effects from §5.

  | | **Style A "flash"** (couple, Jason) | **Style B "glitch-punch"** (Partner) | **Style C "cinematic letterbox"** (KL Doubles) |
  |---|---|---|---|
  | Opening shot | Banner hyperlapse + impact slam | The athlete's face, 2.2× → 0.3× speed ramp, 2-frame invert glitch, metal-reverb hit | The athlete running past the city board in 0.5× slow-mo, inside 2.35:1-style letterbox bars (`bars: 0.30`), old film-camera sound + dark airy whoosh |
  | Order | banner → 4 photos → countdown → runs → bursts → letters → smoke → runs → bursts | face → letters → banner (accelerating zoom) → 3 photos → countdown → smile run → bursts → smoke → run → bursts → 0.25-beat stutter | board run → banner (echo trails) → letters → slow face push-in → **freeze frame on the song's vocal cue** ("You ready?") → 4 stop-motion photos → echo-trail bursts → race-start cannons on "Let's go!" → ½-beat **silence** → bars slide open on the drop |
  | Transitions | White flash cuts, straight cuts | Zoom punches (`z` 1.2–1.35 → 1.0, `z_ease: out`), directional motion-blur in/out, invert frames, beat pulses | Letterbox bars for the whole intro, opening into the drop (`bars: {"h":0.30,"open":0.22}`); RGB split at hits (`rgb` 12–14); ghost trails (`echo` 0.7–0.75); black film-gate flicker on stills (`strobe: 1`) |
  | Speed | Constant real-time cuts, countdown 1.6–1.9× | Fast → slow ramps inside shots, decelerating countdown (2.3 → 0.8×), cuts accelerating 1 → 0.5 → 0.25 beat | Slow 0.5× for the cinematic shots, a hard freeze (`sp` 1 → 0.02), 1.4–1.6× bursts with trails |
  | Photos | 0.5 beat, white flash + slow push-in | 0.5 beat, zoom-punch out + vertical blur, no flash | 0.5 beat stop-motion stills: zoom-out 1.1 → 1.0 + strobe to black at the end, kick-impact sound |
  | Smoke | Flash + steam burst | Impact shake + glow + metal slam | Shake + RGB split + anime impact, then the athlete in the start crowd at 0.35× during the silence |
  | Music damping | Low-pass 3.8 kHz −3 dB, opening over the last 2 beats | `music_fx: radio_pump`: band-passed "radio" music pumping on every beat, opens over the last 2 beats, then a **tape stop** into the orig-audio crowd shot; the music swells back into the drop | `music_fx: hp_gap`: **bass held back** (high-pass 280 Hz, −1.5 dB), low end slides back over the last 2 beats, then `gap_b` 0.5 beat of **silence** (a breath out plays in it) and the drop hits from nothing |
  | SFX | Impact slam, camera flash/shutter, whooshes 13/15, click bursts, 23 Whip Hit, steam burst, Riser Short | Hit Metal Reverb 02, Fast Glitch 1/3, Digital TV Glitch 2, Camera Focus + Shutter 3, 26 Cool Whip B, Fast Whoosh, 12 Zoom by, Reverse Suction (into each slow-mo), Static Fuzz Swell, Fast Forward, Hit Slam Metal, Riser Static Distortion (drop) | Old Film Camera, Whoosh Airy Dark Heavy 01, Whoosh Flange 02, Breath in / out (trimmed `C_breath_*.wav`), Kick impact, Ear Ringing (`C_ear_ring.wav`, very low), SFX Whoosh Flashback 03, Anime Impact, Whoosh "slow motion"; drop: **Thunder Hit**, Bass Hit, Riser Flashback 01 |
- Style C's long SFX files are trimmed into the library: `ffmpeg -ss 3.4 -t 1.9 -i Anime_SFX_Breath.mp3 -af afade=t=out:st=1.6:d=0.3 C_breath_in.wav`, `-ss 7.0 -t 3.2 … C_breath_out.wav`, and `-ss 1.2 -t 2.2 -i Anime_SFX_Ear_Ringing.mp3 … C_ear_ring.wav`. The mixer aligns every file on its loudest sample, so a long file must be cut to one event.
- Sync the intro to the song's own vocal cues when there are any (KL Doubles: the freeze lands on "You ready?" and the cannons on "Let's go!").
- Label shots with `"_"`: the SFX mixer keys on `letters` and `smoke` in the label.
- Not wanted: hyperlapses of other events (e.g. the "HYROX WORLD" arch), and shaky countdown sections.

#### Body (from the drop): no fast cuts

- Stations 1–8 in the fixed order (§3a), 1–3 shots each, 3–7 beats per shot.
- **Speed: normal 1×, then a sudden 4-frame snap into 0.25× slow-mo, landing on a beat at the action peak** (`peak` = source second of the action, `drop_b` ≈ 1 beat).
- Add a `whip` on 2–3 transitions.
- Then the finish / results board, then the CTA shot (a celebration: both jumping for the couple; a smile or breath for solo reels), then the black end card.
- Each reel uses different clips per station where the footage allows.
- Show the reel's own athletes, not other racers.

### 3c. Colour and sharpness

| Section | Filter |
|---|---|
| Intro (everything, including inserts and photos) | `hue=s=0,eq=contrast=1.32:brightness=-0.05,curves=all='0/0 0.2/0.09 0.55/0.5 1/0.96'` |
| Body | `eq=contrast=1.12:brightness=-0.012,curves=all='0/0 0.08/0.055 0.5/0.5 0.92/0.95 1/1',vibrance=intensity=0.22` |
| Sharpen | `unsharp=5:5:0.9:5:5:0` (footage), 0.8 (upscaled inserts), 0.6 (photos) |
| Never | Cinematic LUT on the body, vignette, grain, frame blending |

`build_edl.py` sets these: intro → `look:"bw"`, body → `grade:"body"`, `grade:"none"`, `finish:false`, `nearest:true` (`fps=25:round=near`, never `tmix`/`framerate`, so it stays sharp).

### 3d. Sound

- **Music damping (light):** before the drop, a 3.8 kHz low-pass at −3 dB, opening through 6.5 kHz and 11 kHz to full over the last 2 beats. Heavy muffling was rejected.
- **SFX from the user's library** (the "500+ Sound Effects" Drive folder `1NxGgnC9LGQC7GphWjvv5k87-maAo1F7M`, linked by the `.mht` in the KL edit folder; picks in `assets/sfx_library_picks.tsv`, saved as `<Folder>_<file name>` with spaces → `_`). Each is aligned on its loudest sample.

| Cue | Sound | Gain (dB) |
|---|---|---|
| First frame | Hit Impact Slam 01 | −7 |
| Photos | Camera Flash (first), shutter hard-click (each) | −9 / −8 |
| Intro cuts ≥1 beat | 13 Quick Deep / 15 Quick A, alternating | −11 |
| 0.5-beat bursts | click-for transitions | −13 |
| Letters | 23 Whip Hit + letter clicks extracted from the reference audio | −11 / −3 |
| Smoke | H2W Burst Impact Steam Release | −5 |
| Drop | Riser Short 01 (peak on drop) + Bass Hit (3 s) + Impact Slam | −7 / −4 / −8 |
| Body slow-mo snaps | Essential Hit 2 | −16 |
| Whips | 25 Cool Whip A | −12 |

- **Original camera sound:** when the user wants to hear a clip's own sound (crowd roar, MC, start horn), mark the shot `orig_audio` (§5). The music ducks −12 dB under it, and the shot gets only a soft whoosh in.

If the job has a different SFX folder, pick equivalents and keep the same cue map and gains.

---

## 4. Footage handling (check per camera)

- **Rotation:** the KL Canon was 2048×1080 10-bit 4:2:2, shot sideways, so it used `rotate:"transpose=2"`. Set `rotate` per job, after looking at `log_clips.py` sheets. Per-shot override: `"rot"`.
- **Landscape shots** (truly horizontal framing): list them in `landscape`. They are not rotated, and a 9:16 window is cut at `x`.
- `reel.py` takes the largest 9:16 window of any input size, framed by `x`/`y`, and scales it to 1080×1920.
- **Frame rate:** 0.25× slow-mo needs ≥100 fps for clean frames. 50 fps clips: use `slow:0.5`. Read the fps in `clips.tsv`.
- **10-bit zoom bug:** per-frame scaling of 10-bit 4:2:2 corrupts colour (yellow/purple). `reel.py` inserts `format=gbrp10le` before any zoom. Keep it.
- **Clip keys:** `"c"` is a short key, e.g. Canon `A_0021C612A…MP4` → `612`. The file is found with `clip_glob`, `"A_0021C{c}A*.MP4"` for KL. Otherwise `*C{c}A*` then `*{c}*` are tried, and the match must be unique.
- **Shake:** measure before choosing a hero, finish or CTA shot: `python3 scripts/shake.py raw 'A_0021C{c}A*.MP4' transpose=2 753 754 …` (per 0.5 s `jitter/pan`; jitter < ~2.5 is steady, > 8 is unusable). Prefer a steady source. If the best moment is handheld, add `"stab": 30–40` to the shot (two-pass vidstab, zoom 5 %) and re-check the rendered segment with `shake.py --file build/<name>/sNN.mp4 --bg`. Higher smoothing (60–80) measured worse, not better.
- **Countdown clips** are often shaky at the start. Measure or eyeball them and use only the steady part. (KL: 606 from 2.85 s.)

---

## 5. EDL / plan reference

- **Plan top level:**
  - `name`, `music`, `beats`, `b0`, `drop_beat`
  - `raw_dir`, `clip_glob`, `rotate`, `landscape`
  - `excluded`, `sfx_lib`, `letters_sfx`, `end_beats`, `fade_out`
  - `intro[]`, `body[]`
- **Shots:**
  - Cut: `{"c":"612","in":2.4,"b":0.5}`
  - Speed: `{"c":"606","in":2.85,"b":2.5,"sp":[[0,1.6],[1,1.6]]}`
  - Hero: `{"c":"622","peak":7.8,"b":4,"drop_b":1,"slow":0.25,"whip":true}`
  - Insert: `{"ext":"inserts/letters.mp4","in":5.73,"b":4,"sp":[[0,0.975],[1,0.975]]}`
  - Photo: `{"img":"photos_board/X.jpg","b":0.5,"flash":0.5,"z":[1.12,1.2]}`
  - Optional on any shot: `x`, `y` (0–1 framing), `z` [start, end] push-in, `flash`, `_` label, `stab` (vidstab smoothing frames, 20–40, for handheld shots; §4).
  - `"mblur": 1`: real shutter motion blur (200 fps + `tmix`) on the **fast** parts of a speed ramp only (speed ≥ `mb_thr`, default 1.5). The slow parts stay frame-exact and sharp. Use it on every extreme ramp.
  - Photos: `"fit": [cx, cy, w]` frames the photo (centre 0–1 and the fraction of the photo's width the 9:16 frame covers). Use it to line a photo up with a video for a **match cut** (below).
  - `mb_in` / `mb_out` take `"s": 1.4–1.6` for a stronger whip blur.
  - Body shots also need `"station"`: 1–8, `"finish"` or `"cta"` (§3a).
  - **Intro effects** (any shot type):
    - `"z_ease": "out"|"in"`: punch or accelerating zoom.
    - `"mb_in"` / `"mb_out"`: `{"dir": "h"|"v", "t": 0.12}`, directional motion blur at the cut.
    - `"invert": 0.04–0.08`: negative-frame glitch.
    - `"glow": 0.2–0.4`
    - `"shake": 20–25`: px, decaying.
    - `"pulse": n`: brightness strobes.
    - Speed ramps: `"sp": [[0,2.2],[0.45,2.2],[0.58,0.3],[1,0.3]]` (eased). Freeze frame: `[[0,1],[0.3,1],[0.34,0.02],[1,0.02]]`.
    - `"bars": 0.30` letterbox (fraction of the height covered), or `{"h":0.30,"open":0.22}` (bars slide away over the last 0.22 s) / `{"h":..,"close":0.3}`.
    - `"echo": 0.7–0.8`: ghost trails on motion.
    - `"rgb": 10–14`: red/blue channel split at the cut, decaying over 0.25 s.
    - `"strobe": n`: n black flicker frames spread over the shot.
  - **Per-shot SFX:** `"sfx": [[file, offset s | "end" | "end-0.05", gain dB, max dur, pan], …]`. This replaces the automatic cue; file `"letters"` = the reference letter clicks, and `[]` = silence.
  - **Per-reel:** `"music_fx": "radio_pump"` or `"hp_gap"` (+ `"gap_b": 0.5`) (default: low-pass damping), and `"drop_sfx": [[file, offset, gain, max dur], …]`.
  - `"no_footage": [6]`: a station that was never filmed in this job's raw folder. build_edl skips it with a warning instead of failing. Tell the user in the delivery message (KL Doubles had no Farmers Carry footage).
  - **Keep a clip's own sound:** `"orig_audio": true` (+ optional `"orig_db": -17` camera-sound loudness, `"duck_db": -12` music duck). sfx2 lays the camera audio under the shot, ducks the music, and brings the music back over the shot's last 1.5 beats. Play such shots at 1× so the sound stays in sync.
- **Photo ↔ video match cuts** (KL Doubles v3, the user asked for "match cut transitions with photos and videos combined"):
  - Pair a photographer's still with a clip of the same moment and pose. Search the photo contact sheets by station, e.g. rowing close-up photo → rowing close-up clip.
  - **Intro: video → photo.** The clip ramps 3–4× (with `mblur`) and slams into 0.12–0.25× on the pose, then cuts to the photo of that pose (0.5–0.75 beat, shutter click, flash 0.45), which whips out (`mb_out` `s` 1.6). Compute the clip's `in` from the ramp so its **last** frame is the matched pose (`examples/kl-doubles/make_plan_v3.py`, `ending()`).
  - **Body: photo → video, fast** (the user asked for the body match cuts to be "faster", like the intro): a **0.5-beat** photo (zoom punch 1.15 → 1.0 `z_ease: out`, flash 0.4, shutter click, `mb_out` whip `s` 1.6 + Cool Whip B on the cut) "comes alive" as the station's video. The video **enters at 2.5×** with shutter blur and slams into the slow-mo at the peak: `"pre": 2.5, "mblur": 1, "drop_b": 1` (2.0× / 0.75 beat when the clip has little lead-in). The photo's fit must match the video's **first** frame = `peak − pre × drop_b × beat`. Give the beats saved on the photos to the videos after them, so the CTA timing doesn't move. A static shot (the results board) gets `sp` 2.5× → 1×. A 1-beat photo with a slow zoom read as too slow.
  - Line them up with `JOB=<job> python3 scripts/match_pair.py out.jpg 2401:744@0.69:fit=0.33,0.52,0.55 …`. It draws grids on the photo, on the fitted crop and on the video frame. Match the head position and size: w = (face width in the photo) ÷ (face width in the frame).
  - Photos come from Drive as 6960×4640 with an EXIF rotation. Apply `ImageOps.exif_transpose` and save them 2400 px wide, so a tight `fit` stays sharp.
  - Graphic matches work too: a FINISH-sign photo → the finish smoke clip; a photo of the results board → the board video.
- `reel.py` writes `build/<name>/timeline.json` with `t_music0`, `total`, `drop_t` and the t0/t1 of every shot. It is used by sfx2 and for the CTA time.

---

## 6. User preferences (from all the KL feedback rounds)

- Match the reference level: "normal → sudden slow" speed ramps, sharp picture, vibrant but not over-graded colour.
- Intro: fast cuts, B&W, event identity (banner hyperlapse, board photos, letter-by-letter HYROX). **After the intro: no fast cuts.**
- Each reel feels different: its own athlete in the intro, a different photo set, different station clips.
- Use the user's own SFX library and keep the letter clicks from the reference. Light music damping only.
- CTA: just "HYROX", then the city below, centre aligned, with equal widths.
- Remove shaky, awkward or off-brand moments when flagged (KL: shaky countdown start, athlete drinking from a cup). Never end on drinking or eating: end on a celebration (a jump or a smile), and cut it while the athlete is still in frame, not on a landing that leaves the frame.
- Name the finals exactly as asked. Send the trial files with the date in the name: `HYROX_<City>_<Reel>_reel_TRIAL<n>_<dd-mm-yyyy>.mp4`.
- Wait when told "wait for my command".
- **Two-person (doubles / couple) reels: 50/50 screen time at every station.** For each station, give equal beats to a shot of athlete A and a shot of athlete B, or use shots with both in frame. Tag each body shot's label `[H]`/`[P]`/`[B]` and check the sums per station, as `make_plan_v5.py` prints them. Before planning, log the partner's clips per station as carefully as the main athlete's. In doubles the partners alternate, so every station has partner footage, often in clips where the other one coaches beside them. **The intro too** ("give equal screen time to both in the intro too"): tag the intro shots `[H]`/`[P]`/`[B]` and balance them. Banner, letters and crowd shots are neutral. Tools for this:
  - **split freeze on the vocal cue:** "You…" freezes on one athlete and "…ready?" on the other, 0.75 beat each, `sp` fast → 0.02;
  - **reveal photo:** a photo of both, `fit` wide enough to hold both and `z` 1.35 → 1.0 punch-out, straight after a close-up of one;
  - partner bursts with their own ramps (KL: 747 wall ball, 723 jump at the camera, 718 rope, 731 face to camera at 5.8–6.2).
- **Body pacing (new reference `4_5842752889616862250.mp4`, Dec 16): "don't use all sudden fast and sudden slow speeds".** After the intro, mix speeds the way the reference does: real time (`sp` 1.0), steady smooth slow-mo (constant 0.4–0.5×) and gentle eased ramps (1× → 0.3–0.6× over most of the shot). Keep a snap into slow-mo (`drop_b`) only on 2–3 accents (the drop shot, a hero jump, the wall-ball throw). No speed whips (the 5× `whip` tail); use `mb_out` blur + a Cool Whip sound for the station changes instead. A video after a body photo settles in at 1.7× → 1×, not 2.5× → slam. In plans, give such shots explicit `in`/`sp` with the `sh()` helper in `examples/kl-doubles/make_plan_v7.py`, which lands a source `peak` at a chosen point of the shot.
- **Group workout close-ups with a dreamy glow (same reference):** B&W close-ups of a line of athletes (rowers, SkiErgs, a lunge pack) with a steep curve `[[0,4],[0.16,4],[0.4,0.12],[1,0.12]]` (100 fps clips), `mblur`, `look: "bw"`, `glow: 0.6`, and a `z` 1.4 punch-in when the shot is wide. Use 1.25–1.5 beats each, straight after the HYROX letters. Tag them `[H]`/`[P]` by who is in the line so the intro stays 50/50.
- "More dynamic" intro = extreme speed curves, 3–4× with shutter blur → 0.12–0.25× slams (100 fps clips for anything under 0.5×), directional whip blur between shots, and photo/video match cuts. Keep the vocal-cue syncs (freeze on "You ready?", cannons on "Let's go!", where cannons go slow 0.25× → crowd rush 3.5×).
- Inserts: check how long the useful part of an insert lasts before speeding it up. The Threads banner is only 0.75 s, then cuts to another shot, so 2.4× ran into it.
- Keep the first body shots after the drop short: 2.5–3 beats each (~2 s at 85 BPM). 4+ beats felt "too long" right after the drop.
- Never keep a blurred or soft frame, and never show an athlete falling, stumbling or dropping to the knees: end the shot before it.
- The last shots (finish and CTA) must be steady: a locked-off or stabilised shot, not a handheld celebration.
- CTA background: no faces and no printed board text under the HYROX / city title. Use a shot with clear space (smoke, sky, crowd blur) in the middle band, with the athletes below it.
- No explicit lyrics in a reel (splice them out, §1 step 5).
- Rights: inserts taken from someone else's post (e.g. the KL Threads clips by @jamil_ahwali) need the creator's permission before posting publicly. Remind the user.

---

## 7. QA before sending

- Contact sheets of the final: intro at `fps=4`, body at `fps=1`. Check:
  - no corrupted frames;
  - the right athlete is in frame and not blocked;
  - the intro is fully B&W and colour starts exactly on the drop;
  - stations play in the fixed order (SkiErg → … → Wall Balls → Finish → CTA), each showing the reel's own athlete(s);
  - no flagged or excluded clip (`build_edl.py` checks exclusions; eyeball flagged shots);
  - the countdown is steady;
  - the CTA is centred, the widths match, and it holds to the end;
  - no blur, no falls, and the finish/CTA shots measure steady with `shake.py`.
- Audio: −14 LUFS. The intro sits ~5–6 dB under the body, and the drop opens up.
- Report anything you couldn't avoid, e.g. bursts that show other racers.

---

## 8. Worked example: HYROX Kuala Lumpur (Dec 2026)

Reference only; a new job has different clips. See `examples/kuala-lumpur/`:
- `edl/couple_final.json`, `partner_female_final.json`, `jason_male_final.json`: the exact approved finals.
- `edl/*_v4_approved_body.json`: the approved body sequences.
- `mk_couple.py`, `mk_female_male.py`: the generators used then.
- `shotlog.md`, `raw_clips_drive_ids.tsv`: the KL footage log and the 62 usable clips.

Key facts:
- **Folders:**
  - Edit/reference folder: `1MzrLpKH9rVJkQ1QFLPzId2LTJ5Hyv7j_`.
  - Raw folder: `1_w23qiQdyaGSfBrSy8ObEPskHB-W9B4g` (89 videos).
  - Older raw folder with private Photos: `1NiBIf8iAXfv63r27S2PC8Ud2bxmrx41Y`. Its board photos are 2G2A0218 and 0220–0229.
- **Excluded clips** (from `Files not to use….pdf`): 607 613 615 625 629 634 639 641 649 650 654 658 663 665 669 671 672 676 677 678 680 682 684 685 686 695 698.
- **Music:**

  | Reel | Track | Tempo | b0 | Drop beat |
  |---|---|---|---|---|
  | Couple | couple.wav | 136 BPM | 37 | 61 |
  | Female (Partner) | female.wav | 123 BPM | 40 | 64 |
  | Male (Jason) | male.wav | 107.7 BPM | 69 | 89 |

- **Inserts:** Threads `BAVjufoH-Z` v1.mp4. Banner hyperlapse 0.0–0.8 s; letters 5.73–7.45 s at speeds 0.975 / 1.007 / 1.03.
- **Special clips:**
  - Countdown 606 from 2.85 s (smoke at 9.0 s).
  - Finish board 683.
  - CTA shots: couple 694 (both jumping, landscape, x 0.48); Partner 696@4.4 (finish jump, 5 beats, ends while she's in the air); Jason 693@10.
  - **Never use 688 in any reel**: the athlete drinking from a cup (removed from both Jason and Partner).
  - **Jason's own feedback:** never show him eating his gel (630 from ~17.5–20 s) or bent over with his stomach showing (630 around 13.5–15 s).
    - Both sled pull shots and the intro burst 630@18.2 now come from the extra footage he sent: Drive file `1irPCRNgr3jfrjuD1Hqj7bkSbVLuryxIM`, a 15 s Canon clip at 100 fps, rotated like the rest. It is saved as `raw/A_0021CselfpullA_jason_sled_pull.MP4` (clip key `selfpull`).
    - It's a wide shot with a blurred woman in the foreground, so zoom in to about 1.75× on Jason:
      - rope pull beside his partner: `peak 4.05, x 0.24, y 0.435`;
      - hand over hand: `peak 14.5, x 0.28, y 0.71`, no whip (the clip ends at 15.1 s);
      - intro burst: `in 12.95`.
    - Avoid source 2.0–3.4 s and 13.5–13.8 s, where people walk through the foreground.
  - **Athlete feedback is final:** when an athlete flags a moment (eating, drinking, an unflattering angle), remove *every* shot from that moment, intro bursts included, and fill the gap with the footage they supply.
- **CTA start times:** couple 48.74 s, Partner 57.14 s (v9, 62.0 s long), Jason 54.89 s.
- **Partner (female) v10 (current final):** Style B intro (§3b table). The exact EDL is `edl/partner_female_final.json`.
- **Partner (female) v8:**
  - The race-start crowd running out through the smoke (606 from 8.4 s, 6 beats, 1×, colour, own camera sound, music ducked) is the first clip after the intro. The drop lands on the SkiErg shot after it.
  - To make room, b0 moved from 40 to 34, and the intro smoke cut moved to 606@7.0 (the cannons firing) so the same moment isn't shown twice.
- **Body picks by station** (clip@peak in seconds; the 2nd and 3rd angles follow):

  | Station | Couple | Partner (female) | Jason (male) |
  |---|---|---|---|
  | 1 SkiErg | 616@1.0, 612@2.7, 614@4.8 | 614@12.0, 610@2.4 (0.5×) | 614@1.3, 617@3.9, 611@13.0 (0.5×) |
  | 2 Sled Push | 620@5.0, 622@5.5, 622@17.2 | 622@7.8 | 622@20.6 |
  | 3 Sled Pull | 627@19.3, 630@9.2 | 630@1.0, 627@1.2 | selfpull@4.05, selfpull@14.5 (athlete's footage) |
  | 4 Burpee Broad Jumps | 636@26.0, 636@4.3 | 636@16.6, @33.3, @46.8 | 636@7.8, 636@12.6 |
  | 5 Rowing | 646@1.0, 648@0.9 | 645@3.6, 644@2.0 | 647@8.4 |
  | 6 Farmers Carry | 659@2.2, 661@2.2 | 662@8.0, 662@9.4 | 662@4.6, 660@6.2 |
  | 7 Sandbag Lunges | 666@27.6, 664@13.6, 667@10.3 | 664@2.0, 667@0.6, 664@22.6 | 666@5.4, 667@4.3, @8.8, @10.3 |
  | 8 Wall Balls | 675@1.8, 673@3.8 | 675@4.9, 674@10.4 | 673@7.5, 675@11.2 |
  | Finish | 692@1.8, 683@1.6 | 683@1.6 | 683@1.6 |
  | CTA | 694@3.0 | 696@4.4 (jump) | 693@10.0 |

### KL Doubles (second KL job, raw folder `1ACtcDG0dzNf8_Sw81E_CZoQcioxxAH07`)

- 62 clips (A_0021C700–763; 700–719 are 50 fps, so use `slow: 0.5` there; 720–763 are 100 fps), plus 227 photos. No exclusions.
- The footage follows a men's doubles pair: a shirtless athlete in a grey headband and his partner in a black adidas tee. "Decide from footage" → **a doubles reel** featuring the headband athlete, with the partner in the second angles and the finish. Exported as `KL Doubles final.mp4`, renamed by the user to `Rainy final.mp4` (Dec 16).
- Music: "Remember The Name" (Fort Minor), 85 BPM, constant grid `11.73 + k·0.70585`. The edit runs from 0.44 s to beat 47, then splices to beat 255 (the last chorus) to skip the explicit line at 0:45. "Remember the name" lands on the CTA. Files: `examples/kl-doubles/`.
- Style C intro (§3b). Plan: `examples/kl-doubles/doubles.plan.json`; picks are in its `"_"` labels.
- Avoid: 704 5.6–6.9 s (passer-by and marshal in the foreground), 710 (soft/blurred push), 716 after 2.4 s (he falls to his knees), 719 4–5 s (holding a gel), 731 from 3.4 s (foreground blur), 746 4–4.7 s, 753 celebration and 759 board pose (handheld, jitter 10–48), 758 close-up (faces under the CTA), 759 as CTA (its own board text clashes with the title).
- v3 (feedback round 2: "intro more dynamic, more motion blur, extreme speed curves, best clips, photo + video match cuts"): plan v3 generated by `make_plan_v3.py`; v4 (fast body match cuts) from `make_plan_v4.py`. Best extra clips found on a full re-check: 720 2.6 (running face close), 730 3.6–5.2 (close face, best close-up), 725 1.0–1.6 (burpee under amazfit), 738 0.8–2.4 (front lunge), 727 5.2–7.6 (rowing). Photo pairs: 2304↔720, 2357↔730, 2346↔725, 2327↔718 (intro); 2283↔712@20.3, 2379↔727@5.3, 2401↔744@0.7, 2433 FINISH sign↔753 smoke, 2436 board↔754 (body). Body before the CTA must stay 59 beats so "remember the name" lands on the CTA (t0 52.94).
- v6 (round 4: intro 50/50 too): `make_plan_v6.py` → `doubles.plan.json`. Intro H 6.5 / P 6.5 beats.
- v7 (round 5: new reference): `make_plan_v7.py` → `doubles.plan.json` (final). Intro beats 6–8.75 are now two B&W glow group close-ups, 727 (him in the line of rowers, ends at 5.6) and 728 (partner in the row of rowers, ends at 2.55, z 1.4, x 0.62, y 0.72), which replace 730/2357/747. Body speeds: snaps only on 704 (drop), 721 and 745; every other shot is real time, steady or eased. Fix: the partner wall-ball shot 747 0.6–2.8 is soft (focus hunting, blurred bodies in the foreground), so it was replaced with 750 2.1–4.3 (sharp: partner throwing in the rig, him bent over in front). Check focus before picking a window: `tools/focus.py`-style 90th-percentile tile Laplacian variance every 0.5 s; under ~500 on these Canon clips reads as soft.
- v5 (feedback round 3: "two person reel, 50-50 screen time in all 8 stations"): `make_plan_v5.py` → `doubles.plan.json`. **Partner shots** (black adidas tee): SKI 702 4.0–5.5 (him beside); PUSH 710 7.0–8.5 (right-hand pusher; the 0–2.4 part is blurred); PULL 718 1.8–3.4 (him pulling lower-left; 718 0–0.3 is out of focus, and 0.8 doesn't show the partner); BBJ 721 4–6 (side by side), 723 11.8–13.5 (close jump at the camera), 722 0.3–1; ROW 729 1.8–2.9 (him coaching behind), 728 9.6–10.7 and 16–17 (close); LUNGE 743 0.2–1.9 (him behind), 744 4.5–6; WALL 747 0.3–2.5 (him in the foreground). Photo 2326 (both on the rope) with fit [0.36, 0.58, 0.75] → 718@1.84.
- Feedback round 1 (approved changes, plan v2): SKI shots cut to 3 + 2.5 beats; push 710 → 712 @21 (sharp); 716 trimmed to end at 2.35 s, then 718 (partner under the KL board); 709 arch run added to keep 60 s; finish = 753 smoke (`stab 30`) → 754 results board (`stab 20`); CTA = 753 @9.85 s joined hands raised (`sp 0.5`, `stab 40`), title in the smoke above them.

