// usage: node scripts/render.mjs <compId> <framesDir> [chunk=60] [concurrency=3] [from=0] [to=end]
// renders f_00000.jpg ... in chunks; chunks whose frames all exist are skipped (so a crashed render resumes)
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
const t0 = Date.now(); let done = 0;
for (let a = +fromS; a <= to; a += chunk) {
  const b = Math.min(to, a + chunk - 1);
  let all = true; for (let i = a; i <= b; i++) if (!fs.existsSync(name(i))) { all = false; break; }
  if (all) { console.log(`skip ${a}-${b}`); continue; }
  const tmp = `${outDir}/_chunk`; fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp);
  const c0 = Date.now();
  await renderFrames({ composition, serveUrl, outputDir: tmp, imageFormat: 'jpeg', jpegQuality: 93, frameRange: [a, b], concurrency: +concS, browserExecutable, chromiumOptions,
    timeoutInMilliseconds: 900000, onStart: () => {}, onFrameUpdate: () => {},
    onBrowserLog: (l) => { if (l.type === 'error') console.log('[page]', l.text.slice(0, 300)); } });
  for (const f of fs.readdirSync(tmp)) { const m = f.match(/(\d+)\.(jpe?g)$/); if (m) fs.renameSync(`${tmp}/${f}`, name(+m[1])); }
  fs.rmSync(tmp, { recursive: true, force: true });
  done += b - a + 1;
  const el = (Date.now() - t0) / 1000, per = (Date.now() - c0) / 1000 / (b - a + 1);
  console.log(`${new Date().toISOString().slice(11, 19)} frames ${a}-${b} done, ${per.toFixed(1)} s/frame, ${done} this run in ${(el / 60).toFixed(1)} min`);
}
console.log('ALL DONE', id);
fs.writeFileSync(`${outDir}/../${id}_done.txt`, 'done\n');
