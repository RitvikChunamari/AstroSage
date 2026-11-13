export function resampleFloat32(input, inputRate, targetRate = 16000) {
  if (!input || input.length === 0) return new Float32Array(0);
  if (!inputRate || inputRate === targetRate) {
    return input instanceof Float32Array ? input : new Float32Array(input);
  }
  const ratio = inputRate / targetRate;
  const outLength = Math.floor(input.length / ratio);
  const out = new Float32Array(outLength);
  for (let i = 0; i < outLength; i++) {
    const pos = i * ratio;
    const idx = Math.floor(pos);
    const frac = pos - idx;
    const s0 = input[idx];
    const s1 = idx + 1 < input.length ? input[idx + 1] : s0;
    out[i] = s0 + (s1 - s0) * frac;
  }
  return out;
}

export function float32ToInt16(float32) {
  const pcm = new Int16Array(float32.length);
  for (let i = 0; i < float32.length; i++) {
    const clamped = Math.max(-1, Math.min(1, float32[i]));
    pcm[i] = clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);
  }
  return pcm;
}

export class FrameChunker {
  constructor(frameSamples = 512) {
    this.frameSamples = frameSamples;
    this.buffer = new Int16Array(frameSamples);
    this.offset = 0;
  }

  push(int16Chunk) {
    if (!int16Chunk || int16Chunk.length === 0) return [];
    const frames = [];
    let readOffset = 0;
    while (readOffset < int16Chunk.length) {
      const remaining = this.frameSamples - this.offset;
      const toCopy = Math.min(remaining, int16Chunk.length - readOffset);
      this.buffer.set(int16Chunk.subarray(readOffset, readOffset + toCopy), this.offset);
      this.offset += toCopy;
      readOffset += toCopy;
      if (this.offset === this.frameSamples) {
        frames.push(new Int16Array(this.buffer));
        this.offset = 0;
      }
    }
    return frames;
  }

  reset() {
    this.offset = 0;
  }
}

export async function connectPcmCapture(audioContext, stream, onPcmArrayBuffer) {
  const source = audioContext.createMediaStreamSource(stream);
  const highpass = audioContext.createBiquadFilter();
  highpass.type = 'highpass';
  highpass.frequency.value = 70;
  source.connect(highpass);

  const muteGain = audioContext.createGain();
  muteGain.gain.value = 0;

  let captureNode = null;
  if (audioContext.audioWorklet && typeof AudioWorkletNode !== 'undefined') {
    try {
      await audioContext.audioWorklet.addModule('/audio/pcm-worklet.js');
      const workletNode = new AudioWorkletNode(audioContext, 'astrosage-pcm-processor');
      workletNode.port.onmessage = (event) => {
        if (event.data) onPcmArrayBuffer(event.data);
      };
      highpass.connect(workletNode);
      workletNode.connect(muteGain);
      muteGain.connect(audioContext.destination);
      captureNode = workletNode;
    } catch (err) {
      console.warn('[Audio] AudioWorklet unavailable, using ScriptProcessor fallback:', err);
    }
  }

  if (!captureNode) {
    const processor = audioContext.createScriptProcessor(1024, 1, 1);
    const chunker = new FrameChunker(512);
    processor.onaudioprocess = (event) => {
      const floatSamples = event.inputBuffer.getChannelData(0);
      const resampled = resampleFloat32(floatSamples, audioContext.sampleRate, 16000);
      const int16 = float32ToInt16(resampled);
      for (const frame of chunker.push(int16)) {
        onPcmArrayBuffer(frame.buffer);
      }
    };
    highpass.connect(processor);
    processor.connect(muteGain);
    muteGain.connect(audioContext.destination);
    captureNode = processor;
  }

  return () => {
    try { captureNode.disconnect(); } catch {}
    try { highpass.disconnect(); } catch {}
    try { source.disconnect(); } catch {}
    try { muteGain.disconnect(); } catch {}
  };
}
