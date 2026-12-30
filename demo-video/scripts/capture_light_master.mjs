import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.resolve(__dirname, "..");
const TIMINGS = JSON.parse(fs.readFileSync(path.join(OUT_DIR, "timings.json"), "utf8"));
const S = TIMINGS.scenes;
const TOTAL = TIMINGS.total_duration;

// True 30 fps silky-smooth capture! Supports --part=A|B --port=9625 for 2x parallel speed.
const FPS = 30;
const totalFrames = Math.ceil(TOTAL * FPS);
const args = Object.fromEntries(process.argv.slice(2).map((a) => {
  const [k, v] = a.replace(/^--/, "").split("=");
  return [k, v ?? "true"];
}));
const part = args.part || "FULL";
const cdpPort = Number(args.port || (part === "B" ? 9626 : 9625));
const midFrame = Math.floor(totalFrames / 2);
const startFrame = part === "B" ? midFrame : 0;
const endFrame = part === "A" ? midFrame : totalFrames;
const OUT_MP4 = path.join(
  OUT_DIR,
  part === "A" ? "_partA.mp4" : part === "B" ? "_partB.mp4" : "untangle_light_raw.mp4"
);

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const URL = "http://127.0.0.1:8080/";
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu-sandbox",
    `--remote-debugging-port=${cdpPort}`,
    "--window-size=1280,720",
    "about:blank",
  ],
  { stdio: "ignore" }
);

let targets;
for (let i = 0; i < 50; i++) {
  try {
    targets = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
    break;
  } catch {
    await wait(200);
  }
}
if (!targets?.length) {
  chrome.kill();
  throw new Error(`Could not connect to Chrome CDP on port ${cdpPort}`);
}

const ws = new WebSocket((targets.find((t) => t.type === "page") || targets[0]).webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r, { once: true }));

let msgId = 0;
const pending = new Map();
const errors = [];
ws.addEventListener("message", (ev) => {
  const m = JSON.parse(ev.data.toString());
  if (m.id && pending.has(m.id)) {
    const p = pending.get(m.id);
    pending.delete(m.id);
    m.error ? p.rej(m.error) : p.res(m.result);
  }
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails?.text || "exception");
  if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") {
    errors.push(m.params.args.map((a) => a.value || a.description).join(" "));
  }
});

const send = (method, params = {}) =>
  new Promise((res, rej) => {
    const k = ++msgId;
    pending.set(k, { res, rej });
    ws.send(JSON.stringify({ id: k, method, params }));
  });

const evalJS = async (expression) => {
  const res = await send("Runtime.evaluate", { expression, returnByValue: true });
  if (res.exceptionDetails) {
    console.warn(`[${part}] eval exception:`, res.exceptionDetails.text, res.exceptionDetails.exception?.description || "");
  }
  return res.result?.value;
};

await send("Page.enable");
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", {
  width: 1280,
  height: 720,
  deviceScaleFactor: 1.5, // exact 1920x1080 output with legible 1280x720 desktop UI scale
  mobile: false,
});

await send("Page.navigate", { url: URL });
for (let i = 0; i < 60; i++) {
  if (await evalJS("window.__JAAL_READY__ === true")) break;
  await wait(200);
}
await wait(600);

// Inject Light-Mode broadcast overlays, persistent "EARLY PROTOTYPE" pill, and toast placement fix
// Zero edits to poc/index.html on disk!
await evalJS(`
(() => {
  localStorage.clear();
  window.__setThemeForCapture('light');
  document.getElementById('storyBar').classList.remove('show');
  document.getElementById('toast').classList.remove('show');
  window.__switchRailTabForCapture('dispatch');
  window.__setDemoTime(6.0);

  try {
    Object.defineProperty(navigator, 'clipboard', {
      configurable: true,
      value: { writeText: () => Promise.resolve() }
    });
  } catch {}

  const style = document.createElement('style');
  style.textContent = \`
    #cineIntro, #cineOutro, #storyBar { display: none !important; }
    /* Disable browser transitions so our 30 fps frame-by-frame math is silky & exact */
    *, *::before, *::after { transition: none !important; animation: none !important; }

    /* Move app toast to clean open top-map zone so it NEVER touches bottom subtitles! */
    #toast {
      top: 112px !important;
      bottom: auto !important;
      left: 590px !important;
      transform: translateX(-50%) !important;
      z-index: 9400 !important;
      box-shadow: 0 10px 28px rgba(15,23,42,0.18) !important;
      font-size: 12px !important;
      padding: 8px 16px !important;
    }

    .v-spot {
      outline: 3px solid #0284C7 !important;
      outline-offset: 2px !important;
      box-shadow: 0 0 0 6px rgba(2,132,199,0.22) !important;
    }

    #protoBadge {
      position: fixed;
      z-index: 9500;
      top: 72px;
      left: 50%;
      transform: translateX(-50%);
      display: flex;
      align-items: center;
      gap: 7px;
      padding: 5px 11px;
      border-radius: 999px;
      background: rgba(255, 251, 235, 0.96);
      border: 1.5px solid #D97706;
      box-shadow: 0 4px 14px rgba(15,23,42,0.10);
      font-family: 'Fira Sans', 'Segoe UI', sans-serif;
      font-size: 10.2px;
      font-weight: 700;
      letter-spacing: 0.04em;
      color: #92400E;
      opacity: 0;
      pointer-events: none;
      white-space: nowrap;
    }
    #protoBadge .dot { width: 7px; height: 7px; border-radius: 50%; background: #D97706; flex-shrink: 0; }
    #protoBadge .sep { opacity: 0.45; font-weight: 500; }
    #protoBadge .sub { font-weight: 600; color: #78350F; letter-spacing: 0.01em; }

    #vOverlay {
      position: fixed;
      inset: 0;
      z-index: 9000;
      display: flex;
      align-items: center;
      justify-content: center;
      padding-bottom: 84px;
      background: rgba(241, 246, 251, 0.82);
      pointer-events: none;
      opacity: 0;
      font-family: 'Fira Sans', 'Segoe UI', sans-serif;
      will-change: opacity;
    }
    .v-card {
      width: 820px;
      max-width: 90vw;
      background: rgba(255, 255, 255, 0.97);
      border: 1.5px solid #CBD5E1;
      border-radius: 24px;
      padding: 40px 46px 36px;
      box-shadow: 0 24px 60px rgba(15, 23, 42, 0.14), 0 2px 8px rgba(15, 23, 42, 0.05);
      text-align: center;
      color: #0F172A;
    }
    .v-kicker {
      display: inline-flex; align-items: center; gap: 7px;
      padding: 5px 14px; border-radius: 999px;
      background: #E0F2FE; color: #0369A1;
      font-size: 11.5px; font-weight: 700; letter-spacing: 0.09em;
      text-transform: uppercase; margin-bottom: 18px;
    }
    .v-kicker.amber { background: #FEF3C7; color: #B45309; }
    .v-big-stat { font-size: 74px; font-weight: 800; line-height: 1.0; letter-spacing: -0.03em; color: #0F172A; }
    .v-big-stat span { color: #0284C7; }
    .v-lead { font-size: 20px; font-weight: 500; color: #334155; margin-top: 10px; line-height: 1.38; }
    .v-stat-bar {
      width: 560px; max-width: 100%; height: 14px;
      border-radius: 999px; background: #E2E8F0;
      margin: 26px auto 14px; overflow: hidden; display: flex;
    }
    .v-bar-pulled { background: linear-gradient(90deg, #0284C7, #0D9488); height: 100%; }
    .v-bar-left { background: linear-gradient(90deg, #F59E0B, #EA580C); height: 100%; }
    .v-stat-row {
      display: flex; justify-content: center; gap: 36px; margin-top: 8px;
      font-size: 14.5px; font-weight: 600; color: #334155;
    }
    .v-chip {
      display: inline-flex; align-items: center; gap: 8px;
      padding: 8px 16px; border-radius: 12px;
      background: #FFFBEB; border: 1.5px solid #F59E0B;
      color: #92400E; font-weight: 700; font-size: 16px;
      margin-top: 16px;
    }
    .v-source { margin-top: 22px; font-size: 11.5px; color: #64748B; letter-spacing: 0.01em; }
    .v-hero-mark {
      width: 78px; height: 78px; margin: 0 auto 16px; border-radius: 22px;
      background: linear-gradient(135deg, #0284C7 0%, #0D9488 100%);
      display: flex; align-items: center; justify-content: center;
      box-shadow: 0 12px 28px rgba(2,132,199,0.28);
    }
    .v-hero-word { font-size: 72px; font-weight: 800; letter-spacing: 0.14em; color: #0F172A; line-height: 1.02; margin-left: 0.14em; }
    .v-hero-sub { font-size: 20px; font-weight: 500; color: #475569; margin-top: 10px; }
    .v-road-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 26px; text-align: left; }
    .v-road-tile { border: 1.5px solid #E2E8F0; border-radius: 16px; padding: 16px 14px; background: #F8FAFC; }
    .v-road-ico { width: 34px; height: 34px; border-radius: 10px; display: flex; align-items: center; justify-content: center; background: #E0F2FE; color: #0284C7; margin-bottom: 10px; }
    .v-road-t { font-size: 14px; font-weight: 700; color: #0F172A; line-height: 1.2; }
    .v-road-d { font-size: 11.5px; color: #64748B; margin-top: 5px; line-height: 1.35; }
    .v-core-strip { display: flex; justify-content: center; gap: 10px; flex-wrap: wrap; margin-top: 22px; }
    .v-core-pill { padding: 7px 14px; border-radius: 999px; background: #F0F9FF; border: 1px solid #BAE6FD; color: #0369A1; font-size: 13px; font-weight: 600; }
  \`;
  document.head.appendChild(style);

  const ms = document.querySelector('.seg-tabs')?.getBoundingClientRect();
  const zc = document.querySelector('.zoom-group')?.getBoundingClientRect();
  const badge = document.createElement('div');
  badge.id = 'protoBadge';
  badge.innerHTML = '<span class="dot"></span><span>EARLY PROTOTYPE</span><span class="sep">|</span><span class="sub">Estimates, not confirmed sightings</span>';
  if (ms && zc && zc.left > ms.right + 120) {
    badge.style.left = ((ms.right + zc.left) / 2) + 'px';
    badge.style.top = (ms.top + (ms.height - 26) / 2) + 'px';
  }
  document.body.appendChild(badge);

  // Place toast cleanly centered over open upper-right map zone right below the badge
  const toastEl = document.getElementById('toast');
  if (toastEl && ms && zc) {
    toastEl.style.left = ((ms.right + zc.left) / 2) + 'px';
    toastEl.style.top = (ms.bottom + 12) + 'px';
  }

  const ov = document.createElement('div');
  ov.id = 'vOverlay';
  document.body.appendChild(ov);

  window.__renderFrameState = (cfg) => {
    const ovEl = document.getElementById('vOverlay');
    const bEl = document.getElementById('protoBadge');

    document.querySelectorAll('.v-spot').forEach(e => e.classList.remove('v-spot'));
    if (cfg.spot) {
      const el = document.querySelector(cfg.spot);
      if (el) el.classList.add('v-spot');
    }
    bEl.style.opacity = cfg.showBadge ? String(cfg.badgeOpacity ?? 1) : '0';

    if (!cfg.overlay) {
      ovEl.style.opacity = '0';
      if (ovEl.dataset.key !== '') { ovEl.dataset.key = ''; ovEl.innerHTML = ''; }
    } else {
      ovEl.style.opacity = String(cfg.ovOpacity ?? 1);
      if (ovEl.dataset.key !== cfg.ovKey) {
        ovEl.dataset.key = cfg.ovKey;
        ovEl.innerHTML = cfg.overlay;
      }
    }

    const rb = document.querySelector('.rail-body');
    if (rb && typeof cfg.railScroll === 'number') {
      rb.scrollTop = cfg.railScroll;
    } else if (rb && cfg.railScroll && typeof cfg.railScroll === 'object' && cfg.railScroll.target === 'delay') {
      const card = document.getElementById('delaySlider')?.closest('.card');
      if (card) {
        const dest = Math.max(0, rb.scrollTop + (card.getBoundingClientRect().top - rb.getBoundingClientRect().top) - 10);
        rb.scrollTop = dest * cfg.railScroll.prog;
      }
    }
  };
})();
`);

// Smooth easing curves
const clamp01 = (x) => Math.max(0, Math.min(1, x));
const smoothstep = (e0, e1, x) => {
  const t = clamp01((x - e0) / (e1 - e0));
  return t * t * (3 - 2 * t);
};
const easeOutCubic = (e0, e1, x) => {
  const t = clamp01((x - e0) / (e1 - e0));
  return 1 - (1 - t) ** 3;
};
const easeInOutQuad = (e0, e1, x) => {
  const t = clamp01((x - e0) / (e1 - e0));
  return t < 0.5 ? 2 * t * t : 1 - ((-2 * t + 2) ** 2) / 2;
};

// SVG icons
const HERO_SVG = `<svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><path d="M8.5 15.5c2-1 2-6 4-7s2.5 2 3 3.5"/></svg>`;
const ICO_WA = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg>`;
const ICO_RADAR = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 12l5.5-5.5"/></svg>`;
const ICO_QR = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3h-3zM19 14h2v2M14 19h2v2M19 19h2v2"/></svg>`;
const ICO_RECYCLE = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 19H4.815a1.83 1.83 0 0 1-1.57-.881 1.785 1.785 0 0 1-.004-1.784L7.196 9.5"/><path d="M11 19h8.2a1.8 1.8 0 0 0 1.55-.89 1.8 1.8 0 0 0-.02-1.82l-3.95-6.66"/><path d="m14.2 5.4-1.4-2.4a1.8 1.8 0 0 0-3.1 0L6.8 8"/><path d="m10 15-3 4 3 4"/></svg>`;

function buildHookHtml(t) {
  const slideIn = easeOutCubic(0.0, 0.55, t);
  const ty = ((1 - slideIn) * 20).toFixed(2);
  const pulledW = (76 * easeOutCubic(0.3, 2.8, t)).toFixed(2);
  const leftW = (24 * easeOutCubic(5.2, 7.2, t)).toFixed(2);
  const remOp = easeOutCubic(5.1, 5.7, t);
  const remTy = ((1 - remOp) * 10).toFixed(2);
  return `
    <div class="v-card" style="transform:translateY(${ty}px);">
      <div class="v-kicker">GOA, INDIA &nbsp;·&nbsp; 2024 – 2026</div>
      <div class="v-big-stat"><span>15.8</span> tonnes</div>
      <div class="v-lead">of ghost fishing nets pulled out of Goa's waters</div>
      <div class="v-stat-bar">
        <div class="v-bar-pulled" style="width:${pulledW}%"></div>
        <div class="v-bar-left" style="width:${leftW}%"></div>
      </div>
      <div class="v-stat-row">
        <span style="color:#0369A1;">● 15.8 t recovered (2024–26)</span>
        <span style="color:#B45309;opacity:${(0.28 + 0.72 * remOp).toFixed(3)};">● 5+ t est. still in the water</span>
      </div>
      <div class="v-chip" style="opacity:${remOp.toFixed(3)};transform:translateY(${remTy}px);">Est. 5+ tonnes still out there — drifting &amp; trapping marine life</div>
      <div class="v-source">Sources: TREE Foundation · Indian Coast Guard · Eicher Group Foundation · O Heraldo (Dec 2026)</div>
    </div>`;
}

function buildMeetHtml(t) {
  const prog = easeOutCubic(S.meet_start, S.meet_start + 0.60, t);
  const breathe = Math.sin((t - S.meet_start) * 2.1) * 0.004;
  const scale = (0.91 + 0.09 * prog + breathe).toFixed(4);
  return `
    <div class="v-card" style="transform:scale(${scale});border-color:#7DD3FC;">
      <div class="v-hero-mark">${HERO_SVG}</div>
      <div class="v-hero-word">UNTANGLE</div>
      <div class="v-hero-sub">Ghost-Net Lead Mapping &amp; Recovery Planner</div>
      <div class="v-kicker amber" style="margin-top:22px;margin-bottom:0;">EARLY PROTOTYPE &nbsp;·&nbsp; 36-HOUR BUILD STARTS AT GOA BUILDATHON ’27</div>
    </div>`;
}

function tileStyle(onProg) {
  const op = (0.34 + 0.66 * onProg).toFixed(3);
  const ty = ((1 - onProg) * 7).toFixed(2);
  const active = onProg > 0.5;
  const bc = active ? "#0284C7" : "#E2E8F0";
  const bg = active ? "#FFFFFF" : "#F8FAFC";
  const sh = active ? `0 10px 24px rgba(2,132,199,${(0.16 * onProg).toFixed(3)})` : "none";
  return `style="opacity:${op};transform:translateY(${ty}px);border-color:${bc};background:${bg};box-shadow:${sh};"`;
}

function buildOutroHtml(t) {
  if (t < S.roadmap_start) {
    const p = easeOutCubic(S.outro_start, S.outro_start + 0.55, t);
    const ty = ((1 - p) * 16).toFixed(2);
    return `
      <div class="v-card" style="transform:translateY(${ty}px);">
        <div class="v-kicker">THIS IS JUST THE START</div>
        <div class="v-big-stat" style="font-size:50px;">36-Hour Sprint: <span>Build the Core</span></div>
        <div class="v-lead">Fresh production codebase engineered offline at Goa Buildathon ’27</div>
        <div class="v-core-strip">
          <span class="v-core-pill">Live Ocean &amp; Tide Feeds</span>
          <span class="v-core-pill">Jetty-Aware Dispatch</span>
          <span class="v-core-pill">5-Day Reverse Drift</span>
          <span class="v-core-pill">CSV &amp; CSR Recovery Log</span>
        </div>
        <div class="v-source">Early feasibility slice shown here · Real build begins in 36 hours</div>
      </div>`;
  }
  if (t < S.closing_start) {
    const k1 = easeOutCubic(S.tile1, S.tile1 + 0.42, t);
    const k2 = easeOutCubic(S.tile2, S.tile2 + 0.42, t);
    const k3 = easeOutCubic(S.tile3, S.tile3 + 0.42, t);
    const k4 = easeOutCubic(S.tile4, S.tile4 + 0.42, t);
    const icoCss = (k) => k > 0.5 ? `style="background:#0284C7;color:#FFFFFF;"` : "";
    return `
      <div class="v-card" style="width:940px;">
        <div class="v-kicker">AFTER THE SPRINT &nbsp;·&nbsp; FULL GOA VISION</div>
        <div class="v-big-stat" style="font-size:44px;">Scaling Untangle <span>Across Goa</span></div>
        <div class="v-road-grid">
          <div class="v-road-tile" ${tileStyle(k1)}>
            <div class="v-road-ico" ${icoCss(k1)}>${ICO_WA}</div>
            <div class="v-road-t">WhatsApp Bots</div>
            <div class="v-road-d">Voice &amp; photo loss reports from fishermen at sea</div>
          </div>
          <div class="v-road-tile" ${tileStyle(k2)}>
            <div class="v-road-ico" ${icoCss(k2)}>${ICO_RADAR}</div>
            <div class="v-road-t">Sentinel-1 Radar</div>
            <div class="v-road-d">SAR satellite tracking for monsoon-season slicks</div>
          </div>
          <div class="v-road-tile" ${tileStyle(k3)}>
            <div class="v-road-ico" ${icoCss(k3)}>${ICO_QR}</div>
            <div class="v-road-t">QR Net Tags</div>
            <div class="v-road-d">Dealer-linked traceability via Goa’s 50% subsidy</div>
          </div>
          <div class="v-road-tile" ${tileStyle(k4)}>
            <div class="v-road-ico" ${icoCss(k4)}>${ICO_RECYCLE}</div>
            <div class="v-road-t">Recycling Hubs</div>
            <div class="v-road-d">SHG wash &amp; sort → PA6 nylon circular resale</div>
          </div>
        </div>
        <div class="v-source">Pilot corridor: Goa + Malvan (Konkan) · Designed to scale along India’s coastline</div>
      </div>`;
  }
  const p = easeOutCubic(S.closing_start, S.closing_start + 0.55, t);
  const scale = (0.93 + 0.07 * p).toFixed(4);
  return `
    <div class="v-card" style="transform:scale(${scale});border-color:#7DD3FC;">
      <div class="v-hero-mark">${HERO_SVG}</div>
      <div class="v-hero-word">UNTANGLE</div>
      <div class="v-lead" style="margin-top:14px;font-weight:600;color:#0369A1;">See you at Goa Buildathon ’27</div>
      <div class="v-source">Early Prototype · Live Open-Meteo · IOC Mormugao Tide (GLOSS 281) · OBIS Goa · OSM Coastline</div>
    </div>`;
}

// Fast-forward state when Part B starts mid-video (so Cutbona stays selected cleanly!)
if (part === "B") {
  await evalJS(`(() => {
    const s = document.getElementById('selJetty');
    s.value = 'Cutbona';
    s.dispatchEvent(new Event('change', { bubbles: true }));
    document.getElementById('toast').classList.remove('show');
  })()`);
}

const fired = new Set();
const once = async (key, fn) => {
  if (!fired.has(key)) {
    fired.add(key);
    await fn();
  }
};

// High-quality JPEG q=93 -> 3.6x faster than PNG, crisp 1920x1080 text, piped straight to H.264 crf 16!
const ff = spawn(
  "ffmpeg",
  [
    "-y", "-v", "error",
    "-f", "image2pipe", "-vcodec", "mjpeg", "-r", String(FPS), "-i", "-",
    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
    "-movflags", "+faststart",
    OUT_MP4,
  ],
  { stdio: ["pipe", "inherit", "inherit"] }
);

const count = endFrame - startFrame;
console.log(`[${part}] Capturing frames ${startFrame}..${endFrame - 1} (${count} @ TRUE ${FPS} fps, JPEG q=93)...`);
const t0Wall = Date.now();
let lastStaticKey = null;
let lastBuf = null;
let lastDelayIdx = -1;
let capturedCount = 0;

for (let f = startFrame; f < endFrame; f++) {
  const t = f / FPS;
  let ov = null;
  let ovKey = "";
  let ovOpacity = 1;
  let showBadge = false;
  let badgeOpacity = 1;
  let spot = null;
  let railScroll = undefined;
  let allowReuseKey = null;

  if (t < S.meet_start) {
    ov = buildHookHtml(t);
    const barSettled = t >= 7.25 && t <= S.meet_start - 0.30;
    ovKey = `hook_${f}`;
    if (barSettled) { ovKey = "hook_steady"; allowReuseKey = "hook_steady"; }
    ovOpacity = t < 0.30 ? smoothstep(0, 0.30, t)
      : t > S.meet_start - 0.28 ? 1 - smoothstep(S.meet_start - 0.28, S.meet_start, t) : 1;
  } else if (t < S.proto_start) {
    ov = buildMeetHtml(t);
    ovKey = `meet_${f}`;
    ovOpacity = t < S.meet_start + 0.16 ? smoothstep(S.meet_start, S.meet_start + 0.16, t)
      : t > S.proto_start - 0.32 ? 1 - smoothstep(S.proto_start - 0.32, S.proto_start, t) : 1;
  } else if (t < S.dispatch_start) {
    // Smooth live ocean drift (continuous phase @ 30 fps!)
    showBadge = true;
    badgeOpacity = smoothstep(S.proto_start, S.proto_start + 0.35, t);
    const demoT = 5.0 + ((t - S.proto_start) / (S.dispatch_start - S.proto_start)) * 9.3;
    await evalJS(`window.__setDemoTime(${demoT.toFixed(4)});`);
    if (t >= S.wildlife_on) {
      await once("obis_on", () => evalJS(`(() => { const b=document.querySelector('[data-layer="obis"]'); if(b && !b.classList.contains('on')) b.click(); })()`));
      if (t < S.wildlife_on + 2.4) spot = '[data-layer="obis"]';
    }
    if (t >= S.wildlife_off) {
      await once("obis_off", () => evalJS(`(() => { const b=document.querySelector('[data-layer="obis"]'); if(b && b.classList.contains('on')) b.click(); })()`));
    }
    railScroll = 0;
  } else if (t < S.trace_start) {
    // Cutbona Dispatch + WhatsApp Toast cleanly placed in open top-map zone!
    showBadge = true;
    const demoT = 8.0 + ((t - S.dispatch_start) / (S.trace_start - S.dispatch_start)) * 5.8;
    await evalJS(`window.__setDemoTime(${demoT.toFixed(4)});`);
    if (t >= S.cutbona_switch) {
      await once("cutbona", () => evalJS(`(() => {
        const s = document.getElementById('selJetty');
        s.value = 'Cutbona';
        s.dispatchEvent(new Event('change', { bubbles: true }));
      })()`));
      if (t < S.cutbona_switch + 2.6) spot = '#selJetty';
    }
    if (t >= S.wa_toast) {
      await once("wa_click", () => evalJS(`document.getElementById('btnWhatsApp').click();`));
      spot = '#btnWhatsApp';
    }
    if (t >= S.wa_hide) {
      await once("wa_hide", () => evalJS(`document.getElementById('toast').classList.remove('show');`));
    }
    railScroll = 0;
  } else if (t < S.delay_start) {
    // Silky 30 fps 5-day ocean-only rewind cone!
    showBadge = true;
    await once("toast_clear_trace", () => evalJS(`document.getElementById('toast').classList.remove('show');`));
    const prog = easeInOutQuad(S.trace_start, S.trace_complete - 0.6, t);
    const demoT = 14.6 + prog * 9.78;
    await evalJS(`window.__setDemoTime(${demoT.toFixed(4)});`);
    railScroll = 0;
  } else if (t < S.report_open) {
    // Smooth eased scroll to Delay-Cost Clock + steady stepped scrub 24h -> 30d (never 60d!)
    showBadge = true;
    const frac = clamp01((t - (S.delay_start + 0.7)) / 7.8);
    const targetIdx = Math.min(6, 1 + Math.floor(frac * 5.999));
    const scrollProg = easeOutCubic(S.delay_start, S.delay_start + 0.75, t);
    if (targetIdx !== lastDelayIdx || scrollProg < 1.0) {
      lastDelayIdx = targetIdx;
      const demoT = 24.5 + ((targetIdx + 0.5) / 8) * 9.0;
      await evalJS(`window.__setDemoTime(${demoT.toFixed(4)});`);
      railScroll = { target: "delay", prog: scrollProg };
    } else {
      // Hold crisp card smoothly while particles keep subtle motion via phase? Keep steady at 30fps!
      const demoT = 24.5 + ((targetIdx + 0.5) / 8) * 9.0;
      await evalJS(`window.__setDemoTime(${demoT.toFixed(4)});`);
      railScroll = { target: "delay", prog: 1.0 };
    }
    spot = '#delaySlider';
  } else if (t < S.log_open) {
    showBadge = true;
    await once("open_report", () => evalJS(`(() => {
      window.__setDemoTime(10.0);
      window.__openReportForCapture(true);
      document.getElementById('repPlace').value = '15.35,73.72';
      document.getElementById('repStatus').value = 'Lost mine';
      document.getElementById('repType').value = 'Gillnet (PA6 Nylon)';
      document.getElementById('repKg').value = '80';
      document.getElementById('repNote').value = 'Blue floats spotted SW of Grande Island';
      document.getElementById('repAnon').checked = true;
    })()`));
    if (t < S.report_submit) {
      allowReuseKey = "report_open_steady";
    }
    if (t >= S.report_submit) {
      await once("submit_report", () => evalJS(`(() => {
        document.getElementById('reportForm').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        window.__openReportForCapture(false);
      })()`));
    }
    if (t >= S.log_open - 0.45) {
      await once("recover_one", () => evalJS(`document.getElementById('btnRecover').click();`));
    }
    railScroll = 0;
  } else if (t < S.data_open) {
    showBadge = true;
    await once("tab_log", () => evalJS(`(() => {
      window.__openReportForCapture(false);
      window.__switchRailTabForCapture('log');
      document.getElementById('toast').classList.remove('show');
    })()`));
    const sp = t >= S.log_open + 2.6 && t < S.data_open - 0.15;
    if (sp) spot = '#btnExportCsv';
    allowReuseKey = sp ? "log_spot" : "log_plain";
    railScroll = 0;
  } else if (t < S.outro_start) {
    showBadge = true;
    await once("tab_data", () => evalJS(`(() => {
      window.__switchRailTabForCapture('data');
      document.getElementById('toast').classList.remove('show');
    })()`));
    allowReuseKey = "data_steady";
    railScroll = 0;
  } else {
    ov = buildOutroHtml(t);
    const inCore = t >= S.outro_start + 0.60 && t < S.roadmap_start - 0.10;
    const inRoadHold = t >= S.tile4 + 0.45 && t < S.closing_start - 0.05;
    const inCloseHold = t >= S.closing_start + 0.60 && t <= TOTAL - 0.05;
    ovKey = inCore ? "out_core" : inRoadHold ? "out_road_done" : inCloseHold ? "out_close" : `out_${f}`;
    if (inCore || inRoadHold || inCloseHold) allowReuseKey = ovKey;
    ovOpacity = t < S.outro_start + 0.35 ? smoothstep(S.outro_start, S.outro_start + 0.35, t) : 1;
  }

  let buf;
  if (allowReuseKey && allowReuseKey === lastStaticKey && lastBuf) {
    buf = lastBuf;
  } else {
    await evalJS(`window.__renderFrameState(${JSON.stringify({ overlay: ov, ovKey, ovOpacity, showBadge, badgeOpacity, spot, railScroll })});`);
    const { data } = await send("Page.captureScreenshot", { format: "jpeg", quality: 93 });
    buf = Buffer.from(data, "base64");
    capturedCount++;
    lastStaticKey = allowReuseKey;
    lastBuf = allowReuseKey ? buf : null;
  }
  if (!ff.stdin.write(buf)) {
    await new Promise((r) => ff.stdin.once("drain", r));
  }

  if ((f - startFrame) % 180 === 0 || f === endFrame - 1) {
    const el = ((Date.now() - t0Wall) / 1000).toFixed(1);
    console.log(`[${part}] frame ${f + 1}/${totalFrames} (t=${t.toFixed(2)}s, ${capturedCount} fresh, ${el}s)`);
  }
}

ff.stdin.end();
await new Promise((res, rej) => ff.on("close", (code) => (code === 0 ? res() : rej(new Error(`ffmpeg exited ${code}`)))));
console.log(`[${part}] Done: ${OUT_MP4} (${(fs.statSync(OUT_MP4).size / 1048576).toFixed(2)} MB) | JS errors: ${errors.length}`);
ws.close();
chrome.kill();
