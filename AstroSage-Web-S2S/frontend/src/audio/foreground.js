// Responsive front-end onset gating with hangover smoothing.
// The server independently verifies actual speech.
export class ForegroundGate {
  constructor() {
    this.noise = 0.001;
    this.onset = 0;
    this.levels = [];
    this.hangover = 0;
  }
  update(samples, recording = false) {
    let power = 0;
    for (const sample of samples) power += sample * sample;
    const rms = Math.sqrt(power / samples.length);
    this.levels.push(rms);
    if (this.levels.length > 32) this.levels.shift();
    if (this.levels.length === 32) {
      const ordered = [...this.levels].sort((a, b) => a - b);
      this.noise = Math.max(0.0003, ordered[6]);
    }
    const threshold = Math.max(0.0012, this.noise * 2.0);
    const above = rms > threshold;
    if (above) {
      this.onset += samples.length / 16000;
      this.hangover = 4; // allow ~250ms of unvoiced dip without wiping onset
    } else if (this.hangover > 0) {
      this.hangover--;
    } else {
      this.onset = Math.max(0, this.onset - (samples.length / 16000) * 0.5);
    }
    if (!recording) {
      const rate = rms < this.noise ? 0.15 : 0.005;
      this.noise += rate * (Math.min(rms, 0.02) - this.noise);
    }
    return { voiced: above || this.hangover > 0, onset: this.onset >= 0.12 };
  }
}
