import test from 'node:test';
import assert from 'node:assert/strict';

import { applyThemeScheme, readNightPreference } from '../src/theme/themePreference.js';
import { shouldLightDismissDialogClick } from '../src/components/dialogLightDismiss.js';

test('applyThemeScheme synchronizes dataset.theme, meta[name=color-scheme], theme-color, and localStorage', () => {
  const attrs = { themeColor: '#000', colorScheme: 'light dark' };
  const store = new Map();
  const prevDoc = globalThis.document;
  const prevStorage = globalThis.localStorage;

  globalThis.localStorage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };
  globalThis.document = {
    documentElement: { dataset: {} },
    querySelector(sel) {
      if (sel === 'meta[name="theme-color"]') {
        return {
          setAttribute: (_k, v) => { attrs.themeColor = v; },
        };
      }
      if (sel === 'meta[name="color-scheme"]') {
        return {
          content: attrs.colorScheme,
          setAttribute: (_k, v) => { attrs.colorScheme = v; },
        };
      }
      return null;
    },
  };

  try {
    assert.equal(readNightPreference(), true);
    applyThemeScheme(false);
    assert.equal(globalThis.document.documentElement.dataset.theme, 'day');
    assert.equal(attrs.colorScheme, 'light');
    assert.equal(attrs.themeColor, '#eeece5');
    assert.equal(readNightPreference(), false);

    applyThemeScheme(true);
    assert.equal(globalThis.document.documentElement.dataset.theme, 'night');
    assert.equal(attrs.colorScheme, 'dark');
    assert.equal(attrs.themeColor, '#101417');
    assert.equal(readNightPreference(), true);
  } finally {
    globalThis.document = prevDoc;
    globalThis.localStorage = prevStorage;
  }
});

test('shouldLightDismissDialogClick ignores inside clicks and closes only on backdrop hits', () => {
  const dlg = {
    getBoundingClientRect: () => ({ top: 100, left: 100, width: 300, height: 200 }),
  };
  assert.equal(shouldLightDismissDialogClick(dlg, { target: {}, clientX: 50, clientY: 50 }), false);
  assert.equal(shouldLightDismissDialogClick(dlg, { target: dlg, clientX: 200, clientY: 180 }), false);
  assert.equal(shouldLightDismissDialogClick(dlg, { target: dlg, clientX: 40, clientY: 180 }), true);
});

test('ConversationBox hides interstitial processing status messages during processing, recording, and streaming', async () => {
  const fs = await import('node:fs');
  const { fileURLToPath } = await import('node:url');
  const convPath = fileURLToPath(new URL('../src/components/ConversationBox.jsx', import.meta.url));
  const dockPath = fileURLToPath(new URL('../src/components/AcousticDock.jsx', import.meta.url));
  const convSrc = fs.readFileSync(convPath, 'utf8');
  const dockSrc = fs.readFileSync(dockPath, 'utf8');

  assert.doesNotMatch(convSrc, /Preparing your answer/);
  assert.doesNotMatch(convSrc, /Listening to you/);
  assert.doesNotMatch(convSrc, /Responding/);
  assert.doesNotMatch(dockSrc, /<p className="input-hint" role="status">/);
});
