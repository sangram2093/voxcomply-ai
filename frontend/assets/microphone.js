class VoxMicrophone extends AudioWorkletProcessor {
  constructor() {
    super();
    this.phase = 0;
    this.total = 0;
    this.samples = 0;
    this.index = 0;
    this.frame = new DataView(new ArrayBuffer(640));
    this.peak = 0;
  }

  process(inputs) {
    const mono = inputs[0]?.[0];
    if (!mono) return true;
    for (const sample of mono) {
      this.total += sample;
      this.samples += 1;
      this.phase += 16000;
      if (this.phase < sampleRate) continue;
      this.phase -= sampleRate;
      const average = Math.max(-1, Math.min(1, this.total / this.samples));
      this.frame.setInt16(this.index * 2, average * (average < 0 ? 32768 : 32767), true);
      this.peak = Math.max(this.peak, Math.abs(average));
      this.total = 0;
      this.samples = 0;
      this.index += 1;
      if (this.index === 320) {
        this.port.postMessage({ audio: this.frame.buffer, level: this.peak }, [this.frame.buffer]);
        this.frame = new DataView(new ArrayBuffer(640));
        this.index = 0;
        this.peak = 0;
      }
    }
    return true;
  }
}

registerProcessor("vox-microphone", VoxMicrophone);
