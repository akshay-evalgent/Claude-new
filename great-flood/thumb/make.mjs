// node thumb/make.mjs  → thumb/cover-vertical.jpg (1080x1920), thumb/thumbnail-16x9.jpg (1280x720)
import { createRequire } from "module";
const { chromium } = createRequire(import.meta.url)("playwright");
import { fileURLToPath } from "url";
const dir = fileURLToPath(new URL(".", import.meta.url));
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1300, height: 2700 }, deviceScaleFactor: 1 });
await p.goto("file://" + dir + "thumb.html");
await p.evaluate(() => document.fonts.ready);
await p.locator("#v").screenshot({ path: dir + "cover-vertical.jpg", quality: 93, type: "jpeg" });
await p.locator("#h").screenshot({ path: dir + "thumbnail-16x9.jpg", quality: 93, type: "jpeg" });
await b.close();
