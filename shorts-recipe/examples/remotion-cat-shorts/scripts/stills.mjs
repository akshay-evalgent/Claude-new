// usage: node scripts/stills.mjs <compId> <outDir> <frame|frame:props-json> ...   (one bundle, one browser, many stills)
import { bundle } from '@remotion/bundler';
import { selectComposition, renderStill, openBrowser } from '@remotion/renderer';
import path from 'node:path'; import fs from 'node:fs';
const [,, id, outDir, ...jobs] = process.argv; fs.mkdirSync(outDir, { recursive: true });
const browserExecutable = path.resolve(process.env.BROWSER || 'scripts/chrome.sh'); const chromiumOptions = { gl: 'swangle' };
const t0 = Date.now();
const serveUrl = await bundle({ entryPoint: path.resolve('src/index.jsx'), publicDir: path.resolve('public') });
const browser = await openBrowser('chrome', { browserExecutable, chromiumOptions });
for (const j of jobs) {
  const [fr, pj] = j.split('@'); const inputProps = pj ? JSON.parse(pj) : {};
  const composition = await selectComposition({ serveUrl, id, inputProps, puppeteerInstance: browser, timeoutInMilliseconds: 900000 });
  const out = `${outDir}/${id}_${fr}${pj ? '_' + Object.values(inputProps).join('_') : ''}.jpg`;
  const t1 = Date.now();
  await renderStill({ composition, serveUrl, output: out, frame: +fr, inputProps, puppeteerInstance: browser, imageFormat: 'jpeg', jpegQuality: 90, timeoutInMilliseconds: 900000,
    onBrowserLog: (l) => { if (!/deprecated|THREE.Clock/.test(l.text)) console.log('[page]', l.type, l.text.slice(0, 400)); } });
  console.log('still', out, ((Date.now() - t1) / 1000).toFixed(1) + 's');
}
await browser.close({ silent: true });
if (serveUrl.startsWith("/tmp/remotion-webpack-bundle-")) fs.rmSync(serveUrl, { recursive: true, force: true });
console.log('total', ((Date.now() - t0) / 1000).toFixed(0) + 's');
