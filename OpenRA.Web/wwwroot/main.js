import { dotnet } from './_framework/dotnet.js';

const status = document.getElementById('status');
const canvas = document.getElementById('canvas');
const setStatus = (t) => { status.textContent = t; status.style.display = t ? 'block' : 'none'; };

function fit() {
  const dpr = 1;
  canvas.width = Math.floor(window.innerWidth * dpr);
  canvas.height = Math.floor(window.innerHeight * dpr);
}
fit();

try {
  const runtime = await dotnet
    .withModuleConfig({ canvas })
    .withConfig({ })
    .create();
  globalThis.npRuntime = runtime;
  setStatus('Starting engine…');
  await new Promise(r => setTimeout(r, 30));
  await runtime.runMain();
  const exports = await runtime.getAssemblyExports('OpenRA.Web.dll');
  const frame = exports.OpenRA.Web.Program.Frame;
  setStatus('');
  window.npReady = true;
  const tick = () => {
    let alive = true;
    try { alive = frame(); } catch (e) { console.error(e); setStatus('Engine error: ' + e); return; }
    if (alive) requestAnimationFrame(tick); else setStatus('Game exited. Reload the page to play again.');
  };
  requestAnimationFrame(tick);
  canvas.focus();
} catch (e) {
  console.error(e);
  setStatus('Failed to start: ' + e);
  window.npError = String(e);
}
