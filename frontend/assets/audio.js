export class LiveAudio {
  constructor(status, meter) {
    this.status = status;
    this.meter = meter;
    this.sources = new Set();
    this.closed = false;
    this.cursor = 0;
  }

  async open(microphone, onFrame) {
    if (!globalThis.AudioContext) throw new Error("This browser does not support live audio.");
    if (microphone && !navigator.mediaDevices?.getUserMedia) {
      throw new Error("Microphone access requires HTTPS or localhost. You can use text.");
    }
    this.context = new AudioContext();
    await this.context.resume();
    if (!microphone || this.closed) return;
    const media = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
    if (this.closed) {
      media.getTracks().forEach(track => track.stop());
      return;
    }
    this.media = media;
    await this.context.audioWorklet.addModule("/assets/microphone.js");
    if (this.closed) return;
    this.input = this.context.createMediaStreamSource(media);
    this.worklet = new AudioWorkletNode(this.context, "vox-microphone");
    this.worklet.port.onmessage = ({ data }) => {
      if (this.closed) return;
      if (this.sources.size === 0) this.meter(data.level);
      onFrame(data.audio);
    };
    this.mutedOutput = this.context.createGain();
    this.mutedOutput.gain.value = 0;
    this.input.connect(this.worklet).connect(this.mutedOutput).connect(this.context.destination);
  }

  play(bytes) {
    if (this.closed || !this.context || bytes.byteLength < 2 || bytes.byteLength % 2) return;
    const pcm = new DataView(bytes);
    const samples = this.context.createBuffer(1, bytes.byteLength / 2, 24000);
    const channel = samples.getChannelData(0);
    let peak = 0;
    for (let index = 0; index < channel.length; index += 1) {
      const sample = pcm.getInt16(index * 2, true) / 32768;
      channel[index] = sample;
      peak = Math.max(peak, Math.abs(sample));
    }
    this.meter(peak);
    const source = this.context.createBufferSource();
    source.buffer = samples;
    source.connect(this.context.destination);
    this.cursor = Math.max(this.cursor, this.context.currentTime + 0.02);
    source.start(this.cursor);
    this.cursor += samples.duration;
    this.sources.add(source);
    this.status("Gemini speaking");
    source.onended = () => {
      this.sources.delete(source);
      source.disconnect();
      if (!this.sources.size && !this.closed) this.status(this.idleLabel);
    };
  }

  clear() {
    for (const source of this.sources) {
      source.onended = null;
      source.stop();
      source.disconnect();
    }
    this.sources.clear();
    this.cursor = 0;
    this.meter(0);
  }

  close() {
    this.closed = true;
    this.clear();
    this.media?.getTracks().forEach(track => track.stop());
    this.input?.disconnect();
    this.worklet?.disconnect();
    this.mutedOutput?.disconnect();
    if (this.context?.state !== "closed") this.context?.close().catch(() => {});
  }
}
