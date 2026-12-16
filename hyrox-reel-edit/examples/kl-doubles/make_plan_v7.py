import json, sys
sys.path.insert(0, '/home/user/My-project-file/hyrox-reel-edit/scripts')
from reel import time_map
J = '/tmp/claude-0/s/385846606383/scratchpad/job2/'
BL = 0.70585
p = json.load(open(J + 'doubles.plan.json'))
p['name'] = 'doubles_v7'
THR = '/tmp/claude-0/s/385846606383/scratchpad/W/thr/v1.mp4'

def ramp(fast, slow, u0=0.42, u1=0.56):          # fast -> slam into slow-mo
    return [[0, fast], [u0, fast], [u1, slow], [1, slow]]

def ending(c, end, b, sp, **kw):
    """video shot whose LAST frame is source time `end` (for a video -> photo match cut)"""
    need = time_map(sp, b * BL)[-1][0]
    return dict(c=c, **{'in': round(end - need, 3)}, b=b, sp=sp, mblur=1, **kw)

SH = 'Camera_Effects_mixkit-camera-shutter-hard-click-1430.mp3'
def photo(ph, fit, b, **kw):
    d = dict(img=f'photos/2G2A{ph}.jpg', fit=fit, b=b, z=[1.0, 1.05], flash=0.45)
    d.update(kw); return d

DREAM = [[0, 4.0], [0.16, 4.0], [0.4, 0.12], [1, 0.12]]   # steep fast -> very slow
FRZ = lambda fast: [[0, fast], [0.5, fast], [0.62, 0.02], [1, 0.02]]   # fast -> freeze frame
intro = [
  # [H] him, [P] partner, [B] both: H beats == P beats
  ending('720', 2.62, 1.5, ramp(3.2, 0.25, 0.45, 0.6), _='[H] run-in: 3.2x with shutter blur, slams to 0.25x on his face',
         sfx=[['Camera_Effects_Old_Film_Camera_Sound_Effect.mp3', 0.05, -14], ['Whoosh_Copy_of_Fast_Whoosh.wav', 0.2, -13],
              ['Cinematic_SFX_Copy_of_Reverse_Suction_01.wav', 0.5, -15]]),
  photo('2304', [0.42, 0.5, 0.84], 1.0, z=[1.35, 1.0], z_ease='out', mb_out={'dir': 'h', 't': 0.14, 's': 1.6},
        _='[B] MATCH photo: punches out to reveal both of them running side by side',
        sfx=[[SH, 0, -9], ['Whoosh_11_Low_Quick.wav', 0.05, -14], ['Whoosh_26_Cool_Whip_B.wav', 'end-0.02', -12]]),
  dict(ext=THR, **{'in': 0.0}, b=1.0, sp=[[0, 1.0], [1, 1.0]], z=[1.0, 1.3], z_ease='in', echo=0.5,
       mb_in={'dir': 'h', 't': 0.12, 's': 1.6}, _='KL banner hyperlapse, zoom + blur in',
       sfx=[['Whoosh_Copy_of_Whoosh_Flange_02.wav', 0.1, -13]]),
  dict(ext=THR, **{'in': 5.73}, b=2.5, sp=[[0, 0.975], [1, 0.975]], mb_in={'dir': 'v', 't': 0.1, 's': 1.4},
       _='HYROX letters (threads)', sfx=[['letters', 0, -3], ['Anime_SFX_Kick_impact.mp3', 0.0, -14]]),
  # GROUP close-ups (new reference): steep 4x -> 0.12x, B&W with a dreamy glow
  ending('727', 5.6, 1.25, DREAM, look='bw', glow=0.6, mb_in={'dir': 'h', 't': 0.1, 's': 1.4},
         _='[H] GROUP close-up: line of rowers, him head back - 4x -> 0.12x, B&W dreamy glow',
         sfx=[['Whoosh_12_Zoom_by.wav', 0.0, -13], ['Whoosh_slow_motion.mp3', 0.2, -14], ['Cinematic_SFX_Copy_of_Reverse_Suction_01.wav', 0.25, -17]]),
  ending('728', 2.55, 1.5, DREAM, look='bw', glow=0.6, z=[1.4, 1.48], x=0.62, y=0.72, mb_in={'dir': 'h', 't': 0.1, 's': 1.4},
         _='[P] GROUP close-up: partner in the row of rowers - 4x -> 0.12x, B&W dreamy glow',
         sfx=[['Whoosh_Copy_of_Fast_Whoosh.wav', 0.0, -14], ['Whoosh_beat_slowing.mp3', 0.2, -15]]),
  dict(ending('726', 0.96, 0.75, FRZ(2.6)), rgb=12, _='[H] "You..." his flex -> freeze + rgb split',
       sfx=[['Anime_SFX_Kick_impact.mp3', 0.3, -13, None, -0.3]]),
  dict(ending('731', 6.15, 0.75, FRZ(2.0)), rgb=12, _='[P] "...ready?" partner turns to camera -> freeze + rgb split',
       sfx=[['Anime_SFX_Kick_impact.mp3', 0.3, -13, None, 0.3], ['C_ear_ring.wav', 0.32, -26]]),
  ending('723', 12.68, 1.25, ramp(3.0, 0.15, 0.35, 0.5), mb_in={'dir': 'h', 't': 0.1, 's': 1.4},
         _='[P] partner burpee jump at the camera: 3x -> 0.15x',
         sfx=[['Whoosh_14_Quick_Swing.wav', 0.0, -13], ['Cinematic_SFX_Copy_of_Reverse_Suction_01.wav', 0.4, -16]]),
  ending('725', 1.22, 0.5, ramp(3.0, 0.15, 0.3, 0.46), _='[H] his burpee: 3x -> 0.15x chest down',
         sfx=[['Whoosh_23_Whip_Hit.wav', 0.05, -13, None, 0.3]]),
  ending('718', 1.6, 1.0, ramp(2.6, 0.4, 0.38, 0.52), _='[P] partner on the rope under the KL board: 2.6x -> 0.4x',
         sfx=[['Whoosh_Copy_of_Fast_Whoosh.wav', 0.05, -14, None, -0.3]]),
  photo('2327', [0.6, 0.5, 0.84], 0.5, mb_out={'dir': 'v', 't': 0.12, 's': 1.6}, _='[B] MATCH photo: both on the rope, KL board',
        sfx=[[SH, 0, -9], ['Whoosh_25_Cool_Whip_A.wav', 'end-0.02', -13, None, -0.3]]),
  ending('721', 4.25, 0.5, ramp(3.0, 0.2, 0.3, 0.5), _='[B] side-by-side broad jump: 3x -> 0.2x',
         sfx=[['Whoosh_23_Whip_Hit.wav', 0.08, -13]]),
  dict(c='734', **{'in': 1.9}, b=1.5, sp=[[0, 0.25], [0.32, 0.25], [0.46, 3.5], [1, 3.5]], mblur=1, shake=20, rgb=14,
       _="LET'S GO: cannons in slow-mo, then the start crowd rushes at 3.5x",
       sfx=[['Anime_SFX_Impact.wav', 0, -8], ['Cinematic_SFX_Copy_of_H2W_Burst_Impact_Steam_Release_01.wav', 0.05, -12],
            ['Whoosh_Copy_of_Fast_Whoosh.wav', 0.6, -14]]),
  dict(c='734', **{'in': 12.95}, b=0.5, sp=[[0, 0.25], [1, 0.25]], z=[1.0, 1.1], mb_out={'dir': 'v', 't': 0.1, 's': 1.4},
       _='[H] silence gap: him in the start crowd at 0.25x, into the drop',
       sfx=[['C_breath_out.wav', -0.02, -12, 1.2], ['Whoosh_slow_motion.mp3', 'end-0.02', -16]]),
]
assert abs(sum(s['b'] for s in intro) - 16) < 1e-9, sum(s['b'] for s in intro)

def bphoto(ph, fit, st, lab, d='h'):
    # fast match cut: 0.5-beat still with a zoom punch, whips straight into the video
    return dict(img=f'photos/2G2A{ph}.jpg', fit=fit, b=0.5, z=[1.15, 1.0], z_ease='out', flash=0.4, station=st,
                mb_out={'dir': d, 't': 0.1, 's': 1.6}, _=lab,
                sfx=[[SH, 0, -9], ['Whoosh_26_Cool_Whip_B.wav', 'end-0.02', -13]])

FAST = dict(pre=2.5, mblur=1)
PULL_FIT = [0.36, 0.58, 0.75]   # the video after a photo enters at 2.5x with shutter blur, then slams into slow-mo

def src_at(sp, D, t):
    pts = time_map(sp, D)
    for (i0, o0), (i1, o1) in zip(pts, pts[1:]):
        if o1 >= t: return i0 + (i1 - i0) * (t - o0) / max(o1 - o0, 1e-9)
    return pts[-1][0]

def sh(st, c, b, sp, peak, at, lab, **kw):
    """body shot with its own smooth speed curve; source time `peak` lands at `at` (0..1 of the shot)"""
    D = b * BL
    return dict(station=st, c=c, **{'in': round(peak - src_at(sp, D, at * D), 3)}, b=b, sp=sp, _=lab, **kw)

RT    = [[0, 1.0], [1, 1.0]]                                   # real time
GLIDE = lambda v: [[0, v], [1, v]]                             # steady smooth slow-mo
EASE  = lambda v, a=0.3, z=0.8: [[0, 1.0], [a, 1.0], [z, v], [1, v]]   # gradual (eased) ramp into slow-mo
ENTER = lambda v=1.0: [[0, 1.7], [0.22, 1.0], [0.6, 1.0], [1, v]]       # after a photo: settles in, no slam
SOFT  = 'Whoosh_slow_motion.mp3'
WOUT  = lambda d='h': {'dir': d, 't': 0.1, 's': 1.0}

body = [
  # who: H = headband athlete, P = partner (black adidas tee), B = both in frame. Each station: H beats == P beats.
  # Pacing (new reference): real time, steady slow-mo and gentle eased ramps; only the drop, the broad jump and the
  # wall-ball throw keep a snap into slow-mo. No speed whips.
  dict(station=1, c='704', peak=11.6, b=2.75, drop_b=1, slow=0.5, flash=0.5, _='SKI [H] hero pull on the drop (snap 1x -> 0.5x)'),
  sh(1, '702', 2.75, EASE(0.5), 5.0, 0.6, 'SKI [P] partner on the SkiErg, eases 1x -> 0.5x', sfx=[[SOFT, 0.5, -17]]),
  bphoto('2283', [0.45, 0.59, 0.45], 2, 'PUSH [B] match photo -> 712'),
  sh(2, '712', 3.5, ENTER(), 21.0, 0.35, 'PUSH [H] photo comes alive 1.7x -> real time', mblur=1),
  sh(2, '710', 3.5, GLIDE(0.5), 7.6, 0.5, 'PUSH [P] partner under the KL board, steady 0.5x', mb_out=WOUT(),
     sfx=[['Whoosh_25_Cool_Whip_A.wav', 'end-0.06', -14, None, 0.3]]),
  sh(3, '716', 2.75, EASE(0.6, 0.45, 0.85), 2.0, 0.75, 'PULL [H] real time easing to 0.6x, ends before he goes down',
     sfx=[[SOFT, 0.8, -17]]),
  bphoto('2326', PULL_FIT, 3, 'PULL [B] match photo: both on the rope -> 718'),
  sh(3, '718', 2.75, [[0, 1.6], [0.2, 0.8], [1, 0.6]], 2.8, 0.55, 'PULL [P] partner under the KL board, settles into 0.6x', mblur=1),
  dict(station=4, c='721', peak=4.2, b=3.5, drop_b=1, slow=0.25, _='BBJ [B] side by side under the BURPEES arch (snap)'),
  sh(4, '723', 2, RT, 4.6, 0.5, 'BBJ [H] close, real time'),
  sh(4, '723', 2, GLIDE(0.4), 12.5, 0.55, 'BBJ [P] partner close, jumps at camera, steady 0.4x', mb_out=WOUT('v'),
     sfx=[['Whoosh_26_Cool_Whip_B.wav', 'end-0.06', -14]]),
  sh(5, '730', 3, EASE(0.3, 0.25, 0.75), 4.4, 0.7, 'ROW [H] close face, eases 1x -> 0.3x', sfx=[[SOFT, 0.5, -16]]),
  sh(5, '729', 2.5, GLIDE(0.5), 2.4, 0.5, 'ROW [B] partner rowing, him coaching behind, steady 0.5x'),
  sh(5, '728', 3, EASE(0.45, 0.2, 0.65), 10.6, 0.55, 'ROW [P] partner close, eases 1x -> 0.5x', mb_out=WOUT(),
     sfx=[['Whoosh_25_Cool_Whip_A.wav', 'end-0.06', -14, None, -0.3]]),
  bphoto('2401', [0.33, 0.566, 0.55], 7, 'LUNGE [H] match photo -> 744'),
  sh(7, '744', 3.25, ENTER(), 1.6, 0.4, 'LUNGE [H] photo comes alive 1.7x -> real time', mblur=1),
  sh(7, '743', 3.75, EASE(0.35, 0.25, 0.7), 1.5, 0.6, 'LUNGE [P] partner in front, him behind, eases 1x -> 0.4x',
     sfx=[[SOFT, 0.8, -16]]),
  dict(station=8, c='745', peak=5.8, b=3.75, drop_b=1.5, slow=0.25, _='WALL [H] arms up (snap)'),
  sh(8, '750', 3.75, EASE(0.6, 0.35, 0.85), 3.5, 0.55, 'WALL [P] partner throws in the rig, him bent over in front (sharp; 747 was soft), eases to 0.6x'),
  bphoto('2433', [0.5, 0.5, 0.84], 'finish', 'FINISH sign photo -> smoke', 'v'),
  sh('finish', '753', 3.5, [[0, 1.7], [0.2, 1.0], [0.45, 1.0], [0.85, 0.35], [1, 0.35]], 4.8, 0.55,
     'FINISH [B]: settles to real time, eases to 0.35x in the smoke', mblur=1, stab=30, sfx=[[SOFT, 1.2, -15]]),
  bphoto('2436', [0.35, 0.55, 0.6], 'finish', 'results board photo -> board video'),
  dict(station='finish', c='754', **{'in': 1.2}, b=4.5, stab=20, sp=[[0, 1.6], [0.3, 1.0], [1, 1.0]], mblur=1, _='FINISH results board: 1.6x settling to 1x'),
  dict(station='cta', c='753', **{'in': 9.85}, b=5, sp=[[0, 0.5], [1, 0.5]], stab=40,
       _='CTA: the pair raise their joined hands at the finish (stabilised)'),
]
pre = sum(s['b'] for s in body if s['station'] != 'cta')
assert abs(pre - 59) < 1e-9, pre
p['intro'], p['body'] = intro, body
json.dump(p, open(J + 'doubles_v7.plan.json', 'w'), indent=1)
import collections
bal = collections.defaultdict(lambda: [0, 0])
for x in body:
    t = x['_'].split('[')[1][0] if '[' in x['_'] else '-'
    if t in 'HB': bal[x['station']][0] += x['b']
    if t in 'PB': bal[x['station']][1] += x['b']
for k, v in bal.items(): print('station', k, 'H', v[0], 'P', v[1])
ih = sum(x['b'] for x in intro if '[H]' in x['_'] or '[B]' in x['_'])
ip = sum(x['b'] for x in intro if '[P]' in x['_'] or '[B]' in x['_'])
print('INTRO H', ih, 'P', ip)
for x in body:
    if 'in' in x and 'c' in x:
        D = x['b'] * BL; need = time_map(x['sp'], D)[-1][0]
        print('  body', x['c'], 'src %.2f-%.2f' % (x['in'], x['in'] + need), x['_'][:50])
for x in intro: print('  ', x.get('c', x.get('img', 'ext'))[-8:], x['b'], x.get('in'), x['_'][:40])
