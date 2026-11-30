// Usage: node render.js <outDir> [startFrame endFrame] [--only t1,t2,...]
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = __dirname;
const srv = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]); if (p === '/') p = '/index.html';
  const f = path.join(ROOT, p); if (!fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  const ext = path.extname(f); res.writeHead(200, { 'Content-Type': ext === '.js' ? 'text/javascript' : ext === '.html' ? 'text/html' : 'application/octet-stream' });
  fs.createReadStream(f).pipe(res);
}).listen(0);
(async () => {
  const port = srv.address().port; const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
  const timings = JSON.parse(fs.readFileSync(path.join(ROOT, 'timings.json'))); const mouth = JSON.parse(fs.readFileSync(path.join(ROOT, 'mouth.json')));
  const FPS = 24, N = Math.ceil((timings.duration + 0.8) * FPS);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('console', m => console.log('PAGE', m.text())); page.on('pageerror', e => console.log('PAGEERR', e.message));
  await page.addInitScript(d => { window.DATA = d; }, { timings, mouth });
  await page.goto(`http://localhost:${port}/index.html`); await page.waitForFunction('window.READY === true', null, { timeout: 120000 });
  let frames = [];
  const oi = process.argv.indexOf('--only');
  if (oi > 0) frames = process.argv[oi + 1].split(',').map(t => Math.round(parseFloat(t) * FPS));
  else { const a = parseInt(process.argv[3] || '0'), b = parseInt(process.argv[4] || String(N - 1)); for (let f = a; f <= Math.min(b, N - 1); f++) frames.push(f); }
  const t0 = Date.now();
  for (const f of frames) {
    const fn = path.join(out, `f_${String(f).padStart(5, '0')}.jpg`); if (oi < 0 && fs.existsSync(fn)) continue;
    const url = await page.evaluate(([t, fr]) => window.renderFrame(t, fr), [f / FPS, f]);
    fs.writeFileSync(fn, Buffer.from(url.split(',')[1], 'base64'));
    if (f % 48 === 0) console.log('frame', f, '/', N, ((Date.now() - t0) / 1000).toFixed(0) + 's');
  }
  console.log('done', frames.length, 'frames in', ((Date.now() - t0) / 1000).toFixed(1), 's');
  await browser.close(); srv.close();
})();
