import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "path";
const [out, ...frames] = process.argv.slice(2);
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const exe = "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome";
const composition = await selectComposition({ serveUrl, id: "Ep5Guide", browserExecutable: exe });
for (const f of frames) await renderStill({ composition, serveUrl, output: `${out}/g${String(f).padStart(3, "0")}.png`, frame: Number(f), imageFormat: "png", browserExecutable: exe });
console.log("done", frames.length);
