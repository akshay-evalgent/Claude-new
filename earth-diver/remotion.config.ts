import { Config } from "@remotion/cli/config";
import fs from "fs";

// Three.js needs a GL backend in headless Chrome. "swangle" is software GL and works everywhere;
// switch to "angle" on a machine with a GPU for a much faster render.
Config.setChromiumOpenGlRenderer((process.env.EARTH_DIVER_GL as any) ?? "swangle");
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(95);
Config.setCodec("h264");
Config.setCrf(17);
Config.setPixelFormat("yuv420p");
Config.setOverwriteOutput(true);

// Use a pre-installed headless shell if there is one (cloud containers), else let Remotion fetch its own.
const preinstalled = "/opt/pw-browsers/chromium_headless_shell-1243/chrome-linux/chrome-headless-shell";
if (fs.existsSync(preinstalled)) Config.setBrowserExecutable(preinstalled);
