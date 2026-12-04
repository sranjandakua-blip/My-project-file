"""Nxtjob-2 (04-12): computer screen on top, creator below (her video is 1080x1064).
Usage: python3 -I render_split2.py <workdir> -> <workdir>/p2/build/base.mp4"""
import os, sys, json, subprocess
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; os.chdir(D); P = 'p2/build'; os.makedirs(P, exist_ok=True)
SK = '/home/user/my-project-file/.claude/skills/nxtjob-reel-edit'
W, H, FPS = 1080, 1920, 30; BH = 1064; TH = H - BH
SRC = 'drive/Nxtjob-2/IMG_3556.MP4'; DUR = 33.87; TAIL = 0.8
A = '../r10/assets/'
F_XB = f'{SK}/fonts/DMSans-ExtraBold.ttf'
BG = (236, 238, 242)

def browser(img, url):  # laptop-browser frame around a page image, filling the top panel
    pw, ph = W - 80, TH - 60
    im = Image.new('RGB', (W, TH), BG); d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 30, 40 + pw, 30 + ph], 22, fill=(255, 255, 255), outline=(210, 212, 218), width=2)
    d.rectangle([42, 32, 38 + pw, 90], fill=(232, 233, 237))
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]): d.ellipse([66 + i * 30, 52, 82 + i * 30, 68], fill=c)
    d.rounded_rectangle([300, 44, W - 160, 78], 17, fill=(255, 255, 255))
    d.text((326, 48), url, font=ImageFont.truetype(F_XB, 24), fill=(70, 72, 80))
    pg = img.convert('RGB'); s = (pw - 4) / pg.width; pg = pg.resize((pw - 4, round(pg.height * s)), Image.LANCZOS).crop((0, 0, pw - 4, ph - 64))
    im.paste(pg, (42, 92)); return im
def hook_card():
    im = Image.new('RGB', (W, TH), (255, 255, 255)); d = ImageDraw.Draw(im)
    f1, f2 = ImageFont.truetype(F_XB, 72), ImageFont.truetype(F_XB, 96)
    for i, (t, f, col) in enumerate([('How I\'d land', f1, (20, 20, 22)), ('MULTIPLE INTERVIEWS', f2, (224, 32, 27)), ('in the next 15 days', f1, (20, 20, 22))]):
        d.text(((W - f.getlength(t)) / 2, 250 + i * 120), t, font=f, fill=col)
    return im
nx = Image.open(f'{SK}/assets/nxtjob_logo.png').convert('RGBA'); nx = nx.crop(nx.getbbox())
logo = Image.new('RGB', (W, TH), (255, 255, 255)); s = 620 / nx.width; nx = nx.resize((620, round(nx.height * s)), Image.LANCZOS)
logo.paste(nx, ((W - 620) // 2, (TH - nx.height) // 2 - 40), nx)
d = ImageDraw.Draw(logo); f = ImageFont.truetype(F_XB, 56); t = 'Weekend workshop · ₹199'
d.text(((W - f.getlength(t)) / 2, TH // 2 + 80), t, font=f, fill=(224, 32, 27))
stills = {'hook': hook_card(), 'home': browser(Image.open('../r7/fr/home_mobile.png'), 'nxtjob.ai'), 'logo': logo}
for k, v in stills.items(): v.save(f'{P}/top_{k}.png')
# (start, end, kind, src, ss, speed)  on her timeline
SEG = [(0.00, 5.10, 'still', 'hook', 0, 1),
       (5.10, 8.20, 'still', 'home', 0, 1),                    # "go to nxtjob.ai, fill all my details"
       (8.20, 12.70, 'agent', A + 'hunter.mp4', 0.4, 1.0),     # Hunter finds roles on career pages
       (12.70, 18.70, 'agent', A + 'tailor.mp4', 0.4, 1.5),    # Tailor rewrites resume, ATS
       (18.70, 22.70, 'agent', A + 'networker.mp4', 3.4, 2.0), # Networker messages the right people
       (22.70, DUR + TAIL, 'still', 'logo', 0, 1)]             # webinar every weekend, 199
ins, fc = [], []
for i, (a, b, k, src, ss, sp) in enumerate(SEG):
    d_ = b - a
    if k == 'still':
        ins += ['-loop', '1', '-t', f'{d_:.3f}', '-i', f'{P}/top_{src}.png']; fc.append(f'[{i}:v]fps={FPS},format=yuv420p,setsar=1[t{i}]')
    else:
        ins += ['-ss', str(ss), '-t', f'{d_ * sp:.3f}', '-i', src]
        fc.append(f'[{i}:v]setpts=PTS/{sp},fps={FPS},crop=974:1675:50:320,scale=-2:{TH - 40},pad={W}:{TH}:(ow-iw)/2:20:color=0xECEEF2,setsar=1,format=yuv420p,trim=0:{d_:.3f}[t{i}]')
n = len(SEG)
fc.append(''.join(f'[t{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[top]')
ins += ['-i', SRC]
fc.append(f'[{n}:v]fps={FPS},scale={W}:{BH}:force_original_aspect_ratio=increase,crop={W}:{BH},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration={TAIL}[bot]')
fc.append('[top][bot]vstack[v]')
fc.append(f'[{n}:a]atrim=0:{DUR},asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad=pad_dur={TAIL}[voice]')
ins += ['-i', 'sfx/2585.mp3', '-i', 'sfx/2574.mp3']
clicks = [a for a, *_ in SEG[1:]]; ping = 32.64
fc.append(f'[{n + 1}:a]atrim=0:0.25,aresample=48000,volume=0.5,asplit={len(clicks)}' + ''.join(f'[c{i}]' for i in range(len(clicks))))
fc += [f'[c{i}]adelay={int(t * 1000)}|{int(t * 1000)}[d{i}]' for i, t in enumerate(clicks)]
fc.append(f'[{n + 2}:a]atrim=0:1.3,aresample=48000,volume=0.6,adelay={int(ping * 1000)}|{int(ping * 1000)}[p]')
fc.append('[voice]' + ''.join(f'[d{i}]' for i in range(len(clicks))) + f'[p]amix=inputs={len(clicks) + 2}:normalize=0:duration=first[a]')
TAGS = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]', '-t', f'{DUR + TAIL:.3f}',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', *TAGS, '-c:a', 'aac', '-b:a', '192k', f'{P}/base.mp4'], check=True)
json.dump({'STITCH': 0.0, 'hide': []}, open(f'{P}/meta.json', 'w'))
print('done')
