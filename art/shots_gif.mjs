// Records the four "one year" moments on the landing as looping GIFs, from the web game in headless Chrome.
// Same staged scenes as the trailer (?shot=orders|report|plague|over), with the report clock unfrozen so the
// harvest, the rats and the plague play out instead of holding one frame.
// Usage: node art/shots_gif.mjs [base url] [shot,shot]   (needs Chrome, ffmpeg and a server for web/: python3 -m http.server 8765 --directory web)
import { spawn } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const BASE = process.argv[2] || "http://localhost:8765", ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", PORT = 9335, FPS = 10, SECONDS = 5, W = 1280, H = 800, OUT_W = 720;
const SHOTS = process.argv[3] ? process.argv[3].split(",") : ["orders", "report", "plague", "over"];
// the orders screen holds still, so a hand works the feed and plant sliders, one full swing per clip so it loops clean, a few steps a second so capture keeps up
const HAND = `(() => { const t0 = performance.now(), q = () => [...document.querySelectorAll("[data-range=feed],[data-range=plant]")], base = q().map(r => +r.value);
  setInterval(() => { const p = (performance.now() - t0) / ${SECONDS_MS()} * 2 * Math.PI;  // the panel redraws its sliders on input: find them each time
    q().forEach((r, i) => { const lo = +r.min, hi = +r.max; r.value = Math.max(lo, Math.min(hi, base[i] - (1 - Math.cos(p + i)) * .22 * (hi - lo)));
      r.dispatchEvent(new Event("input", { bubbles: true })); }); }, 120); })()`;
function SECONDS_MS() { return SECONDS * 1000; }

const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, "--hide-scrollbars", "--mute-audio",
  `--user-data-dir=${mkdtempSync(join(tmpdir(), "hamurapi-gif-"))}`, "about:blank"], { stdio: "ignore" });
const sleep = ms => new Promise(r => setTimeout(r, ms));

try {
  for (let i = 0; i < 150; i++) { try { await fetch(`http://localhost:${PORT}/json/version`); break; } catch { await sleep(200); } }
  const tab = await (await fetch(`http://localhost:${PORT}/json/new?about:blank`, { method: "PUT" })).json();
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise(r => ws.addEventListener("open", r));
  let id = 0; const waiting = new Map();
  ws.addEventListener("message", m => { const msg = JSON.parse(m.data); if (msg.id) { waiting.get(msg.id)?.(msg); waiting.delete(msg.id); } });
  const send = (method, params = {}) => new Promise(r => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: "light" }] });
  // warm-up: the first load after Chrome starts can take seconds on a slow Mac and would record a blank page
  await send("Page.navigate", { url: `${BASE}/play/?shot=title` }); await sleep(5000);
  for (const shot of SHOTS) {
    const out = join(ROOT, `web/shots/${shot}.gif`);
    // one palette per clip, built from its own frames; bayer dither keeps the pixel art flat and the file small
    const gif = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", FPS, "-c:v", "mjpeg", "-i", "-",
      "-filter_complex", `scale=${OUT_W}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=80:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle`,
      "-loop", "0", out], { stdio: ["pipe", "inherit", "inherit"] });
    await send("Page.navigate", { url: `${BASE}/play/?shot=${shot}` }); await sleep(2500);
    // the staged report holds one moment (frozenAge); let it run from a second in instead
    await send("Runtime.evaluate", { expression: "if (G.phase === 'report') { G.frozenAge = null; G.reportStart = performance.now() / 1000 - 1; }" });
    if (shot === "orders") await send("Runtime.evaluate", { expression: HAND });
    const start = Date.now(), want = SECONDS * FPS;
    let grabs = 0;
    for (let done = 0; done < want; grabs++) {  // grab as fast as Chrome gives them, repeat a frame to hold the rate
      const jpg = Buffer.from((await send("Page.captureScreenshot", { format: "jpeg", quality: 92, optimizeForSpeed: true })).result.data, "base64");
      for (const due = Math.min(want, Math.max(done + 1, Math.round((Date.now() - start) / 1000 * FPS))); done < due; done++)
        if (!gif.stdin.write(jpg)) await new Promise(r => gif.stdin.once("drain", r));
    }
    gif.stdin.end(); await new Promise(r => gif.on("close", r));
    console.log(`  web/shots/${shot}.gif: ${grabs} grabs for ${want} frames`);
  }
} finally { chrome.kill(); }
