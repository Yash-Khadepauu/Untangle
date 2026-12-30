import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_DIR = path.resolve(__dirname, "..");
const OUT_DIR = path.join(APP_DIR, "_verify");
fs.mkdirSync(OUT_DIR, { recursive: true });
const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const MIME = { ".html":"text/html; charset=utf-8", ".json":"application/json; charset=utf-8", ".geojson":"application/json; charset=utf-8", ".js":"text/javascript", ".css":"text/css" };

const server = http.createServer((req, res) => {
  const p = path.join(APP_DIR, req.url === "/" ? "index.html" : req.url.split("?")[0]);
  if (!fs.existsSync(p)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "Content-Type": MIME[path.extname(p)] || "application/octet-stream" });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, "127.0.0.1", r));
const port = server.address().port;
const cdpPort = 9455;
const chrome = spawn(CHROME, ["--headless=new","--no-sandbox","--disable-gpu-sandbox",`--remote-debugging-port=${cdpPort}`,"--window-size=1280,720","about:blank"], { stdio: "ignore" });

const wait = ms => new Promise(r => setTimeout(r, ms));
let targets;
for (let i = 0; i < 40; i++) {
  try { targets = await (await fetch(`http://127.0.0.1:${cdpPort}/json/list`)).json(); break; } catch { await wait(200); }
}
const ws = new WebSocket((targets.find(t => t.type === "page") || targets[0]).webSocketDebuggerUrl);
await new Promise(r => ws.addEventListener("open", r, { once: true }));
let id = 0; const pending = new Map(); const errors = [];
ws.addEventListener("message", ev => {
  const m = JSON.parse(ev.data.toString());
  if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.rej(m.error) : p.res(m.result); }
  if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails?.text || "exception");
});
const send = (method, params={}) => new Promise((res, rej) => { const k=++id; pending.set(k,{res,rej}); ws.send(JSON.stringify({id:k,method,params})); });

await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: `http://127.0.0.1:${port}/` });
for (let i = 0; i < 40; i++) {
  const r = await send("Runtime.evaluate", { expression: "window.__JAAL_READY__ === true", returnByValue: true });
  if (r.result?.value) break; await wait(200);
}
await wait(400);

const snap = async (name, js) => {
  if (js) { await send("Runtime.evaluate", { expression: js }); await wait(260); }
  const { data } = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(OUT_DIR, name), Buffer.from(data, "base64"));
  console.log("Saved", name);
};

await snap("ui_01_dark_dispatch.png", "window.__setThemeForCapture('dark'); window.__switchRailTabForCapture('dispatch');");
await snap("ui_02_light_daylight.png", "window.__setThemeForCapture('light');");
await snap("ui_03_trace_back.png", "window.__setThemeForCapture('dark'); window.__setDemoTime(23.0); document.getElementById('storyBar').classList.remove('show');");
await snap("ui_04_delay_14d.png", "window.__setDemoTime(30.4); document.getElementById('storyBar').classList.remove('show');");
await snap("ui_05_data_tab.png", "window.__setDemoTime(10.0); document.getElementById('storyBar').classList.remove('show'); window.__switchRailTabForCapture('data');");
await snap("ui_06_report_modal.png", "window.__switchRailTabForCapture('dispatch'); window.__openReportForCapture(true);");

console.log("JS errors:", errors.length, errors);
ws.close(); chrome.kill(); server.close();
