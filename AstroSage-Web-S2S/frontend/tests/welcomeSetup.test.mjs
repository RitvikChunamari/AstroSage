import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import esbuild from 'esbuild';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const FRONTEND_DIR = path.resolve(__dirname, '..');
const SRC_DIR = path.join(FRONTEND_DIR, 'src');

async function loadComponent(relPath) {
  const cacheDir = path.join(FRONTEND_DIR, 'node_modules', '.cache');
  fs.mkdirSync(cacheDir, { recursive: true });
  const outfile = path.join(cacheDir, `${relPath.replace(/[^a-z0-9]/gi, '-')}-${process.pid}-${Date.now()}.mjs`);
  await esbuild.build({
    entryPoints: [path.join(SRC_DIR, relPath)],
    outfile,
    bundle: true,
    format: 'esm',
    platform: 'node',
    jsx: 'automatic',
    packages: 'external',
    logLevel: 'silent',
  });
  try {
    return (await import(`${pathToFileURL(outfile).href}?t=${Date.now()}`)).default;
  } finally {
    try { fs.unlinkSync(outfile); } catch {}
  }
}

test('WelcomeSetupScreen renders explorer name field, Experienced Astrophysicist and previous voices without Sagan/Tyson', async () => {
  const WelcomeSetupScreen = await loadComponent('components/WelcomeSetupScreen.jsx');
  const html = renderToStaticMarkup(
    React.createElement(WelcomeSetupScreen, {
      initialName: 'Ritvik',
      initialCharacter: 'experienced_astrophysicist',
      night: true,
      onToggleTheme: () => {},
      onComplete: () => {},
    })
  );

  assert.match(html, /Experienced Astrophysicist/);
  assert.match(html, /Cosmic Expert/);
  assert.match(html, /Thoughtful Documentary Narrator/);
  assert.match(html, /Energetic Science Communicator/);
  assert.match(html, /Hi, I am AstroSage\./);
  assert.match(html, /AstroSage Live/);
  assert.match(html, /AstroSage Classic/);
  assert.doesNotMatch(html, /VoiceDesign|24 kHz|32 kHz|Kokoro|Neural/i);
  assert.doesNotMatch(html, /Carl Sagan/);
  assert.doesNotMatch(html, /Neil deGrasse Tyson/);
  assert.match(html, /value="Ritvik"/);
  assert.match(html, /Enter Planetarium/);
  assert.match(html, /data-testid="setup-voice-experienced_astrophysicist"/);
  assert.match(html, /data-testid="setup-voice-cosmic_expert"/);
  assert.match(html, /data-testid="setup-voice-astrosage"/);
  assert.match(html, /data-testid="setup-voice-astrosage_classic"/);
});

test('AcousticDock exposes Experienced Astrophysicist, Cosmic Expert, and previous voices inside clean disclosure popover', async () => {
  const AcousticDock = await loadComponent('components/AcousticDock.jsx');
  const dockHtml = renderToStaticMarkup(
    React.createElement(AcousticDock, {
      voiceMode: 'automatic',
      onVoiceMode: () => {},
      isActive: false,
      appState: 'LISTENING',
      onToggle: () => {},
      onInterrupt: () => {},
      textInput: '',
      setTextInput: () => {},
      onSendText: () => {},
      connected: true,
      voiceCharacter: 'cosmic_expert',
      onSelectVoiceCharacter: () => {},
    })
  );
  assert.match(dockHtml, /data-testid="voice-audio-options-btn"/);
  assert.match(dockHtml, /data-testid="voice-character-select"/);
  assert.match(dockHtml, /Voice · Cosmic Expert/);
  assert.match(dockHtml, /Experienced Astrophysicist/);
  assert.match(dockHtml, /Cosmic Expert/);
  assert.match(dockHtml, /AstroSage Live/);
  assert.match(dockHtml, /AstroSage Classic/);
  assert.doesNotMatch(dockHtml, /Carl Sagan/);
  assert.doesNotMatch(dockHtml, /Neil deGrasse Tyson/);
});
