import test from 'node:test';
import assert from 'node:assert/strict';

import {
  canProxyHttpsUrl,
  shouldStartProxied,
  buildProxySrc,
  resolveVisualSrc,
} from '../src/visuals/proxyUrl.js';
import {
  resolveWsUrl,
  buildDeepDiveContextMessage,
  createAudioTurnQueue,
  shouldSuppressMicPlayback,
} from '../src/audio/wsProtocol.js';
import {
  computeBlackHoleMarkerPercent,
  computeLightboxFilterClass,
  createClearHistorySnapshot,
} from '../src/deepdive/deepDiveHelpers.js';

test('visual proxy URL helpers allow trusted public HTTPS hosts and pass local assets through', () => {
  const wikiUrl = 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a1/Example.jpg/800px-Example.jpg';
  const nasaUrl = 'https://images-assets.nasa.gov/image/PIA12345/PIA12345~orig.jpg';
  const localUrl = '/images/deepdive/black_holes/m87_eht.jpg';

  assert.equal(shouldStartProxied(wikiUrl), true);
  assert.equal(shouldStartProxied(nasaUrl), false);
  assert.equal(shouldStartProxied(localUrl), false);

  assert.equal(canProxyHttpsUrl(wikiUrl), true);
  assert.equal(canProxyHttpsUrl(nasaUrl), true);
  assert.equal(canProxyHttpsUrl('http://upload.wikimedia.org/foo.jpg'), false);
  assert.equal(canProxyHttpsUrl('https://127.0.0.1/secret.png'), false);
  assert.equal(canProxyHttpsUrl(localUrl), false);

  const proxied = resolveVisualSrc(wikiUrl, true, { port: '5173' });
  assert.ok(proxied.startsWith('http://127.0.0.1:8000/api/visual/proxy?url='));
  assert.equal(resolveVisualSrc(localUrl, true, { port: '5173' }), localUrl);
  assert.equal(buildProxySrc(nasaUrl, { port: '8000' }), `/api/visual/proxy?url=${encodeURIComponent(nasaUrl)}`);
});

test('wsProtocol resolves Vite dev and production WS origins correctly', () => {
  assert.equal(
    resolveWsUrl({ protocol: 'http:', hostname: 'localhost', host: 'localhost:5173', port: '5173' }),
    'ws://localhost:8000/ws'
  );
  assert.equal(
    resolveWsUrl({ protocol: 'https:', hostname: 'planetarium.fiske.edu', host: 'planetarium.fiske.edu', port: '' }),
    'wss://planetarium.fiske.edu/ws'
  );
  assert.equal(
    resolveWsUrl({ protocol: 'http:', hostname: '127.0.0.1', host: '127.0.0.1:8000', port: '8000' }),
    'ws://127.0.0.1:8000/ws'
  );
});

test('buildDeepDiveContextMessage builds active exhibit context and clean reset payload', () => {
  const active = buildDeepDiveContextMessage(
    { id: 'cosmos-origin', title: 'Birth of the Cosmos' },
    { title: 'Cosmic Microwave Background', summary: 'First light released 380,000 years after the Big Bang.' }
  );
  assert.deepEqual(active, {
    type: 'deepdive_context',
    topic_id: 'cosmos-origin',
    topic_title: 'Birth of the Cosmos',
    chapter_title: 'Cosmic Microwave Background',
    chapter_summary: 'First light released 380,000 years after the Big Bang.',
  });

  const cleared = buildDeepDiveContextMessage(null, null);
  assert.deepEqual(cleared, {
    type: 'deepdive_context',
    topic_id: null,
    topic_title: '',
    chapter_title: '',
    chapter_summary: '',
  });
});

test('createAudioTurnQueue queues multi-chunk WAV audio sequentially without canceling active turn and fences stale turns', () => {
  const queue = createAudioTurnQueue();

  // Turn 4 receives 3 sentence WAV chunks back-to-back
  assert.equal(queue.enqueue('wav-1', 4, 0), true);
  assert.equal(queue.enqueue('wav-2', 4, 0), true);
  assert.equal(queue.enqueue('wav-3', 4, 0), true);
  assert.equal(queue.size(), 3);

  assert.deepEqual(queue.shift(), { blob: 'wav-1', turnId: 4 });
  assert.deepEqual(queue.shift(), { blob: 'wav-2', turnId: 4 });

  // Stale chunk from cancelled turn <= ignoredTurnId must be dropped
  assert.equal(queue.enqueue('stale-wav', 3, 4), false);
  assert.equal(queue.enqueue('ignored-wav', 4, 4), false);

  // Valid chunk remains intact until explicit clear
  assert.equal(queue.size(), 1);
  queue.clear();
  assert.equal(queue.size(), 0);
  assert.equal(queue.shift(), null);
});

test('shouldSuppressMicPlayback protects both WS AI playback and Deep Dive chapter narration', () => {
  assert.equal(shouldSuppressMicPlayback({ voicePlaying: false, externalPlaying: false }), false);
  assert.equal(shouldSuppressMicPlayback({ voicePlaying: true, externalPlaying: false }), true);
  assert.equal(shouldSuppressMicPlayback({ voicePlaying: false, externalPlaying: true }), true);
});

test('deepDiveHelpers compute bounded observer markers, lightbox filters, and undo clear snapshots', () => {
  const near = computeBlackHoleMarkerPercent(1.0);
  const far = computeBlackHoleMarkerPercent(8.0);
  assert.ok(near >= 48 && near <= 55);
  assert.ok(far > near && far <= 92);

  assert.equal(computeLightboxFilterClass('visible'), '');
  assert.equal(computeLightboxFilterClass('infrared'), 'filter-infrared');

  const cleared = createClearHistorySnapshot([{ role: 'user', text: 'Hi' }, { role: 'assistant', text: 'Hello' }]);
  assert.equal(cleared.previous.length, 2);
  assert.equal(cleared.next.length, 0);
});
