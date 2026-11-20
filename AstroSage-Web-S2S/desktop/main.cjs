const { app, BrowserWindow, Menu, dialog, shell, session, systemPreferences } = require('electron');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const isWin = process.platform === 'win32';
const runtime = app.isPackaged ? path.join(process.resourcesPath, 'runtime') : path.join(__dirname, 'runtime');
let window, origin, log, closing = false, quitting = false;
const children = new Set();
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const port = () => new Promise((resolve, reject) => {
  const server = net.createServer();
  server.once('error', reject);
  server.listen(0, '127.0.0.1', () => { const value = server.address().port; server.close(() => resolve(value)); });
});
function launch(executable, args, env, cwd) {
  const child = spawn(executable, args, { env: { ...process.env, ...env }, cwd, detached: !isWin, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
  children.add(child);
  child.stdout.on('data', data => log.write(data));
  child.stderr.on('data', data => log.write(data));
  child.on('error', error => { child.failure = error; log.write(`${error}\n`); });
  child.on('exit', (code, signal) => { children.delete(child); log.write(`Service exited (${code ?? signal})\n`); });
  return child;
}
function killChild(child, force = false) {
  if (!child || !child.pid) return;
  if (isWin) {
    try { spawn('taskkill', ['/pid', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' }); } catch {}
  } else {
    try { process.kill(-child.pid, force ? 'SIGKILL' : 'SIGTERM'); } catch {
      try { child.kill(force ? 'SIGKILL' : 'SIGTERM'); } catch {}
    }
  }
}
async function ready(url, child, timeout = 120000) {
  const start = Date.now();
  while (Date.now() - start < timeout && !closing) {
    if (child?.failure || child?.exitCode != null || child?.signalCode != null) throw child.failure || new Error('A local service stopped while starting.');
    try { const response = await fetch(url, { signal: AbortSignal.timeout(1500) }); if (response.ok) return; } catch {}
    await sleep(300);
  }
  throw new Error('The local models took too long to start. Quit and try again.');
}
async function status(text) {
  if (!window?.isDestroyed()) await window.webContents.executeJavaScript(`document.getElementById('status').textContent=${JSON.stringify(text)}`).catch(() => {});
}
async function start() {
  const logs = path.join(app.getPath('userData'), 'logs'); fs.mkdirSync(logs, { recursive: true });
  const logfile = path.join(logs, 'astrosage.log');
  if (fs.existsSync(logfile) && fs.statSync(logfile).size > 5 * 1024 * 1024) fs.renameSync(logfile, logfile + '.previous');
  log = fs.createWriteStream(logfile, { flags: 'a' });
  log.write(`\nAstroSage launch ${new Date().toISOString()} (${process.platform})\n`);
  window = new BrowserWindow({ width: 1440, height: 960, minWidth: 850, minHeight: 650, backgroundColor: '#101417', title: 'AstroSage',
    webPreferences: { nodeIntegration: false, contextIsolation: true, sandbox: true, autoplayPolicy: 'no-user-gesture-required', backgroundThrottling: false } });
  window.webContents.on('render-process-gone', (event, detailed) => {
    log?.write(`[Compositor Alert] Render process gone: ${detailed?.reason}\n`);
    if (detailed?.reason !== 'clean-exit' && !closing) {
      window.reload();
    }
  });
  window.webContents.setWindowOpenHandler(({ url }) => { if (/^https:\/\//.test(url)) shell.openExternal(url); return { action: 'deny' }; });
  window.webContents.on('will-navigate', (event, url) => { if (url !== origin && !url.startsWith(`${origin}/`)) event.preventDefault(); });
  session.defaultSession.setPermissionCheckHandler((contents, permission, requestingOrigin, details) =>
    contents === window?.webContents && permission === 'media' && requestingOrigin === origin && details.mediaType === 'audio');
  session.defaultSession.setPermissionRequestHandler(async (contents, permission, callback, details) => {
    let trusted = false;
    try { trusted = new URL(details.requestingUrl).origin === origin; } catch {}
    if (contents !== window?.webContents || permission !== 'media' || !trusted || details.mediaTypes?.some(type => type !== 'audio')) return callback(false);
    if (isWin) {
      callback(true);
    } else {
      callback(await systemPreferences.askForMediaAccess('microphone'));
    }
  });
  await window.loadFile(path.join(__dirname, 'startup.html'));
  try {
    const python = path.join(runtime, 'python');
    const backend = path.join(runtime, 'backend');
    const userData = app.getPath('userData');
    const cache = path.join(userData, 'cache'); fs.mkdirSync(cache, { recursive: true });
    const speechData = path.join(userData, 'espeak-ng-data');
    const espeakCandidate = isWin
      ? path.join(python, 'Lib', 'site-packages', 'espeakng_loader', 'espeak-ng-data')
      : path.join(python, 'lib', 'python3.14', 'site-packages', 'espeakng_loader', 'espeak-ng-data');
    if (!fs.existsSync(path.join(speechData, 'phontab')) && fs.existsSync(espeakCandidate)) {
      fs.cpSync(espeakCandidate, speechData, { recursive: true });
    }
    const ollamaPort = await port();
    const ollamaURL = `http://127.0.0.1:${ollamaPort}`;
    await status('Starting your local astronomy model…');
    const ollamaExec = isWin
      ? (fs.existsSync(path.join(runtime, 'ollama', 'ollama.exe')) ? path.join(runtime, 'ollama', 'ollama.exe') : (fs.existsSync(path.join(runtime, 'ollama.exe')) ? path.join(runtime, 'ollama.exe') : 'ollama'))
      : path.join(runtime, 'ollama', 'ollama');
    const ollamaEnv = {
      OLLAMA_HOST: `127.0.0.1:${ollamaPort}`, OLLAMA_MODELS: path.join(runtime, 'models'),
      OLLAMA_KEEP_ALIVE: '30m', OLLAMA_NO_CLOUD: '1', OLLAMA_NUM_PARALLEL: '1',
    };
    if (isWin && path.isAbsolute(ollamaExec)) {
      const ollamaDir = path.dirname(ollamaExec);
      const ollamaLibDir = path.join(ollamaDir, 'lib', 'ollama');
      const ollamaVulkanDir = path.join(ollamaLibDir, 'vulkan');
      ollamaEnv.PATH = [ollamaDir, ollamaLibDir, ollamaVulkanDir, process.env.PATH || ''].filter(Boolean).join(path.delimiter);
    }
    const ollama = launch(ollamaExec, ['serve'], ollamaEnv, userData);
    await ready(`${ollamaURL}/api/tags`, ollama);
    const backendPort = await port(); origin = `http://127.0.0.1:${backendPort}`;
    await status('Preparing speech and your planetarium…');
    const standaloneWinPython = isWin && fs.existsSync(path.join(python, 'python.exe'));
    const venvWinPython = path.join(python, 'venv', 'Scripts', 'python.exe');
    const scriptsWinPython = path.join(python, 'Scripts', 'python.exe');
    const pythonExec = isWin
      ? (standaloneWinPython ? path.join(python, 'python.exe') : (fs.existsSync(scriptsWinPython) ? scriptsWinPython : (fs.existsSync(venvWinPython) ? venvWinPython : 'python')))
      : path.join(python, 'bin', 'python3.14');
    const hasBundledPython = !isWin ? fs.existsSync(pythonExec) : (standaloneWinPython || fs.existsSync(scriptsWinPython) || fs.existsSync(venvWinPython));
    const hasPyvenvCfg = isWin && fs.existsSync(path.join(python, 'pyvenv.cfg'));
    const certFile = isWin
      ? path.join(python, 'Lib', 'site-packages', 'certifi', 'cacert.pem')
      : path.join(python, 'lib', 'python3.14', 'site-packages', 'certifi', 'cacert.pem');
    const engineEnv = {
      PYTHONPATH: backend, PYTHONDONTWRITEBYTECODE: '1', PYTHONUNBUFFERED: '1',
      PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8',
      ASTROSAGE_OLLAMA_URL: ollamaURL, ASTROSAGE_WHISPER_MODEL: path.join(runtime, 'whisper'),
      ASTROSAGE_PARAKEET_MODEL: path.join(runtime, 'parakeet_dysarthria'),
      ASTROSAGE_FRONTEND_DIR: path.join(runtime, 'frontend'), ASTROSAGE_DATA_DIR: cache,
      HF_HOME: path.join(cache, 'huggingface'), HF_HUB_OFFLINE: '1', TOKENIZERS_PARALLELISM: 'false',
    };
    if (fs.existsSync(path.join(speechData, 'phontab'))) engineEnv.ASTROSAGE_ESPEAK_DATA = speechData;
    if (hasBundledPython) {
      engineEnv.PYTHONNOUSERSITE = '1';
      if (!hasPyvenvCfg) engineEnv.PYTHONHOME = python;
      if (isWin) {
        engineEnv.PATH = [python, path.join(python, 'DLLs'), path.join(python, 'Scripts'), process.env.PATH || ''].filter(Boolean).join(path.delimiter);
      }
    }
    if (fs.existsSync(certFile)) engineEnv.SSL_CERT_FILE = certFile;

    const engine = launch(pythonExec, ['-s', '-m', 'uvicorn', 'server:app', '--host', '127.0.0.1', '--port', String(backendPort)], engineEnv, backend);
    await ready(`${origin}/healthz`, engine);
    if (!closing) {
      fs.writeFileSync(path.join(userData, 'running.json'), JSON.stringify({ origin, ollamaURL, pid: process.pid }));
      await window.loadURL(origin);
      engine.once('exit', () => { if (!closing) dialog.showMessageBox(window, { type: 'error', message: 'The local astronomy service stopped.', detail: 'Quit AstroSage and reopen it. The Help menu contains the service logs.', buttons: ['OK'] }); });
    }
  } catch (error) {
    log.write(`Startup error: ${error.stack}\n`);
    await status('AstroSage couldn’t start.');
    if (!closing) {
      const { response } = await dialog.showMessageBox(window, { type: 'error', message: 'AstroSage couldn’t start its local models.', detail: `${error.message}\nYou can open the logs for details, then quit and reopen the app.`, buttons: ['Open logs', 'Quit'] });
      if (response === 0) shell.openPath(logs); else app.quit();
    }
  }
}
async function stop() {
  closing = true;
  const active = [...children];
  for (const child of active) killChild(child, false);
  for (let i = 0; i < 40 && children.size; i++) await sleep(100);
  for (const child of children) killChild(child, true);
  try { fs.unlinkSync(path.join(app.getPath('userData'), 'running.json')); } catch {}
  log?.end();
}
app.commandLine.appendSwitch('disable-backgrounding-occluded-windows', 'true');
app.commandLine.appendSwitch('disable-renderer-backgrounding', 'true');

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => { window?.show(); window?.focus(); });
  app.whenReady().then(() => {
    app.setAboutPanelOptions({ applicationName: 'AstroSage', applicationVersion: '1.0.0', credits: 'Built with Llama. Local speech by Kokoro. Astronomy imagery: NASA / ESA / CSA. Open-source notices are included in the app bundle.' });
    const template = [
      ...(isWin ? [] : [{ label: 'AstroSage', submenu: [{ role: 'about' }, { type: 'separator' }, { role: 'hide' }, { role: 'hideOthers' }, { role: 'unhide' }, { type: 'separator' }, { role: 'quit' }] }]),
      { label: 'File', submenu: [isWin ? { role: 'quit' } : { role: 'close' }] },
      { role: 'editMenu' },
      { label: 'View', submenu: [{ role: 'reload' }, { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }, { role: 'togglefullscreen' }] },
      { role: 'windowMenu' },
      { label: 'Help', submenu: [
        ...(isWin ? [{ role: 'about' }, { type: 'separator' }] : []),
        { label: 'Open AstroSage logs', click: () => shell.openPath(path.join(app.getPath('userData'), 'logs')) }
      ]}
    ];
    Menu.setApplicationMenu(Menu.buildFromTemplate(template));
    start();
  });
  app.on('window-all-closed', () => app.quit());
  app.on('before-quit', event => { if (!quitting) { event.preventDefault(); quitting = true; stop().finally(() => app.quit()); } });
}
