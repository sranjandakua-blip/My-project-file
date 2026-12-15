---
name: hyrox-reel-edit
description: Edit raw HYROX race footage (HYROX Kuala Lumpur, Canon 100fps rotated clips) into 9:16 beat-synced Instagram reels (couple, female "Partner", male "Jason") in the approved style. The intro is black and white with fast cuts, the KL banner hyperlapse, board-photo flash cuts and letter-by-letter HYROX. After the drop, each shot plays at normal speed and then snaps into slow-mo, with a subtle contrast and vibrance grade, real SFX, and a HYROX / KUALA LUMPUR CTA. Use it to re-cut, fix or extend these reels, or to make new HYROX event reels in the same style.
---

# HYROX reel edit (Kuala Lumpur): full playbook

This file records everything learnt while making the approved finals:
- **`couple reel final.mp4`**
- **`Jason final.mp4`** (male)
- **`Partner final.mp4`** (female)

Follow it so that a new session produces the same result without repeating the feedback rounds.

Bundled with this file:
- `scripts/`: the renderer, the sound-design mixer, the CTA and helper scripts.
- `edl/`: the exact shot lists (EDLs) of the three finals and of the approved v4 bodies.
- `assets/`:
  - `cta.png`
  - `raw_clips_drive_ids.tsv`: the Drive IDs of the 62 usable raw clips.
  - `sfx_library_picks.tsv`
  - `shotlog.md`

---

## 1. Deliverables and specs

| Item | Value |
|---|---|
| Reels | Couple, Female ("Partner"), Male ("Jason"). One reel per athlete type. |
| Final file names | `couple reel final.mp4`, `Partner final.mp4`, `Jason final.mp4` |
| Format | 1080×1920 (9:16), 25 fps, H.264 High, `-crf 18 -maxrate 16M -bufsize 32M -preset slow`, yuv420p, `+faststart` |
| Audio | AAC 256k 48 kHz, loudness **−14 LUFS** with true peak ≈ −1 dB (`cta.py` does it) |
| Length | ~54–60 s |
| CTA | "HYROX", then "KUALA LUMPUR" below, centre aligned. The **HYROX ink width must equal the KUALA LUMPUR width exactly** (the user marked this with red lines). See §8. |
| Station order | 1 SkiErg → 2 Sled Push → 3 Sled Pull → 4 Burpee Broad Jumps → 5 Rowing → 6 Farmers Carry → 7 Sandbag Lunges → 8 Wall Balls → Finish |

Keep exports out of git: add `exports/` to `.git/info/exclude`. Don't commit large media.

---

## 2. Source material (Google Drive)

| What | Where / how |
|---|---|
| HYROX edit folder (references, music, SFX, PDF) | `https://drive.google.com/drive/folders/1MzrLpKH9rVJkQ1QFLPzId2LTJ5Hyv7j_`. Subfolders: `Music`, `Reference`, `Reference for the sequence of clips`, `Speed Curve`. Files: `Files not to use_….pdf`, `Copy of Copy of 500+ Sound Effects - Google Drive.mht`. |
| Raw videos (current) | `https://drive.google.com/drive/folders/1_w23qiQdyaGSfBrSy8ObEPskHB-W9B4g` (public). Contains `Videos/` and `Photos/`. |
| Raw (original, older) | `https://drive.google.com/drive/folders/1NiBIf8iAXfv63r27S2PC8Ud2bxmrx41Y`. Contains `Videos/` and `Photos/` (~415 JPGs 2G2A0182–0593). **Not link-public.** |
| SFX library | The `.mht` is a saved page pointing at the public Drive folder `1NxGgnC9LGQC7GphWjvv5k87-maAo1F7M` ("500+ Sound Effects"). Its folders: Anime, Atmosphere, Camera Effects, Cinematic SFX, Electric, Fire, Funny, Glitch, Hits, MEME, Other, Risers, Transition SFX, UI, Whoosh. |
| Threads reference | `https://www.threads.com/share/BAVjufoH-Z` (carousel "A few of my shoot in Hyrox Kuala Lumpur"). yt-dlp can't fetch it; the `/embed` page HTML contains the cdninstagram `.mp4` URLs. Use **v1.mp4** (41.7 s, 720×1280, 30 fps). |

**Downloading**

- **Public files:** `python3 -m gdown "https://drive.google.com/uc?id=<ID>" -O out`. Run 4–6 downloads in parallel (`scripts/dl.sh`).
- **Listing a public folder** (no API needed): `python3 -I scripts/lsdrive.py <folderId>`. It reads `https://drive.google.com/embeddedfolderview?id=<id>` recursively.
- **Non-public files** (the original raw `Photos`): gdown fails with "Cannot retrieve the public link". Use the Google Drive connector `download_file_content(fileId)` one file at a time; the image is saved under `tool-results/`. Use `search_files` with `'<folderId>' in ancestors` and page with `nextPageToken`.
- **Excluded clips** (from `Files not to use` PDF). **Never use:** 607 613 615 625 629 634 639 641 649 650 654 658 663 665 669 671 672 676 677 678 680 682 684 685 686 695 698.
- **Usable clips:** the 62 listed in `assets/raw_clips_drive_ids.tsv` (file names `A_0021C<num>A…_CANON.MP4`).

---

## 3. Raw footage facts (important for rendering)

- Canon, **2048×1080, 10-bit 4:2:2 (yuv422p10le), bt709**, shot **rotated 90°**. Use `transpose=2` (→1080×2048), then `crop=1080:1920:0:(2048-1920)*y`.
- **Landscape clips:** 651, 652, 653, 694. Use `crop=608:1080:(2048-608)*x:0` then scale to 1080×1920. Clip 694 (both jumping) uses `x=0.48`.
- **Frame rates:** mostly 100 fps. 606, 608, 609, 610, 611 are 50 fps; 632 is 150 fps.
- **Slow-mo:** 0.25× on 100 fps gives exact frames (`fps=25:round=near`, no blending). 50 fps clips use 0.5×.
- **Zoom/punch-in bug:** with no LUT in the chain, scaling the 10-bit 4:2:2 frames per frame (`scale … eval=frame`) produces garbage yellow/purple frames. **Always insert `format=gbrp10le` before the zoom scale** (already in `reel.py`).
- **Sharpness rule:** never blend frames. Use `nearest: true` in the EDL: `fps=25:round=near` everywhere, with no `tmix` or `framerate`. Sharpen with `unsharp=5:5:0.9:5:5:0` (footage) and `unsharp=5:5:0.8` (upscaled 720p inserts).
- **Countdown clip 606:** 0.4–2.5 s is **too shaky** (the user rejected it). Use the **steady part from 2.85 s** (it shows "2", "1", then the start surge at ~4.7 s). The race-start smoke in 606 is at ~9.0 s.
- **Athletes:**
  - Couple: man in red/coral tee with a cap or headband, woman (blonde, headband, glasses) in a coral top.
  - Female reel = the woman.
  - Male reel = "Jason" (the man).
- **HYROX patch:** there is no actual HYROX patch on the athletes. The arm patch on 667@10.3 reads "amazfit". The red event wristband appears at 667@8.8, 688 and 693. These were used as the "patch" shots.

### Clip log by station (see `assets/shotlog.md`)

| Station | Clips |
|---|---|
| Start / crowd / smoke | 606, 608, 618, 619 |
| SkiErg | 609 610 611 612 614 616 617 |
| Sled push | 620 621 622 623 624 |
| Sled pull | 626 627 628 |
| Running / roxzone | 630 631 632 637 638 640 659 668 670 |
| Burpee broad jumps | 635 636 |
| Rowing | 642–648, 651–653, 655 |
| Farmers carry | 657 660 661 662 |
| Sandbag lunges | 664 666 667 |
| Wall balls | 673 674 675 679 |
| Finish / board | 683 (FINISH results board), 687, 688, 690 (HYROX KUALA LUMPUR board), 691, 692, 693, 694 (both jumping, landscape), 696, 699 |

Known bad moments (bystander blocking, or athlete out of frame), so don't use them:
- female 627@16.5
- male 630@9.2 and 647@8.0
- couple 640@3.6 and 627@19.0

---

## 4. Music

Use only the three uploaded tracks (never the earlier music). Beat grids are in `mus3/<name>_beats.json` (librosa beat times).

| Reel | Track | BPM | Beat (s) | b0 (music start beat) | Drop beat | Intro length |
|---|---|---|---|---|---|---|
| Couple | couple.wav | 136 | 0.441 | **37** | **61** | 24 beats (~10.7 s) |
| Female (Partner) | female.wav | 123 | 0.487 | **40** | **64** | 24 beats (~11.7 s) |
| Male (Jason) | male.wav | 107.7 | 0.558 | **69** | **89** | 20 beats (~11.2 s) |

All cuts land on tracked beats; fractional beats (0.5) are interpolated.

---

## 5. Approved edit structure

### 5a. Intro (before the drop): **black and white, fast cuts**

Template (couple shown; female/male use **their own** running and station clips, with a different photo set and order):

1. **HYROX KUALA LUMPUR banner hyperlapse**: Threads v1 **0.00–0.80 s** (ext insert), 1.5–2 beats.
2. **4 board-photo flash cuts**, 0.5 beat each, white flash 0.5 plus a slow push-in. They are from the original raw `Photos` (2G2A0218 and 0220–0229 are the HYROX / KUALA_LUMPUR banner shots).
   - Couple: 0221, 0228, 0227, 0218.
   - Partner: 0223, 0229, 0225, 0220.
   - Jason: 0224, 0228, 0226, 0218.
3. **Countdown**: 606 from **2.85 s**, 2–2.5 beats, sped up 1.6–1.9×.
4. Athlete running / tunnel shots, 1–2 beats each.
5. Burst of 4 × 0.5-beat station clips.
6. **Letter-by-letter HYROX**: Threads v1 **5.73–7.45 s**. Speed so it fills 3–4 beats (couple 4 b at 0.975×, Partner 3.5 b at 1.007×, Jason 3 b at 1.03×).
7. Race-start smoke: 606 @ 9.0 s, 1 beat, flash.
8. Running shot, then a burst of 6–8 × 0.5-beat station clips into the drop.

The intro beat total must equal `drop − b0` exactly; the generators assert it.

**Rejected / removed:**
- The yellow **HYROX WORLD arch hyperlapse** (ref2 17.8 s). The user said "don't include".
- The AQPV LUT in the intro: it was replaced by B&W.

### 5b. Body (from the drop): approved **v4 sequence**, no fast cuts

- Each shot is a "hero": **normal 1× speed, then a sudden 4-frame snap into 0.25× slow-mo, landing on a beat at the action peak** (`peak` = source time of the action, `drop_b` = 1 beat into the shot). Some shots end with a **whip** (speed 5× + horizontal `avgblur` for the last ~0.13 s).
- Shots are 3–6 beats long. The exact lists are in `edl/*_v4_approved_body.json` (the user approved the couple sequence first; female/male were then given different clips per station).
- Ending, every reel: **finish board 683** → CTA shot.
  - Couple CTA shot: 694 both jumping together, `x=0.48`, 6 beats.
  - Partner CTA shot: 688 @12.0 (breathe).
  - Jason CTA shot: 693 @10.0 (smile).
- **Jason: do NOT use clip 688 (drinking from a cup)**. The user removed it. Its 2 beats went +1 to the 2nd wall-ball shot and +1 to the finish board.
- After the last shot: 4–6 beat black end card (`end` item). The CTA stays over it.

### 5c. Speed language (learnt from the references)

The references are mostly "normal speed → sudden slow". The intro uses fast real-time cuts with 0.2–0.5 s micro-bursts, like the Threads video (136 BPM, median shot ≈ 0.43 s).

---

## 6. Colour

| Section | Look |
|---|---|
| Intro (all shots, including inserts and photos) | **B&W:** `hue=s=0,eq=contrast=1.32:brightness=-0.05,curves=all='0/0 0.2/0.09 0.55/0.5 1/0.96'` |
| Body | **Subtle grade only** (the raw looks flat, so add a bit of contrast and vibrance): `eq=contrast=1.12:brightness=-0.012,curves=all='0/0 0.08/0.055 0.5/0.5 0.92/0.95 1/1',vibrance=intensity=0.22` |
| Never | Cinematic LUT on the body, vignette, film grain (the user asked to remove them). |

History, so you don't repeat it:
1. The first grade was a dark moody look.
2. The user then asked for less vignette, more vibrance and more sharpness.
3. Next came the AQPV-matched LUT (Lab histogram matching against ref3, AQPV).
4. Then: remove the LUT completely.
5. Then: keep the LUT in the intro.
6. Finally: intro in B&W, body with the subtle grade above.

---

## 7. Sound design

- **Music damping (light, not heavy):** before the drop, the music is low-passed (2nd-order filter at 3.8 kHz) and turned down 3 dB. Over the last 2 beats it opens through 6.5 kHz and 11 kHz to full, reaching full at the drop. The user rejected the heavy version (420 Hz low-pass, −7 dB).
- **SFX come from the user's library** (`assets/sfx_library_picks.tsv`). Each is aligned on its loudest sample to the cue time.

| Moment | SFX file (library folder / name) | Gain |
|---|---|---|
| First frame | Cinematic SFX / Copy of Hit Impact Slam 01.wav | −7 dB |
| Board photo flashes | Camera Effects / Camera Flash.mp3 (first photo), then mixkit-camera-shutter-hard-click-1430.mp3 on each | −9 / −8 |
| Intro cuts ≥1 beat | Whoosh / 13 Quick Deep.wav, then 15 Quick A.wav, alternating | −11 |
| 0.5-beat bursts | Transition SFX / click-for transitions.MP3 | −13 |
| Letter entry | Whoosh / 23 Whip Hit.wav | −11 |
| Letter clicks | **from the Threads reference audio**: `thr_sfx.py` (high-pass 1.4 kHz + median-filter percussive separation) on v1 5.73–7.45 s, resampled to the letter clip's speed | −3 |
| Race-start smoke | Cinematic SFX / Copy of H2W Burst Impact Steam Release 01.wav | −5 |
| Into the drop | Risers / Riser Short 01.wav (peak on the drop), then Copy of Bass Hit.wav (first 3 s) + Hit Impact Slam 01 on the drop | −7 / −4 / −8 |
| Body slow-mo snaps | Hits / Essential Hit 2.wav | −16 (keep subtle) |
| Whips | Whoosh / 25 Cool Whip A.wav | −12 |

---

## 8. CTA

- `scripts/cta_png.py out.png` makes a transparent 1080×1920 PNG:
  - "HYROX" in Inter-Bold, letter-spaced, binary-searched so its **ink width equals "KUALA LUMPUR"** (Inter-Medium 58 px, tracking 0.32× size). The two lines' left and right edges align.
  - Gap 46 px, soft shadow.
- `scripts/cta.py in.mp4 out.mp4 <cta_start_seconds> cta.png`:
  - Fades in a 38 % black dim and the PNG at the **start of the last (CTA) shot**; they hold through the black end card.
  - Then measures loudness, normalises to −14 LUFS and does the final encode.
- CTA start times in the finals: couple 48.74 s, Partner 55.24 s, Jason 54.89 s. Read it from `build/<name>/timeline.json` (t0 of the last non-end shot).

---

## 9. Pipeline (commands)

Working dir `W`. Scripts and EDLs hardcode `/tmp/claude-0/s/385846606383/scratchpad/W` (SFX library at `…/scratchpad/dl_sfx/lib`). In a new session, first run **`bash scripts/set_workdir.sh <your scratchpad>`**: it rewrites all paths and creates the folder layout. Layout:
- `W/raw/` (clips)
- `W/mus3/` (`couple|female|male.wav` + `_beats.json`)
- `W/thr/v1.mp4`
- `W/r/` (references)
- `W/photos_board/2G2A0xxx.jpg`
- `W/gt/cta.png`

1. Download raw clips, music, Threads v1, board photos and the SFX picks (§2). Exclude the PDF list.
2. Make the beat grids, e.g. `librosa.beat.beat_track` → beat times JSON.
3. Make the letter SFX:
   - `python3 -I scripts/thr_sfx.py thr/v1.mp4 5.73 7.45 0.975 mus3/thr_letters_sfx.wav` (couple).
   - Repeat with `1.007` → `thr_letters_sfx_1.007.wav` (Partner) and `1.030` → `thr_letters_sfx_1.030.wav` (Jason).
4. Generate the EDLs:
   - `python3 -I scripts/mk_couple.py` writes `couple_trial7.json`.
   - `python3 -I scripts/mk_female_male.py` writes `female_trial7.json` and `male_trial7.json`.
   - Or use `edl/*_final.json` directly.
5. Render the video and the beat timeline: `python3 -I scripts/reel.py <edl>.json [i,j,…]`.
   - With an index list, only those segments are re-rendered; the others are reused from `build/<name>/sNN.mp4`.
   - Pass `999` to only re-concat and remux.
6. Sound: `python3 -I scripts/sfx2.py <edl>.json`. It writes `build/<name>/mix.wav`. Then run `reel.py <edl>.json 999` to mux it in.
7. CTA and final encode: `python3 -I scripts/cta.py out/<name>.mp4 "exports/<Final name>.mp4" <cta_t0> gt/cta.png`.

**EDL fields** (`reel.py`):
- Top level: `b0`, `drop_beat`, `music`, `beats`, `mix`, `grade:"none"`, `finish:false`, `nearest:true`, `end:{b}`.
- Real-time shot: `{"c":"612","in":2.4,"b":1}`. Optional: `sp` (speed curve `[[u,speed],…]`), `z:[z0,z1]` zoom, `x`/`y` framing 0–1, `look:"bw"`, `grade:"body"`, `flash`.
- Hero shot: `{"c":"622","peak":7.8,"b":4,"drop_b":1,"slow":0.25,"whip":true}`.
- External insert: `{"ext":"…/thr/v1.mp4","in":5.73,"b":4,"sp":[[0,0.975],[1,0.975]]}`.
- Photo: `{"img":"…/2G2A0228.jpg","b":0.5,"flash":0.5,"z":[1.12,1.2]}`.

Rendering a reel takes about 8–12 min on 4 cores. Render female and male in parallel; for small changes, re-render only the affected segments.

---

## 10. QA checklist (do this before sending)

- Contact sheet of the intro (`fps=4`, tile) and of the body (`fps=1`). Check:
  - no corrupted (yellow/purple) frames;
  - the athlete is in frame and not blocked;
  - the intro is fully B&W and colour starts exactly at the drop.
- The countdown is steady (606 from 2.85 s).
- The CTA is centred, HYROX is the same width as KUALA LUMPUR, and it holds to the end.
- Audio: −14 LUFS. The intro sits ~5–6 dB under the body (music arrangement plus light damping), not more. The drop opens up.
- No excluded clips. No 688 in Jason's reel. No HYROX WORLD arch clip.
- Name the files exactly as requested and send them with SendUserFile (`display: render`).

## 11. User preferences learnt (follow these)

- Wants the reference level: "normal → sudden slow" speed ramps, sharp visuals, vibrant but not over-graded colour.
- Intro: fast cuts, B&W, HYROX / KUALA LUMPUR identity (banner hyperlapse, board photos, letter-by-letter HYROX). After the intro: **no fast cuts**.
- Each reel should feel different: a different intro photo set and order, and its own athlete's clips in the intro.
- Use the user's own SFX library rather than synthesised sounds; keep the letter clicks from the Threads reference.
- Don't damp the opening music heavily.
- Remove shaky or awkward clips when flagged (606 shaky start; Jason drinking 688).
- Wait for an explicit go-ahead when the user says "wait for my command".
- Mention rights: the Threads hyperlapse and letter clips belong to the Threads creator (@jamil_ahwali); the user needs permission before posting publicly.
