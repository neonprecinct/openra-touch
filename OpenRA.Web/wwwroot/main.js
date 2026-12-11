import { dotnet } from './_framework/dotnet.js';

const status = document.getElementById('status');
const canvas = document.getElementById('canvas');
const setStatus = (t) => { status.textContent = t; status.style.display = t ? 'block' : 'none'; };

function fit() {
  canvas.width = Math.floor(window.innerWidth);
  canvas.height = Math.floor(window.innerHeight);
}
fit();

async function fetchRetry(url, kind) {
  let last;
  for (let i = 0; i < 4; i++) {
    try {
      const r = await fetch(url, { cache: 'no-store' });
      if (!r.ok) throw new Error(url + ': HTTP ' + r.status);
      return kind === 'json' ? await r.json() : await r.arrayBuffer();
    } catch (e) { last = e; console.warn('[web] fetch retry ' + url + ': ' + e); await new Promise(r => setTimeout(r, 500 * (i + 1))); }
  }
  throw last;
}

async function loadData(FS) {
  setStatus('Downloading game data…');
  const [idx, blob] = await Promise.all([
    fetchRetry('data/np-data.json', 'json'),
    fetchRetry('data/np-data.bin', 'bin')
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
    let syncing = false;
    setInterval(() => { if (syncing) return; syncing = true; FS.syncfs(false, () => { syncing = false; }); }, 5000);
    window.addEventListener('beforeunload', () => FS.syncfs(false, () => {}));
  } catch (e) { console.warn('IDBFS unavailable, settings will not persist', e); }
}

try {
  const sizeArg = Math.max(640, Math.floor(window.innerWidth)) + ',' + Math.max(480, Math.floor(window.innerHeight));
  const runtime = await dotnet.withModuleConfig({ canvas }).withApplicationArguments(sizeArg).create();
  globalThis.npRuntime = runtime;
  const FS = runtime.Module.FS;
  await loadData(FS);
  await mountSupport(FS);
  setStatus('Starting engine…');
  await new Promise(r => setTimeout(r, 30));
  await runtime.runMain();
  let exports = await runtime.getAssemblyExports('OpenRA.Web.dll');
  if (!exports?.OpenRA) exports = await runtime.getAssemblyExports('OpenRA.Web');
  console.log('[web] exports: ' + JSON.stringify(Object.keys(exports || {})));
  const frame = exports.OpenRA.Web.Program.Frame;
  setStatus('');
  window.npReady = true;
  const tick = () => {
    let alive = true;
    const t0 = performance.now();
    try { alive = frame(); } catch (e) { console.error(e); setStatus('Engine error: ' + e); window.npError = String(e); return; }
    window.npFrames = (window.npFrames || 0) + 1;
    window.npFrameMs = (window.npFrameMs || 0) * 0.9 + (performance.now() - t0) * 0.1;
    if (alive) requestAnimationFrame(tick); else setStatus('Game exited. Reload the page to play again.');
  };
  requestAnimationFrame(tick);
  canvas.focus();
} catch (e) {
  console.error(e);
  setStatus('Failed to start: ' + e);
  window.npError = String(e);
}
