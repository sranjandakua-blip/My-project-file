// Deterministic film: draw(n) paints frame n. All coordinates are in a 640x480 space.
const lerpK = (keys, n) => { // smooth keyframe interpolation (monotone cubic)
  const N = keys.length;
  if (n <= keys[0][0]) return keys[0][1];
  if (n >= keys[N - 1][0]) return keys[N - 1][1];
  let i = 0; while (n > keys[i + 1][0]) i++;
  const sl = j => (keys[j + 1][1] - keys[j][1]) / (keys[j + 1][0] - keys[j][0]);
  const tan = j => { if (j === 0) return sl(0); if (j === N - 1) return sl(N - 2);
    const a = sl(j - 1), b = sl(j); return a * b <= 0 ? 0 : 2 * a * b / (a + b); };
  const [x0, y0] = keys[i], [x1, y1] = keys[i + 1], h = x1 - x0, t = (n - x0) / h;
  return y0 * (1 + 2 * t) * (1 - t) ** 2 + tan(i) * h * t * (1 - t) ** 2 + y1 * t * t * (3 - 2 * t) + tan(i + 1) * h * t * t * (t - 1);
};
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

// Timings measured from the reference
const C = { x: 311, y: 226 };
const BG_IN = 7;
const BG_W = [[0, 262], [12, 274], [20, 282], [40, 312], [75, 394], [120, 534], [170, 720], [230, 800], [290, 870], [350, 905], [400, 985]];
const OLD_Y = [[0, -3], [120, -20], [230, -35], [290, -44], [350, -52], [399, -112]];
const NEW_Y = [[0, 62], [120, 43], [230, 35], [290, 17], [350, 7], [399, 0]];
const MAN_X = [[0, 95], [12, 120], [20, 152], [40, 186], [75, 250], [120, 283], [170, 296], [230, 311], [290, 322], [350, 345], [399, 360]];
const MAN_Y = [[0, 236], [12, 237], [20, 254], [40, 261], [75, 268], [120, 285], [170, 297], [230, 302], [290, 305], [350, 307], [399, 310]];
const MAN_H = [[0, 560], [12, 480], [20, 430], [40, 320], [75, 240], [120, 185], [170, 168], [230, 165], [290, 164], [350, 158], [399, 153]];
const camera = n => Math.log(lerpK(BG_W, n)) + 0.0062 * Math.max(0, n - 125);

let cfg, bg, photos, walk, cards, ctx, off, octx;

function makeCards() {
  const R = rng(cfg.seed), births = [];
  for (let b = 13; b < 32; b += 1.5) births.push(Math.round(b));
  for (let b = 34; b < 150; b += 4.6) births.push(Math.round(b));
  for (let b = 156; b < 352; b += 8.5) births.push(Math.round(b));
  cards = [];
  const rectAt = (c, n) => { const g = Math.exp((camera(n) - camera(c.b)) * c.d);
    return { x: C.x + (c.x - C.x) * g, y: C.y + (c.y - C.y) * g, w: c.w * g, h: c.h * g, g }; };
  births.forEach((b, i) => {
    const W = lerpK(BG_W, b), rx = Math.min(300, W * .62), ry = Math.min(205, W * .755 * .64);
    let best = null, score = 1e9;
    for (let k = 0; k < 140; k++) {
      const im = photos[i % photos.length], portrait = im.width < im.height || R() < .2;
      const w = portrait ? 42 + R() * 16 : 62 + R() * 32, h = portrait ? w * 1.4 : w * (.6 + R() * .07);
      const c = { b, w, h, d: .8 + R() * .55, img: i % photos.length };
      c.x = C.x + (R() * 2 - 1) * rx; c.y = C.y + (R() * 2 - 1) * ry;
      // never cover the title
      if (Math.abs(c.x - C.x) < 78 + w / 2 && c.y + h / 2 > 160 && c.y - h / 2 < 302) continue;
      let s = 0;
      for (const o of cards) { const r = rectAt(o, b);
        const ox = Math.min(r.x + r.w / 2, c.x + w / 2) - Math.max(r.x - r.w / 2, c.x - w / 2);
        const oy = Math.min(r.y + r.h / 2, c.y + h / 2) - Math.max(r.y - r.h / 2, c.y - h / 2);
        if (ox > 0 && oy > 0) s += ox * oy / (w * h); }
      // keep the walker readable
      const mx = lerpK(MAN_X, b), my = lerpK(MAN_Y, b);
      if (Math.abs(c.x - mx) < w / 2 + 16 && c.y + h / 2 > my - 6) s += c.y - h / 2 < my + 28 ? 3 : .5;
      s += R() * .15;
      if (s < score) { score = s; best = c; }
    }
    best.swap = b < 60 && R() < .45 ? b + 30 + Math.floor(R() * 20) : 1e9;
    best.img2 = (i + 23) % photos.length;
    cards.push(best);
  });
  cards.forEach(c => c.at = n => rectAt(c, n));
  cards.sort((a, b) => a.d - b.d);
}

function cover(im, x, y, w, h) {
  const s = Math.max(w / im.width, h / im.height), sw = w / s, sh = h / s;
  ctx.drawImage(im, (im.width - sw) / 2, (im.height - sh) / 2, sw, sh, x, y, w, h);
}
function shadow(a, blur, dy) { const S = cfg.width / 640; ctx.shadowColor = `rgba(0,0,0,${a})`; ctx.shadowBlur = blur * S; ctx.shadowOffsetY = dy * S; }

function drawCard(c, n) {
  if (n < c.b) return;
  const r = c.at(n), x = r.x - r.w / 2, y = r.y - r.h / 2;
  if (x > 660 || y > 500 || x + r.w < -20 || y + r.h < -20) return;
  ctx.save();
  const blur = clamp((r.w - 150) / 60) * 2.2;
  if (blur > .1) ctx.filter = `blur(${blur * cfg.width / 640}px)`;
  shadow(.45, 6, 2); ctx.fillStyle = '#fff'; ctx.fillRect(x, y, r.w, r.h);
  ctx.shadowColor = 'transparent';
  ctx.globalAlpha = clamp((n - c.b) / 10) ** 1.2;   // white flash, then colour
  cover(photos[n >= c.swap ? c.img2 : c.img], x, y, r.w, r.h);
  ctx.restore();
}

function drawBackground(n) {
  ctx.fillStyle = '#fafafa'; ctx.fillRect(0, 0, 640, 480);
  if (n < BG_IN) return;
  const w = lerpK(BG_W, n), h = w * .755, x = C.x - w / 2, y = C.y - h / 2, b = 7 * w / 394;
  ctx.save(); shadow(.35, 9, 3); ctx.fillStyle = '#fff'; ctx.fillRect(x - b, y - b, w + 2 * b, h + 2 * b); ctx.restore();
  ctx.save(); ctx.globalAlpha = clamp((n - BG_IN - 1) / 11); cover(bg, x, y, w, h);
  const g = ctx.createLinearGradient(0, y, 0, y + h);
  g.addColorStop(0, 'rgba(0,20,66,.95)'); g.addColorStop(.45, 'rgba(2,34,84,.68)'); g.addColorStop(.75, 'rgba(60,24,0,.22)'); g.addColorStop(1, 'rgba(0,0,0,.3)');
  ctx.fillStyle = g; ctx.fillRect(x, y, w, h); ctx.restore();
}

// draw text so its capitals fill exactly the given box
function fit(c, t, x, base, w, capH) {
  c.font = '100px Anton'; c.textAlign = 'left'; c.textBaseline = 'alphabetic';
  const m = c.measureText(t), k = capH / m.actualBoundingBoxAscent;
  c.save(); c.translate(x, base); c.scale(w / (m.actualBoundingBoxRight + m.actualBoundingBoxLeft), k);
  c.fillText(t, m.actualBoundingBoxLeft, 0); c.restore();
}
function drawTitle(n) {
  const t = clamp((n - BG_IN) / 3), v = Math.round(17 + t * 238), col = `rgb(${v},${v},${v})`;
  const day = Math.round(lerpK([[0, 0], [12, 10], [20, 18], [40, 36], [75, 68], [120, 109], [170, 155], [230, 210], [290, 265], [350, 320], [399, 365]], n) * cfg.days / 365);
  ctx.save(); ctx.fillStyle = col;
  const num = `${day}/${cfg.days}`;
  fit(ctx, cfg.from.slice(0, 3), 246, 247, 92, 53);
  fit(ctx, num, 308 - num.length * 7.6, 189, num.length * 7.6, 13);
  fit(ctx, cfg.tagline, 246, 266.5, 90, 10);
  ctx.restore();
  octx.setTransform(1, 0, 0, 1, 0, 0); octx.clearRect(0, 0, off.width, off.height);
  const S = cfg.width / 640; octx.setTransform(S, 0, 0, S, 0, 0); octx.fillStyle = col;
  octx.globalCompositeOperation = 'source-over';
  fit(octx, cfg.from[3], 342, 247 + lerpK(OLD_Y, n), 30, 53);
  fit(octx, cfg.to[3], 342, 247 + lerpK(NEW_Y, n), 28, 53);
  const g = octx.createLinearGradient(0, 148, 0, 300);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(.28, '#000'); g.addColorStop(.7, '#000'); g.addColorStop(1, 'rgba(0,0,0,0)');
  octx.globalCompositeOperation = 'destination-in'; octx.fillStyle = g; octx.fillRect(0, 0, 640, 480);
  ctx.drawImage(off, 0, 0, 640, 480);
}

// STAND-IN figure, used only until raws/walk/*.png (cut-out frames) exist
function drawMan(n) {
  if (walk.length) return ctx.drawImage(walk[Math.min(n, walk.length - 1)], 0, 0, 640, 480);
  const x = lerpK(MAN_X, n), y = lerpK(MAN_Y, n), H = lerpK(MAN_H, n), st = Math.sin(n / 30 * Math.PI * 1.9);
  ctx.save(); ctx.translate(x + st * H * .006, y + Math.abs(st) * H * .008); ctx.scale(H, H);
  ctx.lineCap = ctx.lineJoin = 'round';
  const line = (w, c, ...p) => { ctx.lineWidth = w; ctx.strokeStyle = c; ctx.beginPath(); p.forEach(([a, b], i) => i ? ctx.lineTo(a, b) : ctx.moveTo(a, b)); ctx.stroke(); };
  line(.085, '#17171b', [-.05, .5], [-.055, .74], [-.055, .95 - Math.max(0, st) * .05]);
  line(.085, '#17171b', [.05, .5], [.055, .74], [.055, .95 + Math.min(0, st) * .05]);
  const up = lerpK([[0, 0], [205, 0], [225, 1], [340, 1], [365, 0], [399, 0]], n), out = lerpK([[0, 0], [52, 0], [66, 1], [84, 1], [98, 0], [399, 0]], n);
  const arm = (s, reach) => { const ex = s * (.165 + .02 * up + .03 * reach), ey = .38 - .17 * up - .04 * reach;
    line(.075, '#b9691f', [s * .115, .22], [ex, ey], [s * (.15 - .08 * up + .13 * reach), .5 - .42 * up - .13 * reach]); };
  arm(-1, 0); arm(1, out);
  const g = ctx.createLinearGradient(-.17, 0, .17, 0); g.addColorStop(0, '#d9832f'); g.addColorStop(.6, '#c8742a'); g.addColorStop(1, '#8a4a15');
  ctx.fillStyle = g; ctx.beginPath(); ctx.roundRect(-.15, .155, .3, .38, [.1, .1, .05, .05]); ctx.fill();
  ctx.beginPath(); ctx.ellipse(0, .165, .085, .045, 0, 0, 7); ctx.fill();
  ctx.fillStyle = '#1b2030'; ctx.beginPath(); ctx.ellipse(0, .075, .058, .075, 0, 0, 7); ctx.fill();
  ctx.restore();
}

window.setup = async (c, list, nwalk) => {
  cfg = c; const cv = document.querySelector('canvas'); cv.width = c.width; cv.height = c.height; ctx = cv.getContext('2d');
  off = new OffscreenCanvas(c.width, c.height); octx = off.getContext('2d');
  await document.fonts.load('100px Anton');
  const load = async u => { const i = new Image(); i.src = u; await i.decode(); return i; };
  bg = await load('raws/background.jpg'); photos = await Promise.all(list.map(f => load('raws/photos/' + encodeURIComponent(f))));
  walk = await Promise.all(nwalk.map(f => load('raws/walk/' + f)));
  makeCards();
};
window.draw = n => {
  ctx.setTransform(cfg.width / 640, 0, 0, cfg.width / 640, 0, 0); ctx.imageSmoothingQuality = 'high';
  drawBackground(n);
  cards.filter(c => c.d < 1.12).forEach(c => drawCard(c, n));
  drawTitle(n);
  drawMan(n);
  cards.filter(c => c.d >= 1.12).forEach(c => drawCard(c, n));
  return document.querySelector('canvas').toDataURL('image/jpeg', .95);
};
