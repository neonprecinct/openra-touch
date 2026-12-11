import { dotnet } from './_framework/dotnet.js';

const status = document.getElementById('status');
const canvas = document.getElementById('canvas');
const setStatus = (t) => { status.textContent = t; status.style.display = t ? 'block' : 'none'; };

function fit() {
  canvas.width = Math.floor(window.innerWidth);
  canvas.height = Math.floor(window.innerHeight);
}
fit();

async function loadData(FS) {
  setStatus('Downloading game data…');
  const [idx, blob] = await Promise.all([
    fetch('data/np-data.json').then(r => r.json()),
    fetch('data/np-data.bin').then(r => r.arrayBuffer())
  ]);
  const bytes = new Uint8Array(blob);
  for (const [path, off, len] of idx) {
    const full = '/openra/' + path;
    FS.mkdirTree(full.substring(0, full.lastIndexOf('/')));
    FS.writeFile(full, bytes.subarray(off, off + len));
  }
  FS.mkdirTree('/support');
}

async function mountSupport(FS) {
  // Persist settings, profiles and replays in IndexedDB.
  try {
    FS.mount(FS.filesystems.IDBFS, {}, '/support');
    await new Promise(r => FS.syncfs(true, () => r()));
    setInterval(() => FS.syncfs(false, () => {}), 5000);
    window.addEventListener('beforeunload', () => FS.syncfs(false, () => {}));
  } catch (e) { console.warn('IDBFS unavailable, settings will not persist', e); }
}

try {
  const runtime = await dotnet.withModuleConfig({ canvas }).create();
  globalThis.npRuntime = runtime;
  const FS = runtime.Module.FS;
  await loadData(FS);
  await mountSupport(FS);
  setStatus('Starting engine…');
  await new Promise(r => setTimeout(r, 30));
  await runtime.runMain();
  const exports = await runtime.getAssemblyExports('OpenRA.Web.dll');
  const frame = exports.OpenRA.Web.Program.Frame;
  setStatus('');
  window.npReady = true;
  const tick = () => {
    let alive = true;
    try { alive = frame(); } catch (e) { console.error(e); setStatus('Engine error: ' + e); window.npError = String(e); return; }
    if (alive) requestAnimationFrame(tick); else setStatus('Game exited. Reload the page to play again.');
  };
  requestAnimationFrame(tick);
  canvas.focus();
} catch (e) {
  console.error(e);
  setStatus('Failed to start: ' + e);
  window.npError = String(e);
}
