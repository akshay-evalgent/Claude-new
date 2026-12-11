// usage: node scripts/render.mjs <compId> <framesDir> [chunk=60] [concurrency=3] [from=0|queue] [to=end]
// renders f_00000.jpg ... in chunks; chunks whose frames all exist are skipped (so a crashed render resumes).
// Several workers can run at once on different [from, to] ranges (each has its own temp folder): with software WebGL,
// one browser draws on one core, so one worker per core with concurrency 1 is the fastest way to use a multi-core machine.
import { bundle } from '@remotion/bundler';
import { selectComposition, renderFrames, openBrowser } from '@remotion/renderer';
import path from 'node:path'; import fs from 'node:fs';
const [,, id, outDir, chunkS = '60', concS = '3', fromS = '0', toS = ''] = process.argv;
fs.mkdirSync(outDir, { recursive: true });
const browserExecutable = path.resolve(process.env.BROWSER || 'scripts/chrome.sh'); const chromiumOptions = { gl: 'swangle' };
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.jsx'), publicDir: path.resolve('public') });
const composition = await selectComposition({ serveUrl, id, browserExecutable, chromiumOptions, timeoutInMilliseconds: 900000 });
const N = composition.durationInFrames, to = toS ? +toS : N - 1, chunk = +chunkS;
const name = (i) => `${outDir}/f_${String(i).padStart(5, '0')}.jpg`;
// a render that was killed mid-chunk leaves finished frames in _chunk: keep every complete JPEG (it ends with FF D9)
for (const tmp of fs.readdirSync(outDir).filter((d) => d.startsWith('_chunk')).map((d) => `${outDir}/${d}`)) { let kept = 0;
  for (const f of fs.readdirSync(tmp)) { const m = f.match(/(\d+)\.(jpe?g)$/); if (!m) continue;
    const buf = fs.readFileSync(`${tmp}/${f}`); if (buf.length > 20000 && buf[buf.length - 2] === 0xff && buf[buf.length - 1] === 0xd9 && !fs.existsSync(name(+m[1]))) { fs.renameSync(`${tmp}/${f}`, name(+m[1])); kept++; } }
  if (kept) console.log(`kept ${kept} finished frames from the interrupted chunk`); }
const t0 = Date.now(); let done = 0;
// queue mode (from = "queue"): every worker takes the next free chunk (claimed by creating a folder, which is atomic), so all
// cores stay busy until the end whatever each shot costs
const queue = fromS === 'queue';
const claim = (a) => { try { fs.mkdirSync(`${outDir}/_claim_${a}`); return true; } catch { return false; } };
for (let a = queue ? 0 : +fromS; a <= to; a += chunk) {
  if (queue && !claim(a)) continue;
  const b = Math.min(to, a + chunk - 1);
  const miss = []; for (let i = a; i <= b; i++) if (!fs.existsSync(name(i))) miss.push(i);
  if (!miss.length) { console.log(`skip ${a}-${b}`); continue; }
  const r0 = miss[0], r1 = miss[miss.length - 1];   // only the span still missing
  const tmp = `${outDir}/_chunk_${queue ? a : fromS}`; fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp);
  const c0 = Date.now();
  await renderFrames({ composition, serveUrl, outputDir: tmp, imageFormat: 'jpeg', jpegQuality: 93, frameRange: [r0, r1], concurrency: +concS, browserExecutable, chromiumOptions,
    timeoutInMilliseconds: 900000, onStart: () => {}, onFrameUpdate: () => {},
    onBrowserLog: (l) => { if (l.type === 'error') console.log('[page]', l.text.slice(0, 300)); } });
  for (const f of fs.readdirSync(tmp)) { const m = f.match(/(\d+)\.(jpe?g)$/); if (m) fs.renameSync(`${tmp}/${f}`, name(+m[1])); }
  fs.rmSync(tmp, { recursive: true, force: true });
  done += r1 - r0 + 1;
  const el = (Date.now() - t0) / 1000, per = (Date.now() - c0) / 1000 / (r1 - r0 + 1);
  console.log(`${new Date().toISOString().slice(11, 19)} frames ${r0}-${r1} done, ${per.toFixed(1)} s/frame, ${done} this run in ${(el / 60).toFixed(1)} min`);
}
console.log('ALL DONE', id, fromS, to);
// each bundle is about 1.2 GB in /tmp; drop it so repeated renders don't fill the disk
if (serveUrl.startsWith('/tmp/remotion-webpack-bundle-')) fs.rmSync(serveUrl, { recursive: true, force: true });
