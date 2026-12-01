"""Split-screen rating reel (Nxtjob-5): top panel = rating cards / visuals, bottom = creator (1080x1086).
Usage: python3 -I render_split.py <workdir>  -> <workdir>/p5/build/base.mp4 + meta.json"""
import os, sys, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
D = sys.argv[1]; os.chdir(D); P = 'p5/build'; os.makedirs(P, exist_ok=True)
SK = '/home/user/my-project-file/.claude/skills/nxtjob-reel-edit'
W, H, FPS, TH = 1080, 1920, 30, 834          # top panel height; her video 1080x1086 below
SRC = 'drive/Nxtjob-5/IMG_3389.MP4'; DUR = 50.50; TAIL = 0.8
F_XB = f'{SK}/fonts/DMSans-ExtraBold.ttf'; F_B = '../r3/fonts/DMSans-Bold.ttf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
RED = (224, 32, 27)

def trim_white(path):
    im = Image.open(path).convert('RGBA'); a = np.array(im).astype(int)
    m = (a[..., 3] > 10) & ~((a[..., 0] > 245) & (a[..., 1] > 245) & (a[..., 2] > 245)); ys, xs = np.nonzero(m)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
def emoji(ch, h):
    e = Image.new('RGBA', (140, 140), (0, 0, 0, 0)); ImageDraw.Draw(e).text((0, 0), ch, font=ImageFont.truetype(EMOJI, 109), embedded_color=True)
    e = e.crop(e.getbbox()); return e.resize((int(e.width * h / e.height), h), Image.LANCZOS)
def card(logo, score=None, subtitle=False, logo_w=470):
    im = Image.new('RGB', (W, TH), (255, 255, 255)); d = ImageDraw.Draw(im)
    lg = logo.copy(); s = min(logo_w / lg.width, 150 / lg.height); lg = lg.resize((round(lg.width * s), round(lg.height * s)), Image.LANCZOS)
    y0 = 120 if score else 300
    im.paste(lg, ((W - lg.width) // 2, y0), lg)
    if score:
        f = ImageFont.truetype(F_XB, 230); d.text(((W - f.getlength(score)) / 2, y0 + lg.height + 10), score, font=f, fill=RED)
    if subtitle:   # reference: "Rating 70 LPA REMOTE job platforms" pill on the seam
        f = ImageFont.truetype(F_XB, 46); a, b, c = 'Rating ', '80L PA', ' job platforms'
        l2 = 'for senior professionals'; w1 = f.getlength(a + b + c); w2 = f.getlength(l2) + 62
        bw = max(w1, w2) + 60; x0 = (W - bw) / 2; yb = TH - 150
        d.rounded_rectangle([x0, yb, x0 + bw, yb + 128], 18, fill=(255, 255, 255), outline=(230, 230, 230), width=2)
        x = (W - w1) / 2
        for t, col in ((a, (20, 20, 22)), (b, RED), (c, (20, 20, 22))): d.text((x, yb + 8), t, font=f, fill=col); x += f.getlength(t)
        x = (W - w2) / 2; d.text((x, yb + 64), l2, font=f, fill=(20, 20, 22)); e = emoji('\U0001F633', 46)
        im.paste(e, (int(x + f.getlength(l2) + 14), yb + 70), e)
    return im
def fit_on(path, bg=(18, 18, 22), maxw=W - 120, maxh=TH - 80):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGBA'); s = min(maxw / im.width, maxh / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    out = Image.new('RGB', (W, TH), bg); out.paste(im, ((W - im.width) // 2, (TH - im.height) // 2), im); return out

LI = trim_white('../r6/logos/hdr_linkedin.png'); IIM = trim_white('../r6/logos/hdr_iimjobs.png')
NX = Image.open(f'{SK}/assets/nxtjob_logo.png').convert('RGBA'); NX = NX.crop(NX.getbbox())
B4 = '../r4/drive/Instructions/B rolls/'
stills = {'li0': card(LI, None, True), 'li': card(LI, '2/10', True), 'iim0': card(IIM, None, logo_w=340), 'iim': card(IIM, '6/10', logo_w=340),
          'nx0': card(NX, None, logo_w=560), 'nx': card(NX, '11/10', logo_w=560),
          'grid': fit_on(B4 + 'IMG_1379.JPG'), 'hunter': fit_on(B4 + 'IMG_1434.JPG'), 'networker': fit_on(B4 + 'IMG_1608.JPG')}
for k, v in stills.items(): v.save(f'{P}/top_{k}.png')
# (start, end, kind, src, ss)   — times on her timeline
SEG = [(0.00, 0.80, 'still', 'li0', 0), (0.80, 2.04, 'still', 'li', 0),
       (2.04, 6.70, 'video', 'broll/4437.mp4', 1.0),        # "super crowded, 1000+ people apply"
       (6.70, 9.42, 'video', 'broll/46022.mp4', 1.5),       # "narrow chance of getting a job or even a callback"
       (9.42, 10.30, 'still', 'iim0', 0), (10.30, 12.46, 'still', 'iim', 0),
       (12.46, 17.52, 'video', 'broll/46750.mp4', 5.0),     # "made for senior professionals ... roles more relevant"
       (17.52, 19.96, 'video', 'broll/4390.mp4', 1.0),      # "still a portal, still in a queue"
       (19.96, 21.08, 'still', 'nx0', 0), (21.08, 24.92, 'still', 'nx', 0),
       (24.92, 30.12, 'still', 'grid', 0),                  # "AI tool with 9 AI agents"
       (30.12, 32.30, 'still', 'hunter', 0),                # "finding roles you'd never see"
       (32.30, 34.48, 'still', 'networker', 0),             # "reaching out to right people"
       (34.48, 37.56, 'agent', '../r9/rec1/agent.mp4', 12.0),  # Pitcher: "in front of the person who'd actually hire you"
       (37.56, DUR + TAIL, 'still', 'nx', 0)]
ins, fc = [], []
for i, (a, b, k, src, ss) in enumerate(SEG):
    d = b - a
    if k == 'still':
        ins += ['-loop', '1', '-t', f'{d:.3f}', '-i', f'{P}/top_{src}.png']; fc.append(f'[{i}:v]fps={FPS},format=yuv420p,setsar=1[t{i}]')
    elif k == 'video':
        ins += ['-ss', str(ss), '-t', f'{d:.3f}', '-i', src]
        fc.append(f'[{i}:v]fps={FPS},scale={W}:{TH}:force_original_aspect_ratio=increase,crop={W}:{TH},setsar=1,format=yuv420p[t{i}]')
    else:   # agent card on light grey, fit to panel height
        ins += ['-ss', str(ss), '-t', f'{d:.3f}', '-i', src]
        fc.append(f'[{i}:v]fps={FPS},crop=974:1675:50:320,scale=-2:{TH - 40},pad={W}:{TH}:(ow-iw)/2:20:color=0xEEEFF2,setsar=1,format=yuv420p[t{i}]')
n = len(SEG)
fc.append(''.join(f'[t{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[top]')
ins += ['-i', SRC]
fc.append(f'[{n}:v]fps={FPS},scale={W}:{H - TH}:force_original_aspect_ratio=increase,crop={W}:{H - TH},setsar=1,format=yuv420p,'
          f'tpad=stop_mode=clone:stop_duration={TAIL}[bot]')
fc.append('[top][bot]vstack[v]')
fc.append(f'[{n}:a]atrim=0:{DUR},asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad=pad_dur={TAIL}[voice]')
ins += ['-i', 'sfx/2585.mp3', '-i', 'sfx/2574.mp3']
clicks = [a for a, _, _, _, _ in SEG[1:]]; ping = 50.16
fc.append(f'[{n + 1}:a]atrim=0:0.25,aresample=48000,volume=0.5,asplit={len(clicks)}' + ''.join(f'[c{i}]' for i in range(len(clicks))))
fc += [f'[c{i}]adelay={int(t * 1000)}|{int(t * 1000)}[d{i}]' for i, t in enumerate(clicks)]
fc.append(f'[{n + 2}:a]atrim=0:1.3,aresample=48000,volume=0.6,adelay={int(ping * 1000)}|{int(ping * 1000)}[p]')
fc.append('[voice]' + ''.join(f'[d{i}]' for i in range(len(clicks))) + f'[p]amix=inputs={len(clicks) + 2}:normalize=0:duration=first[a]')
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]', '-t', f'{DUR + TAIL:.3f}',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', *TAGS, '-c:a', 'aac', '-b:a', '192k', f'{P}/base.mp4'], check=True)
json.dump({'STITCH': 0.0, 'hide': []}, open(f'{P}/meta.json', 'w'))
print('done', P + '/base.mp4')
