// node cdp.mjs <url> <seconds> <shot.png> [actions.json]  - drive headless Chrome via CDP, print console, take screenshots
import { spawn } from 'node:child_process';
import fs from 'node:fs';
const [url, secs, shot, actFile] = process.argv.slice(2);
const port = 9333;
const chrome = spawn('google-chrome', ['--headless=new', '--no-sandbox', '--remote-debugging-port=' + port, '--window-size=1600,900',
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required', '--user-data-dir=/tmp/np-chrome', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let ws, id = 0; const pend = new Map();
for (let i = 0; i < 50; i++) { try { const j = await (await fetch('http://127.0.0.1:' + port + '/json')).json(); const p = j.find(t => t.type === 'page'); if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); break; } } catch {} await sleep(200); }
await new Promise(r => ws.onopen = r);
const t0 = Date.now();
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); }
  if (d.method === 'Runtime.consoleAPICalled') console.log('[' + ((Date.now() - t0) / 1000).toFixed(1) + 's] ' + d.params.args.map(a => a.value ?? a.description ?? '').join(' ').slice(0, 4000));
  if (d.method === 'Runtime.exceptionThrown') console.log('[exc] ' + JSON.stringify(d.params.exceptionDetails).slice(0, 800)); };
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
await send('Runtime.enable'); await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url });
const shotAt = async (f) => { const r = await send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(f, Buffer.from(r.result.data, 'base64')); console.log('[shot] ' + f); };
const acts = actFile ? JSON.parse(fs.readFileSync(actFile)) : [];
const end = Date.now() + secs * 1000;
for (const a of acts) {
  if (a.wait) await sleep(a.wait * 1000);
  if (a.click) { const [x, y] = a.click; for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) { await send('Input.dispatchMouseEvent', { type, x, y, button: a.button || 'left', buttons: type === 'mousePressed' ? 1 : 0, clickCount: 1 }); await sleep(60); } }
  if (a.move) await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: a.move[0], y: a.move[1] });
  if (a.key) { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: a.key, code: a.code || a.key, windowsVirtualKeyCode: a.vk || 0 }); await sleep(50); await send('Input.dispatchKeyEvent', { type: 'keyUp', key: a.key, code: a.code || a.key, windowsVirtualKeyCode: a.vk || 0 }); }
  if (a.eval) { const r = await send('Runtime.evaluate', { expression: a.eval, returnByValue: true }); console.log('[eval] ' + JSON.stringify(r.result?.result?.value)); }
  if (a.shot) await shotAt(a.shot);
}
while (Date.now() < end) await sleep(500);
if (shot) await shotAt(shot);
const st = await send('Runtime.evaluate', { expression: 'JSON.stringify({ready: !!window.npReady, err: window.npError || null, status: document.getElementById("status")?.textContent})', returnByValue: true });
console.log('[state] ' + st.result?.result?.value);
chrome.kill('SIGKILL'); process.exit(0);
