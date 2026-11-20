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
  const safeName = relPath.replace(/[^a-z0-9]/gi, '-');
  const outfile = path.join(cacheDir, `${safeName}-${process.pid}-${Date.now()}.mjs`);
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
    const mod = await import(`${pathToFileURL(outfile).href}?t=${Date.now()}`);
    return mod.default;
  } finally {
    try { fs.unlinkSync(outfile); } catch {}
  }
}

test('ObservatoryViewport renders hotspot pins, region chips, reticle, callout HUD, and zoom transform', async () => {
  const ObservatoryViewport = await loadComponent('components/ObservatoryViewport.jsx');
  const html = renderToStaticMarkup(
    React.createElement(ObservatoryViewport, {
      visual: {
        title: 'High Resolution Globe of Jupiter',
        target: 'Jupiter',
        agency: 'NASA / JPL',
        image_url: '/images/astronomy/jupiter.jpg',
        regions: [
          {
            id: 'great_red_spot',
            label: 'Great Red Spot Anticyclone',
            x: 67,
            y: 66,
            radius: 10,
            zoom: 2.0,
            position_hint: 'lower-right cloud belt',
            detail: 'Giant crimson anticyclone storm wider than Earth.',
          },
          {
            id: 'moon_shadow_transit',
            label: 'Moon Shadow Transit',
            x: 37,
            y: 67,
            radius: 8,
            zoom: 2.05,
            position_hint: 'lower-left dark dot',
            detail: 'Shadow of a Galilean moon gliding across clouds.',
          },
        ],
      },
      activeCallout: {
        region_id: 'great_red_spot',
        label: 'Great Red Spot Anticyclone',
        x: 67,
        y: 66,
        zoom: 2.0,
        position_hint: 'lower-right cloud belt',
        detail: 'Giant crimson anticyclone storm wider than Earth.',
      },
      connected: true,
      onExplore: () => {},
      onInspectRegion: () => {},
      onClearCallout: () => {},
    })
  );

  assert.match(html, /class="hotspot-pin is-active"/);
  assert.match(html, /class="observatory-reticle"/);
  assert.match(html, /class="callout-hud-card"/);
  assert.match(html, /class="reset-zoom-btn"/);
  assert.match(html, /Great Red Spot Anticyclone/);
  assert.match(html, /Moon Shadow Transit/);
  assert.match(html, /scale\(2\)\s*translate\(-17\.00%,\s*-16\.00%\)/);
});

test('ConversationBox renders clean dialogue without emotion mood tabs or extra badges', async () => {
  const ConversationBox = await loadComponent('components/ConversationBox.jsx');
  const html = renderToStaticMarkup(
    React.createElement(ConversationBox, {
      messages: [
        { role: 'user', text: 'Point out the Great Red Spot!' },
        {
          role: 'assistant',
          text: 'Look right there in the lower-right — that crimson vortex has raged for over 300 years!',
          emotion: { id: 'excited', label: 'Excited Discovery', badge: 'Excited' },
          callout: { region_id: 'great_red_spot', label: 'Great Red Spot Anticyclone' },
        },
      ],
      streamingText: '',
      isStreaming: false,
      appState: 'LISTENING',
      connected: true,
      onSendText: () => {},
      onClear: () => {},
      onUndo: () => {},
    })
  );

  assert.doesNotMatch(html, /docent-emotion-pill/);
  assert.doesNotMatch(html, /emotion-audition-bar/);
  assert.doesNotMatch(html, /Sad/);
  assert.doesNotMatch(html, /msg-mood-tag/);
  assert.doesNotMatch(html, /Inspect in frame:/);
  assert.match(html, /Ask AstroSage/);
  assert.match(html, /Point out the Great Red Spot!/);
  assert.match(html, /msg-callout-tag/);
});
