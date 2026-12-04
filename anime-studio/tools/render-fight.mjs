#!/usr/bin/env node
/* Render the duel to an MP4, frame by frame, with its synthesized soundtrack.

   node tools/render-fight.mjs [out.mp4] [--fps 24] [--size 1280x720] [--mood day|dusk|night]
                               [--from 0] [--to <seconds>] [--three path/to/three.min.js] [--swiftshader]

   Needs Playwright (npm i -D playwright, then npx playwright install chromium) and ffmpeg on PATH.
   Every frame is evaluated at an exact time on the fight clock, so the video is identical on every run
   and on every machine, no matter how slowly it renders. --swiftshader forces software WebGL for
   machines (or containers) without a GPU; --three serves a local copy of three.js instead of the CDN. */
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const opt = (name, def) => { const i = argv.indexOf('--' + name); return i >= 0 ? argv[i + 1] : def; };
const flag = (name) => argv.includes('--' + name);
const VALUED = ['--fps', '--size', '--mood', '--from', '--to', '--three'];
const out = path.resolve(argv.find((a, i) => !a.startsWith('--') && !VALUED.includes(argv[i - 1])) || 'duel.mp4');
const fps = +opt('fps', 24), [W, H] = opt('size', '1280x720').split('x').map(Number), mood = opt('mood', 'day');
const threeLocal = opt('three', null);

let chromium;
try { ({ chromium } = require('playwright')); } catch { console.error('Playwright not found: npm i -D playwright && npx playwright install chromium'); process.exit(1); }

const args = flag('swiftshader') ? ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] : ['--ignore-gpu-blocklist', '--enable-gpu-rasterization'];
const browser = await chromium.launch({ args });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('[page]', e.message));
if (threeLocal) { const body = fs.readFileSync(threeLocal, 'utf8'); await page.route('**/three.min.js', (r) => r.fulfill({ body, contentType: 'application/javascript' })); }
await page.goto(pathToFileURL(path.join(ROOT, 'worlds/mountain-lake/index.html')).href);
await page.waitForFunction(() => window.animeWorld && window.animeWorld.fight, null, { timeout: 300000 });
await page.evaluate(async (mood) => {
  const w = window.animeWorld; w.freeze(true);
  if (mood !== 'day') w.setMood(mood);
  await document.fonts.ready;
  w.fight.enter({ autoplay: false });
  document.body.classList.add('export');
}, mood);
const duration = await page.evaluate(() => window.animeWorld.fight.duration);
const t0 = +opt('from', 0), t1 = Math.min(+opt('to', duration), duration), frames = Math.round((t1 - t0) * fps);
console.log(`duel: ${duration.toFixed(2)} s · rendering ${frames} frames at ${W}x${H}, ${fps} fps`);

// soundtrack: the same Web Audio graph as live playback, rendered offline
const wavPath = out.replace(/\.mp4$/i, '') + '.wav';
fs.writeFileSync(wavPath, Buffer.from(await page.evaluate(() => window.animeWorld.fight.renderWav()), 'base64'));

const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
  '-ss', String(t0), '-t', String(t1 - t0), '-i', wavPath,
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
  '-c:a', 'aac', '-b:a', '192k', '-shortest', out], { stdio: ['pipe', 'inherit', 'inherit'] });
const started = Date.now();
// warm the cloth sim up to the first frame so a partial render matches the full one
await page.evaluate(({ t0, fps }) => { const f = window.animeWorld.fight; for (let t = Math.max(0, t0 - 1); t < t0; t += 1 / fps) f.renderAt(t); }, { t0, fps });
for (let i = 0; i < frames; i++) {
  await page.evaluate((t) => window.animeWorld.fight.renderAt(t), t0 + i / fps);
  const png = await page.screenshot({ type: 'png' });
  if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once('drain', r));
  if (i % fps === 0) { const el = (Date.now() - started) / 1000; process.stdout.write(`\r  ${i}/${frames} frames · ${el.toFixed(0)} s elapsed · ~${((frames - i) * el / Math.max(i, 1)).toFixed(0)} s left   `); }
}
ff.stdin.end();
await new Promise((r) => ff.on('close', r));
await browser.close();
console.log(`\nwrote ${out}`);
