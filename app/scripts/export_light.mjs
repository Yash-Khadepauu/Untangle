import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.resolve(__dirname, "..", "..", "docs", "screenshots", "light");
fs.mkdirSync(OUT_DIR, { recursive: true });

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const URL = "http://127.0.0.1:8080/";
const cdpPort = 9612;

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

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let targets;
for (let i = 0; i < 40; i++) {
  try {
    targets = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json();
    break;
  } catch {
    await wait(200);
  }
}

const ws = new WebSocket((targets.find((t) => t.type === "page") || targets[0]).webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r, { once: true }));

let id = 0;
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
    const k = ++id;
    pending.set(k, { res, rej });
    ws.send(JSON.stringify({ id: k, method, params }));
  });

await send("Page.enable");
await send("Runtime.enable");
// Crisp 2x Retina export (2560x1440 PNGs — razor sharp for PPT/PDF!)
await send("Emulation.setDeviceMetricsOverride", {
  width: 1280,
  height: 720,
  deviceScaleFactor: 2,
  mobile: false,
});

await send("Page.navigate", { url: URL });
for (let i = 0; i < 50; i++) {
  const r = await send("Runtime.evaluate", { expression: "window.__JAAL_READY__ === true", returnByValue: true });
  if (r.result?.value) break;
  await wait(200);
}
await wait(600);

const evalJS = async (js) => {
  await send("Runtime.evaluate", { expression: js });
  await wait(380);
};
const snap = async (filename) => {
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  const out = path.join(OUT_DIR, filename);
  fs.writeFileSync(out, Buffer.from(data, "base64"));
  const kb = (fs.statSync(out).size / 1024).toFixed(1);
  console.log(`Saved ${filename} (${kb} KB)`);
};

// Always force clean Light Mode + clear toast + reset local state
await evalJS(`
  localStorage.clear();
  window.__setThemeForCapture('light');
  window.__setDemoTime(10.0);
  document.getElementById('storyBar').classList.remove('show');
  document.getElementById('toast').classList.remove('show');
  window.__switchRailTabForCapture('dispatch');
`);
await snap("01_find_nets_today.png");

// 02: Trace Back 5 Days (Velsao–Mobor ocean-only cone)
await evalJS(`
  window.__setDemoTime(23.5);
  document.getElementById('storyBar').classList.remove('show');
`);
await snap("02_trace_back_5_days.png");

// 03: Delay Impact (14d — Diver Needed)
await evalJS(`
  window.__setDemoTime(30.6);
  document.getElementById('storyBar').classList.remove('show');
`);
await snap("03_delay_impact_14d.png");

// 04: Rerouted after marking Target #1 Empty
await evalJS(`
  window.__setDemoTime(39.0);
  document.getElementById('storyBar').classList.remove('show');
`);
await snap("04_rerouted_empty_skip.png");

// 05: Wildlife (OBIS) layer toggled ON
await evalJS(`
  window.__setDemoTime(10.0);
  document.getElementById('storyBar').classList.remove('show');
  document.querySelector('[data-layer="obis"]').click();
`);
await snap("05_wildlife_obis_layer.png");

// 06: Report Lost Net Modal (turn wildlife back off)
await evalJS(`
  document.querySelector('[data-layer="obis"]').click();
  window.__openReportForCapture(true);
`);
await snap("06_report_lost_net_modal.png");

// 07: Populated Recovery Log & CSR Summary Tab (real UI action!)
await evalJS(`
  window.__openReportForCapture(false);
  document.getElementById('btnRecover').click();
  document.getElementById('toast').classList.remove('show');
  document.getElementById('btnOpenReport').click();
  document.getElementById('repPlace').value = '15.35,73.72';
  document.getElementById('repStatus').value = 'Lost mine';
  document.getElementById('repType').value = 'Gillnet (PA6 Nylon)';
  document.getElementById('repKg').value = '80';
  document.getElementById('reportForm').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
  document.getElementById('toast').classList.remove('show');
  window.__switchRailTabForCapture('log');
`);
await snap("07_recovery_log_csv.png");

// 08: Data & IOC Tide Validation Tab
await evalJS(`
  window.__switchRailTabForCapture('data');
`);
await snap("08_data_tide_validation.png");

console.log("JS errors:", errors.length, errors);
ws.close();
chrome.kill();
