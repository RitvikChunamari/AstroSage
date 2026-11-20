class PcmPlayerProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.sourceRate = 32000;
    this.capacity = 32000 * 30;
    this.ring = new Float32Array(this.capacity);
    this.readPos = 0;
    this.writePos = 0;
    this.available = 0;
    this.frac = 0;
    this.currSample = 0;
    this.nextSample = 0;
    this.hasSamplePair = false;
    this.streamEnded = false;
    this.streamId = 0;
    this.hasReceivedData = false;
    this.postedDrain = false;
    this.fadeInLeft = 0;
    this.fadeInTotal = 96;
    this.fadeOutLeft = 0;
    this.fadeOutTotal = 64;
    this.lastOut = 0;
    this.underrunNeedsFadeIn = false;

    this.port.onmessage = (event) => {
      const msg = event.data;
      if (!msg || !msg.type) return;

      if (msg.type === 'config') {
        this.sourceRate = Number(msg.sourceSampleRate) || 32000;
        this.streamId = msg.streamId ?? this.streamId;
        this.streamEnded = false;
        this.postedDrain = false;
        this.hasReceivedData = false;
        this.underrunNeedsFadeIn = false;
        if (this.available === 0) {
          this.frac = 0;
          this.hasSamplePair = false;
          this.fadeInLeft = this.fadeInTotal;
        }
      } else if (msg.type === 'push') {
        if (msg.streamId != null && msg.streamId !== this.streamId) return;
        const int16 = new Int16Array(msg.pcm16);
        this.enqueueInt16(int16);
      } else if (msg.type === 'end') {
        if (msg.streamId != null && msg.streamId !== this.streamId) return;
        this.streamEnded = true;
        if (this.available === 0 && !this.hasSamplePair && !this.postedDrain) {
          this.postedDrain = true;
          this.port.postMessage({ type: 'drained', streamId: this.streamId });
        }
      } else if (msg.type === 'clear') {
        this.readPos = 0;
        this.writePos = 0;
        this.available = 0;
        this.frac = 0;
        this.currSample = 0;
        this.nextSample = 0;
        this.hasSamplePair = false;
        this.streamEnded = false;
        this.hasReceivedData = false;
        this.postedDrain = false;
        this.underrunNeedsFadeIn = false;
        this.fadeOutLeft = Math.abs(this.lastOut) > 1e-4 ? this.fadeOutTotal : 0;
      }
    };
  }

  enqueueInt16(int16) {
    const n = int16.length;
    if (!n) return;
    if (this.available + n >= this.capacity) {
      const grown = Math.max(this.capacity * 2, this.available + n + 32000);
      const nextRing = new Float32Array(grown);
      for (let i = 0; i < this.available; i++) {
        nextRing[i] = this.ring[(this.readPos + i) % this.capacity];
      }
      this.ring = nextRing;
      this.capacity = grown;
      this.readPos = 0;
      this.writePos = this.available;
    }
    for (let i = 0; i < n; i++) {
      this.ring[this.writePos] = int16[i] / 32768.0;
      this.writePos = (this.writePos + 1) % this.capacity;
    }
    this.available += n;
    if (!this.hasReceivedData || this.underrunNeedsFadeIn) {
      this.fadeInLeft = this.fadeInTotal;
      this.hasReceivedData = true;
      this.underrunNeedsFadeIn = false;
    }
  }

  popSample() {
    if (this.available <= 0) return null;
    const s = this.ring[this.readPos];
    this.readPos = (this.readPos + 1) % this.capacity;
    this.available -= 1;
    return s;
  }

  process(_inputs, outputs) {
    const out = outputs[0]?.[0];
    if (!out) return true;
    const step = this.sourceRate / sampleRate;

    for (let i = 0; i < out.length; i++) {
      if (this.fadeOutLeft > 0 && this.available === 0) {
        const gain = this.fadeOutLeft / this.fadeOutTotal;
        this.fadeOutLeft -= 1;
        out[i] = this.lastOut * gain;
        continue;
      }

      if (!this.hasSamplePair) {
        const first = this.popSample();
        if (first === null) {
          if (Math.abs(this.lastOut) > 1e-4) {
            this.lastOut *= 0.9;
            out[i] = this.lastOut;
          } else {
            out[i] = 0;
            this.lastOut = 0;
          }
          if (this.hasReceivedData && !this.streamEnded) {
            this.underrunNeedsFadeIn = true;
          }
          continue;
        }
        const second = this.popSample();
        this.currSample = first;
        this.nextSample = second !== null ? second : first;
        this.hasSamplePair = second !== null;
        this.frac = 0;
      }

      while (this.frac >= 1.0) {
        this.frac -= 1.0;
        const nxt = this.popSample();
        if (nxt !== null) {
          this.currSample = this.nextSample;
          this.nextSample = nxt;
        } else {
          this.currSample = this.nextSample;
          this.hasSamplePair = false;
          break;
        }
      }

      let sample = this.currSample + (this.nextSample - this.currSample) * this.frac;
      if (this.fadeInLeft > 0) {
        const g = (this.fadeInTotal - this.fadeInLeft + 1) / this.fadeInTotal;
        this.fadeInLeft -= 1;
        sample *= g;
      }
      out[i] = sample;
      this.lastOut = sample;
      this.frac += step;
    }

    if (
      this.streamEnded &&
      this.available === 0 &&
      !this.hasSamplePair &&
      this.hasReceivedData &&
      !this.postedDrain
    ) {
      this.postedDrain = true;
      this.hasReceivedData = false;
      this.port.postMessage({ type: 'drained', streamId: this.streamId });
    }
    return true;
  }
}

registerProcessor('pcm-player-processor', PcmPlayerProcessor);
