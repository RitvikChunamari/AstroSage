class AstroSagePCMWorkletProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.targetRate = 16000;
    this.frameSamples = 512;
    this.outBuffer = new Int16Array(this.frameSamples);
    this.outOffset = 0;
    this.phase = 0;
  }

  pushSample(floatSample) {
    const clamped = Math.max(-1, Math.min(1, floatSample));
    this.outBuffer[this.outOffset++] =
      clamped < 0 ? Math.round(clamped * 32768) : Math.round(clamped * 32767);
    if (this.outOffset === this.frameSamples) {
      const frame = new Int16Array(this.outBuffer);
      this.port.postMessage(frame.buffer, [frame.buffer]);
      this.outOffset = 0;
    }
  }

  process(inputs) {
    const input = inputs[0]?.[0];
    if (!input || input.length === 0) return true;

    const inRate = sampleRate;
    if (inRate === this.targetRate) {
      for (let i = 0; i < input.length; i++) {
        this.pushSample(input[i]);
      }
      return true;
    }

    const ratio = inRate / this.targetRate;
    let pos = this.phase;
    while (pos < input.length) {
      const idx = Math.floor(pos);
      const frac = pos - idx;
      const s0 = input[idx];
      const s1 = idx + 1 < input.length ? input[idx + 1] : s0;
      this.pushSample(s0 + (s1 - s0) * frac);
      pos += ratio;
    }
    this.phase = pos - input.length;
    return true;
  }
}

registerProcessor('astrosage-pcm-processor', AstroSagePCMWorkletProcessor);
