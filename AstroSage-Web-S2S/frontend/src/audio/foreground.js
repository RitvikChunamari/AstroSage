// Cheap front-end onset gating. The server independently verifies actual speech.
export class ForegroundGate {
  constructor() { this.noise = .001; this.onset = 0; this.levels = []; }
  update(samples, recording = false) {
    let power = 0;
    for (const sample of samples) power += sample * sample;
    const rms = Math.sqrt(power / samples.length);
    this.levels.push(rms);
    if (this.levels.length > 32) this.levels.shift();
    // Track sustained room noise even during a candidate recording, so a fan
    // cannot hold the microphone open indefinitely. Low percentile preserves pauses.
    if (this.levels.length === 32) {
      const ordered = [...this.levels].sort((a,b)=>a-b);
      this.noise = Math.max(.0003, ordered[6]);
    }
    const threshold = Math.max(.0015, this.noise * 2.5);
    const above = rms > threshold;
    this.onset = above ? this.onset + samples.length / 16000 : 0;
    if (!recording) {
      const rate = rms < this.noise ? .15 : .005;
      this.noise += rate * (Math.min(rms, .02) - this.noise);
    }
    return { voiced: above, onset: this.onset >= .16 };
  }
}
