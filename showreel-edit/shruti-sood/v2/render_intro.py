"""Opening 0-6.06 s in the style of the Instagram reference:
B&W singer -> whip-blur + prism light leak -> macro hands on the drums -> white flash -> macro guitar strings
-> B&W singer close-ups punctuated by white flashes and leak bursts -> smiling hold
-> burst of 2-frame cuts (band + crowd) -> hard pop into colour (singer hero, guitarist)."""
import subprocess, os
S = '/tmp/claude-0/-home-user-My-project-file/b8f68f35-e422-5be6-8710-30ffbc413c24/scratchpad'
OUT = f'{S}/edit2/intro'; os.makedirs(OUT, exist_ok=True)
FPS = 30000 / 1001
B = 0.6734
def fr(t): return round(t * FPS)
END_F = fr(9 * B)                                   # 182 frames, same as the old intro shots

# (start_frame, end_frame, clip, src, zoom0, zoom1, cx, cy, bw)
SH = []
def add(f0, f1, clip, src, z0, z1, cx, cy, bw=1): SH.append((f0, f1, clip, src, z0, z1, cx, cy, bw))
add(0,          fr(0.64),  'B0084', 14.3, 1.35, 1.45, .55, .36)       # singer smiling, B&W
add(fr(0.64),   fr(1*B*2), 'B0054', 3.6,  2.30, 2.45, .48, .62)       # macro: hands on the pads
add(fr(2*B),    fr(3*B),   'B0051', 3.1,  2.40, 2.55, .56, .56)       # macro: guitar strings
add(fr(3*B),    fr(3.5*B), 'B0084', 77.3, 1.60, 1.66, .50, .36)       # singer smile
add(fr(3.5*B),  fr(4*B),   'B0094', 45.3, 1.15, 1.20, .40, .42)       # singer close
add(fr(4*B),    fr(5*B),   'B0084', 2.0,  1.40, 1.52, .56, .34)       # smiling hold
burst = [('B0051', 9.2, 2.0, .56, .52), ('B0054', 6.4, 2.0, .50, .60), ('B0083', 11.0, 1.2, .5, .5),
         ('B0056', 0.4, 1.9, .46, .52), ('B0083', 40.6, 1.2, .5, .5), ('B0013', 65.5, 1.9, .52, .55),
         ('B0085', 8.5, 1.2, .5, .5), ('B0054', 0.8, 1.9, .50, .60), ('B0083', 13.2, 1.2, .5, .5),
         ('B0051', 1.0, 1.9, .56, .55)]
f = fr(5 * B)
for clip, src, z, cx, cy in burst:                   # 2-frame cuts
    add(f, min(f + 2, fr(6 * B)), clip, src, z, z, cx, cy); f += 2
add(fr(6 * B),  fr(8 * B), 'B0055', 3.6, 1.00, 1.08, .5, .35, bw=0)   # POP into colour: singer hero
add(fr(8 * B),  END_F,     'B0056', 0.2, 1.15, 1.15, .5, .35, bw=0)   # guitarist, red light
assert SH[-1][1] == END_F

def render(k, s):
    f0, f1, clip, src, z0, z1, cx, cy, bw = s; n = f1 - f0; D = n / FPS
    z = f"({z0}+({z1}-{z0})*t/{D:.4f})"
    vf = ['scale=2160:3840:flags=bicubic' if max(z0, z1) > 1.3 else 'scale=1404:2496:flags=bicubic',
          f"scale=w='2*trunc(1080*{z}/2)':h='2*trunc(1920*{z}/2)':eval=frame:flags=lanczos",
          f"crop=1080:1920:'max(0,min(iw-1080,iw*{cx}-540))':'max(0,min(ih-1920,ih*{cy}-960))'",
          'eq=contrast=1.07:saturation=1.12:gamma=0.98']
    if bw: vf.append('hue=s=0,eq=contrast=1.22:brightness=0.02')
    vf += ['vignette=angle=PI/5', f"noise=alls={7 if bw else 5}:allf=t", 'format=yuv420p']
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{src:.3f}', '-t', f'{D + 0.3:.3f}',
           '-i', f'{S}/raw/{clip}.MP4', '-an', '-vf', ','.join(vf), '-r', '30000/1001', '-frames:v', str(n),
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-g', '30', '-bf', '0', f'{OUT}/{k:03d}.mp4']
    r = subprocess.run(cmd, capture_output=True, text=True)
    return f'{k} {clip} frames {f0}-{f1} ' + ('ERR ' + r.stderr[-300:] if r.returncode else 'ok')

if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    todo = [(k, s) for k, s in enumerate(SH) if not os.path.exists(f'{OUT}/{k:03d}.mp4')]
    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(lambda p: render(*p), todo): print(line, flush=True)
    with open(f'{OUT}/list.txt', 'w') as fh:
        for k in range(len(SH)): fh.write(f"file '{OUT}/{k:03d}.mp4'\n")
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{OUT}/list.txt',
                    '-c', 'copy', f'{OUT}/intro_raw.mp4'], check=True)

    # ---- global effects, timed to the beat ----
    T = lambda x: f'{x:.3f}'
    flashes = [(0.62, 0.55), (2 * B, 1.0), (3 * B, 1.0), (3.5 * B, 0.8), (4 * B, 0.55), (5 * B, 0.7), (6 * B, 0.35)]
    F = '+'.join(f"{a}*gte(T,{T(t)})*max(0,1-(T-{T(t)})/0.10)" for t, a in flashes)
    leaks = [(0.58, 0.84), (1.70, 1.86), (2.52, 2.68), (3.90, 4.10)]
    L = '+'.join(f"between(T,{T(a)},{T(b)})*sin(PI*(T-{T(a)})/{T(b - a)})" for a, b in leaks)
    en_leak = '+'.join(f"between(t,{T(a)},{T(b)})" for a, b in leaks)
    whips = [(0.58, 0.72), (1.28, 1.36)]
    en_whip = '+'.join(f"between(t,{T(a)},{T(b)})" for a, b in whips)
    dur = END_F / FPS
    fc = (
        # animated light-leak plate: warm/magenta blobs + cyan streak, heavily blurred
        f"color=c=black:s=135x240:r=30000/1001:d={dur:.3f},format=gbrp,"
        "geq=r='255*exp(-((X-60-40*sin(T*3))^2+(Y-90-60*cos(T*2))^2)/1800)+180*exp(-((X-110)^2+(Y-200-50*sin(T*4))^2)/900)':"
        "g='150*exp(-((X-60-40*sin(T*3))^2+(Y-90-60*cos(T*2))^2)/1800)+220*exp(-((X-20-60*sin(T*5))^2+(Y-60)^2)/700)':"
        "b='90*exp(-((X-110)^2+(Y-200-50*sin(T*4))^2)/900)+255*exp(-((X-20-60*sin(T*5))^2+(Y-60)^2)/700)',"
        "gblur=sigma=10,scale=1080:1920:flags=bicubic,format=gbrp[leak];"
        "[0:v]format=gbrp,"
        f"avgblur=sizeX=70:sizeY=6:enable='{en_whip}',"
        f"rgbashift=rh=-16:bh=16:gv=6:enable='{en_leak}'[v];"
        f"[v][leak]blend=all_expr='A*(1-({L}))+(255-(255-A)*(255-B)/255)*({L})'[vl];"
        f"color=c=white:s=1080x1920:r=30000/1001:d={dur:.3f},format=gbrp[w];"
        f"[vl][w]blend=all_expr='A+(B-A)*min(1,{F})',format=yuv420p[o]"
    )
    r = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', f'{OUT}/intro_raw.mp4',
                        '-filter_complex', fc, '-map', '[o]', '-frames:v', str(END_F), '-r', '30000/1001',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-g', '30', '-bf', '0',
                        f'{OUT}/intro.mp4'], capture_output=True, text=True)
    print('fx', 'ERR ' + r.stderr[-600:] if r.returncode else 'ok')
