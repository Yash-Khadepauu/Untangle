/**
 * Headless Chrome CDP -> High-Res Screenshots + 45-Second 1280x720 MP4 + Slide-7 GIF Recorder
 * Zero extra npm packages required! Uses Node 24 built-in WebSocket + fetch + local Chrome + ffmpeg.
 */
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_DIR = path.resolve(__dirname, "..");
const OUT_DIR = path.resolve(APP_DIR, "..", "archive", "legacy-media");
const FRAMES_DIR = path.join(APP_DIR, "_frames");
fs.mkdirSync(OUT_DIR, { recursive: true });
fs.mkdirSync(FRAMES_DIR, { recursive: true });

const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".geojson": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

function startServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || "/").split("?")[0]);
      const safePath = urlPath === "/" ? "/index.html" : urlPath;
      const fullPath = path.join(APP_DIR, safePath);
      if (!fullPath.startsWith(APP_DIR) || !fs.existsSync(fullPath)) {
        res.writeHead(404);
        res.end("Not found");
        return;
      }
      const ext = path.extname(fullPath);
      res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
      fs.createReadStream(fullPath).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => {
      resolve({ server, port: server.address().port });
    });
  });
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener("open", res, { once: true });
      this.ws.addEventListener("error", rej, { once: true });
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data.toString());
      if (msg.id && this.pending.has(msg.id)) {
        const { res, rej } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) rej(new Error(msg.error.message));
        else res(msg.result);
      }
    });
  }
  async send(method, params = {}) {
    await this.ready;
    const id = ++this.id;
    return new Promise((res, rej) => {
      this.pending.set(id, { res, rej });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() {
    this.ws.close();
  }
}

async function wait(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function waitForChrome(port) {
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (r.ok) return await r.json();
    } catch {}
    await wait(250);
  }
  throw new Error("Chrome CDP did not start in time");
}

function runCmd(cmd, args) {
  return new Promise((resolve, reject) => {
    const p = spawn(cmd, args, { stdio: "inherit" });
    p.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`${cmd} exited ${code}`))));
  });
}

async function main() {
  // Clean old frames
  for (const f of fs.readdirSync(FRAMES_DIR)) fs.unlinkSync(path.join(FRAMES_DIR, f));

  const { server, port } = await startServer();
  const cdpPort = 9333 + Math.floor(Math.random() * 500);
  const chrome = spawn(
    CHROME_PATH,
    [
      "--headless=new",
      "--disable-gpu-sandbox",
      "--no-sandbox",
      "--hide-scrollbars",
      "--disable-background-timer-throttling",
      "--disable-renderer-backgrounding",
      `--remote-debugging-port=${cdpPort}`,
      "--window-size=1280,720",
      "about:blank",
    ],
    { stdio: "ignore" }
  );

  try {
    const targets = await waitForChrome(cdpPort);
    const pageTarget = targets.find((t) => t.type === "page") || targets[0];
    const cdp = new CDP(pageTarget.webSocketDebuggerUrl);

    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", {
      width: 1280,
      height: 720,
      deviceScaleFactor: 1,
      mobile: false,
    });

    await cdp.send("Page.navigate", { url: `http://127.0.0.1:${port}/` });
    // Wait until app finishes loading live JSON data
    for (let i = 0; i < 60; i++) {
      const r = await cdp.send("Runtime.evaluate", {
        expression: "window.__JAAL_READY__ === true",
        returnByValue: true,
      });
      if (r.result?.value) break;
      await wait(250);
    }
    await wait(600);

    // 45-second video @ 12 fps = 540 crisp deterministic frames (perfect smooth playback!)
    const FPS = 12;
    const DURATION_S = 45;
    const TOTAL_FRAMES = FPS * DURATION_S;

    // Choreographed 6-act storyline
    const snapPoints = {
      shot_01_live_forward: 120,     // 10s
      shot_02_reverse_hindcast: 260, // 21.6s
      shot_03_delay_14d: 365,        // 30.4s
      shot_04_reroute_ledger: 470,   // 39.1s
    };

    for (let i = 0; i < TOTAL_FRAMES; i++) {
      const t = i / FPS; // seconds 0..45
      await cdp.send("Runtime.evaluate", {
        expression: `window.__setDemoTime(${t.toFixed(3)})`,
      });
      const { data } = await cdp.send("Page.captureScreenshot", { format: "png" });
      const buf = Buffer.from(data, "base64");
      const fname = path.join(FRAMES_DIR, `frame_${String(i).padStart(4, "0")}.png`);
      fs.writeFileSync(fname, buf);

      for (const [shotName, targetFrame] of Object.entries(snapPoints)) {
        if (i === targetFrame) {
          fs.writeFileSync(path.join(OUT_DIR, `${shotName}.png`), buf);
        }
      }
      if (i % 60 === 0) console.log(`Captured ${i}/${TOTAL_FRAMES} frames (t=${t.toFixed(1)}s)`);
    }
    console.log(`Captured all ${TOTAL_FRAMES} frames.`);

    cdp.close();
  } finally {
    chrome.kill();
    server.close();
  }

  // Encode silky 1280x720 H.264 MP4 (universally playable everywhere: YouTube, WhatsApp, Drive, VLC)
  const mp4Path = path.join(OUT_DIR, "untangle_goa_poc_45s.mp4");
  await runCmd("ffmpeg", [
    "-y",
    "-framerate", "12",
    "-i", path.join(FRAMES_DIR, "frame_%04d.png"),
    "-c:v", "libx264",
    "-pix_fmt", "yuv420p",
    "-crf", "20",
    "-preset", "medium",
    "-movflags", "+faststart",
    mp4Path,
  ]);

  // Also encode compact Slide-7 animated GIF (looping 14s highlight @ 8fps, 800px wide)
  const gifPath = path.join(OUT_DIR, "untangle_highlight.gif");
  await runCmd("ffmpeg", [
    "-y",
    "-ss", "6",
    "-t", "20",
    "-i", mp4Path,
    "-vf", "fps=6,scale=800:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer",
    "-loop", "0",
    gifPath,
  ]);

  // Cleanup temp PNG frames to keep workspace lean
  fs.rmSync(FRAMES_DIR, { recursive: true, force: true });

  console.log("MP4:", mp4Path, (fs.statSync(mp4Path).size / 1024 / 1024).toFixed(2), "MB");
  console.log("GIF:", gifPath, (fs.statSync(gifPath).size / 1024 / 1024).toFixed(2), "MB");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
