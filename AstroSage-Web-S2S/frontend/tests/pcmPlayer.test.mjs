import test from 'node:test';
import assert from 'node:assert/strict';

import {
  StreamPcmPlayer,
  int16BytesToFloat32,
  computeFadeGain,
} from '../src/audio/pcmPlayer.js';

function createFakeAudioContext() {
  const posted = [];
  const addedModules = [];
  let messageHandler = null;
  let releaseInit = null;

  class FakeWorkletNode {
    constructor(_ctx, _name, _opts) {
      this.port = {
        postMessage(msg) {
          posted.push(msg);
        },
        set onmessage(fn) {
          messageHandler = fn;
        },
        get onmessage() {
          return messageHandler;
        },
      };
    }
    connect() {}
    disconnect() {}
  }

  const ctx = {
    sampleRate: 48000,
    state: 'running',
    destination: {},
    resume: async () => {},
    close: async () => {},
    audioWorklet: {
      addModule(url) {
        addedModules.push(url);
        return new Promise((resolve) => {
          releaseInit = resolve;
        });
      },
    },
  };

  return {
    ctx,
    FakeWorkletNode,
    posted,
    addedModules,
    releaseInit: () => releaseInit?.(),
    emitWorkletMessage(data) {
      messageHandler?.({ data });
    },
  };
}

test('int16BytesToFloat32 decodes signed little-endian PCM accurately', () => {
  const buf = new Int16Array([0, 16384, -16384, 32767, -32768]).buffer;
  const f32 = int16BytesToFloat32(buf);
  assert.equal(f32.length, 5);
  assert.equal(f32[0], 0);
  assert.ok(Math.abs(f32[1] - 0.5) < 1e-4);
  assert.ok(Math.abs(f32[2] + 0.5) < 1e-4);
  assert.ok(f32[3] > 0.999 && f32[3] <= 1.0);
  assert.equal(f32[4], -1.0);
  assert.equal(computeFadeGain(0, 64), 0);
  assert.equal(computeFadeGain(64, 64), 1);
});

test('StreamPcmPlayer queues early PCM frames during worklet init, flushes in order, and wipes cleanly on interrupt', async () => {
  const env = createFakeAudioContext();
  let drainedCount = 0;
  const playStates = [];

  const player = new StreamPcmPlayer({
    createAudioContext: () => env.ctx,
    createWorkletNode: (ctx, name, opts) => new env.FakeWorkletNode(ctx, name, opts),
  });

  const startPromise = player.startStream({
    sampleRate: 32000,
    onDrain: () => {
      drainedCount += 1;
    },
    onPlayStateChange: (playing) => {
      playStates.push(playing);
    },
  });

  const frame1 = new Int16Array([100, 200, 300]).buffer;
  const frame2 = new Int16Array([400, 500, 600]).buffer;
  player.pushPcm16(frame1);
  player.pushPcm16(frame2);
  player.markStreamEnd();

  assert.equal(player.isPlaying, true);
  assert.deepEqual(playStates, [true]);

  env.releaseInit();
  await startPromise;

  assert.equal(env.addedModules[0], '/audio/pcm-player-worklet.js');
  assert.deepEqual(
    env.posted.map((m) => m.type),
    ['config', 'push', 'push', 'end']
  );
  assert.equal(env.posted[0].sourceSampleRate, 32000);
  assert.equal(env.posted[1].pcm16.byteLength, 6);
  assert.equal(env.posted[2].pcm16.byteLength, 6);

  // Drained notification ends playback cleanly
  env.emitWorkletMessage({ type: 'drained', streamId: env.posted[0].streamId });
  assert.equal(player.isPlaying, false);
  assert.equal(drainedCount, 1);

  // Now interrupt during a new stream clears pending worklet audio immediately
  await player.startStream({ sampleRate: 32000, onDrain: () => { drainedCount += 1; } });
  player.pushPcm16(new Int16Array([900, 1000]).buffer);
  player.interrupt();
  assert.equal(player.isPlaying, false);
  assert.equal(env.posted.at(-1).type, 'clear');

  // Stale drained event from interrupted stream must be ignored
  env.emitWorkletMessage({ type: 'drained', streamId: env.posted[0].streamId });
  assert.equal(drainedCount, 1);
});

test('PcmPlayerProcessor smooths underrun tails and re-arms fade-in on recovery without step clicks', async () => {
  const fs = await import('node:fs');
  const vm = await import('node:vm');
  const { fileURLToPath } = await import('node:url');
  const workletPath = fileURLToPath(new URL('../public/audio/pcm-player-worklet.js', import.meta.url));
  const code = fs.readFileSync(workletPath, 'utf8');

  let RegisteredProcessor = null;
  const posted = [];
  class BaseProcessor {
    constructor() {
      this.port = { postMessage: (m) => posted.push(m), onmessage: null };
    }
  }
  vm.runInNewContext(code, {
    AudioWorkletProcessor: BaseProcessor,
    sampleRate: 48000,
    registerProcessor: (_name, cls) => {
      RegisteredProcessor = cls;
    },
    Int16Array,
    Float32Array,
    Math,
    Number,
  });

  const proc = new RegisteredProcessor();
  proc.port.onmessage({ data: { type: 'config', sourceSampleRate: 24000, streamId: 1 } });

  // Enqueue high-amplitude constant signal (~0.6), consume half, then starve into underrun
  const chunkA = new Int16Array(120).fill(20000).buffer;
  proc.port.onmessage({ data: { type: 'push', streamId: 1, pcm16: chunkA } });

  const q1 = new Float32Array(128);
  proc.process([], [[q1]]);
  const q2 = new Float32Array(128);
  proc.process([], [[q2]]);
  const q3 = new Float32Array(128); // Underrun occurs inside q3!
  proc.process([], [[q3]]);

  // Verify no sudden sample-to-sample snap > 0.08 during underrun tail
  const combined = new Float32Array(384);
  combined.set(q1, 0);
  combined.set(q2, 128);
  combined.set(q3, 256);
  let maxStep = 0;
  for (let i = 1; i < combined.length; i++) {
    maxStep = Math.max(maxStep, Math.abs(combined[i] - combined[i - 1]));
  }
  assert.ok(maxStep < 0.08, `Expected smooth underrun decay, got maxStep=${maxStep}`);
  assert.equal(proc.underrunNeedsFadeIn, true);

  // Recovery chunk pushes more ~0.6 audio: fade-in must re-arm smoothly from near zero
  const chunkB = new Int16Array(200).fill(20000).buffer;
  proc.port.onmessage({ data: { type: 'push', streamId: 1, pcm16: chunkB } });
  const q4 = new Float32Array(128);
  proc.process([], [[q4]]);
  assert.ok(Math.abs(q4[0]) < 0.05, `Expected fade-in recovery start near 0, got ${q4[0]}`);
  assert.ok(q4[127] > 0.4, `Expected full amplitude recovery after fade-in, got ${q4[127]}`);
});
