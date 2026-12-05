// Bundle once, render a list of frames as stills, and tile them into a contact sheet.
// usage: node scripts/stills.mjs <outPrefix> <scale> <t1,t2,... seconds>
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition, openBrowser } from "@remotion/renderer";
import fs from "fs";
import path from "path";
import { execFileSync } from "child_process";

const [prefix = "build/stills/s", scaleArg = "0.5", timesArg = "1"] = process.argv.slice(2);
const times = timesArg.split(",").map(Number);
const scale = Number(scaleArg);
fs.mkdirSync(path.dirname(prefix), { recursive: true });
const exe = "/opt/pw-browsers/chromium_headless_shell-1243/chrome-linux/chrome-headless-shell";
const browserExecutable = fs.existsSync(exe) ? exe : undefined;
const chromiumOptions = { gl: process.env.EARTH_DIVER_GL ?? "swangle" };
const t0 = Date.now();
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), outDir: path.resolve("build/bundle") });
console.log("bundled in", ((Date.now() - t0) / 1000).toFixed(1), "s");
const browser = await openBrowser("chrome", { browserExecutable, chromiumOptions });
const composition = await selectComposition({ serveUrl, id: "EarthDiver", puppeteerInstance: browser, browserExecutable, chromiumOptions });
const files = [];
for (const t of times) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(t * composition.fps));
  const out = `${prefix}_${t.toFixed(2).padStart(6, "0")}.jpg`;
  const t1 = Date.now();
  await renderStill({ composition, serveUrl, output: out, frame, scale, imageFormat: "jpeg", jpegQuality: 88, puppeteerInstance: browser, browserExecutable, chromiumOptions,
    onBrowserLog: (l) => { if (l.type === "error" || /error|warn/i.test(l.text)) console.log("[browser]", l.text.slice(0, 400)); } });
  console.log(out, ((Date.now() - t1) / 1000).toFixed(1), "s");
  files.push(out);
}
await browser.close({ silent: true });
if (files.length > 1) {
  const cols = Math.min(files.length, Number(process.env.COLS ?? 5));
  const rows = Math.ceil(files.length / cols);
  const args = [];
  for (const f of files) args.push("-i", f);
  args.push("-filter_complex", `${files.map((_, i) => `[${i}:v]`).join("")}xstack=inputs=${files.length}:layout=${files.map((_, i) => `${i % cols === 0 ? "0" : Array.from({ length: i % cols }, (_, k) => `w${k}`).join("+")}_${Math.floor(i / cols) === 0 ? "0" : Array.from({ length: Math.floor(i / cols) }, (_, k) => `h${k * cols}`).join("+")}`).join("|")}:fill=black`, "-y", `${prefix}_sheet.jpg`);
  execFileSync("ffmpeg", ["-loglevel", "error", ...args]);
  console.log("sheet:", `${prefix}_sheet.jpg`, rows, "x", cols);
}
