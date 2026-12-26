// node render.js            -> out/recap.mp4
// node render.js 0,40,120   -> only those stills, in frames/
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), os = require('os'), { spawn } = require('child_process');
const ls = d => fs.existsSync(d) ? fs.readdirSync(d).filter(f => /\.(jpe?g|png|webp)$/i.test(f)).sort((a, b) => a.localeCompare(b, 'en', { numeric: true })) : [];
(async () => {
  process.chdir(__dirname);
  const cfg = JSON.parse(fs.readFileSync('config.json'));
  const open = async () => {
    const b = await chromium.launch(), p = await b.newPage();
    p.on('pageerror', e => { console.error(e); process.exit(1); });
    await p.route('http://film/**', r => { const f = path.join('.', decodeURIComponent(new URL(r.request().url()).pathname));
      fs.existsSync(f) ? r.fulfill({ path: f }) : r.fulfill({ status: 404 }); });
    await p.goto('http://film/index.html');
    await p.evaluate(([c, l, w]) => setup(c, l, w), [cfg, ls('raws/photos'), ls('raws/walk')]);
    return { frame: async n => Buffer.from((await p.evaluate(n => draw(n), n)).split(',')[1], 'base64'), close: () => b.close() };
  };
  if (process.argv[2]) {
    const w = await open(); fs.mkdirSync('frames', { recursive: true });
    for (const n of process.argv[2].split(',').map(Number)) fs.writeFileSync(`frames/${String(n).padStart(4, '0')}.jpg`, await w.frame(n));
    return w.close();
  }
  fs.mkdirSync('out', { recursive: true });
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', cfg.fps, '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=in_range=pc:in_color_matrix=bt601:out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p',
    '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', 'out/recap.mp4'], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((ok, no) => ff.on('close', c => c ? no(new Error('ffmpeg exit ' + c)) : ok()));
  // one browser per core; frames are drawn out of order and written in order
  const ready = new Map(); let next = 0, write = 0;
  const flush = () => { while (ready.has(write)) { ff.stdin.write(ready.get(write)); ready.delete(write++); } };
  await Promise.all(Array.from({ length: Math.max(1, os.cpus().length) }, async () => {
    const w = await open();
    while (next < cfg.frames) { const n = next++; ready.set(n, await w.frame(n)); flush(); }
    await w.close();
  }));
  ff.stdin.end(); await done;
})().catch(e => { console.error(e); process.exit(1); });
