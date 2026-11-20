export function int16BytesToFloat32(buffer) {
  const int16 = buffer instanceof Int16Array ? buffer : new Int16Array(buffer);
  const out = new Float32Array(int16.length);
  for (let i = 0; i < int16.length; i++) {
    out[i] = int16[i] / 32768.0;
  }
  return out;
}

export function computeFadeGain(sampleIndex, fadeSamples) {
  if (!fadeSamples || fadeSamples <= 0) return 1;
  return Math.max(0, Math.min(1, sampleIndex / fadeSamples));
}

export class StreamPcmPlayer {
  constructor({ createAudioContext = null, createWorkletNode = null } = {}) {
    this._createAudioContext =
      createAudioContext ||
      (() => new (window.AudioContext || window.webkitAudioContext)());
    this._createWorkletNode =
      createWorkletNode ||
      ((ctx, name, opts) => new AudioWorkletNode(ctx, name, opts));

    this._ctx = null;
    this._node = null;
    this._initPromise = null;
    this._ready = false;
    this._pendingMessages = [];
    this._streamId = 0;
    this._hasSamples = false;
    this._onDrain = null;
    this._onPlayStateChange = null;
    this.isPlaying = false;
  }

  _setPlaying(next) {
    if (this.isPlaying !== next) {
      this.isPlaying = next;
      this._onPlayStateChange?.(next);
    }
  }

  async _ensureNode() {
    if (this._ready && this._node) {
      if (this._ctx?.state === 'suspended') {
        await this._ctx.resume();
      }
      return this._node;
    }
    if (!this._initPromise) {
      this._initPromise = (async () => {
        const ctx = this._ctx || this._createAudioContext();
        this._ctx = ctx;
        if (ctx.state === 'suspended') {
          await ctx.resume();
        }
        await ctx.audioWorklet.addModule('/audio/pcm-player-worklet.js');
        const node = this._createWorkletNode(ctx, 'pcm-player-processor', {
          numberOfInputs: 0,
          numberOfOutputs: 1,
          outputChannelCount: [1],
        });
        node.connect(ctx.destination);
        node.port.onmessage = (event) => {
          const msg = event.data;
          if (!msg || msg.type !== 'drained') return;
          if (msg.streamId !== this._streamId) return;
          const drainCb = this._onDrain;
          this._hasSamples = false;
          this._setPlaying(false);
          drainCb?.();
        };
        this._node = node;
        this._ready = true;
        const queued = this._pendingMessages.splice(0);
        for (const item of queued) {
          this._postToWorklet(item.msg, item.transfer);
        }
        return node;
      })();
    }
    return this._initPromise;
  }

  _postToWorklet(msg, transfer = undefined) {
    if (this._ready && this._node) {
      if (transfer && transfer.length > 0) {
        this._node.port.postMessage(msg, transfer);
      } else {
        this._node.port.postMessage(msg);
      }
      return;
    }
    this._pendingMessages.push({ msg, transfer });
  }

  async warmup() {
    try {
      await this._ensureNode();
    } catch {}
  }

  async startStream({ sampleRate = 32000, onDrain = null, onPlayStateChange = null } = {}) {
    this._streamId += 1;
    const sid = this._streamId;
    this._hasSamples = false;
    this._onDrain = onDrain;
    if (onPlayStateChange) {
      this._onPlayStateChange = onPlayStateChange;
    }
    this._postToWorklet({ type: 'config', sourceSampleRate: sampleRate, streamId: sid });
    return this._ensureNode();
  }

  pushPcm16(arrayBuffer) {
    if (!arrayBuffer || arrayBuffer.byteLength === 0) return;
    const copy =
      arrayBuffer instanceof ArrayBuffer
        ? arrayBuffer.slice(0)
        : arrayBuffer.buffer.slice(arrayBuffer.byteOffset, arrayBuffer.byteOffset + arrayBuffer.byteLength);
    this._hasSamples = true;
    this._setPlaying(true);
    this._postToWorklet(
      { type: 'push', pcm16: copy, streamId: this._streamId },
      [copy]
    );
  }

  markStreamEnd() {
    if (!this._hasSamples) {
      const drainCb = this._onDrain;
      this._setPlaying(false);
      drainCb?.();
      return;
    }
    this._postToWorklet({ type: 'end', streamId: this._streamId });
  }

  interrupt() {
    this._streamId += 1;
    this._hasSamples = false;
    this._pendingMessages = [];
    this._onDrain = null;
    this._setPlaying(false);
    if (this._ready && this._node) {
      this._node.port.postMessage({ type: 'clear' });
    }
  }

  dispose() {
    this.interrupt();
    try {
      this._node?.disconnect();
    } catch {}
    if (this._ctx) {
      this._ctx.close?.().catch(() => {});
      this._ctx = null;
    }
    this._node = null;
    this._ready = false;
    this._initPromise = null;
  }
}
