import LinguaRecorder from 'lingua-recorder';

export type RecorderState = 'idle' | 'recording' | 'stopped';

export class AudioRecorderWrapper {
  private recorder: InstanceType<typeof LinguaRecorder> | null = null;
  private blob: Blob | null = null;
  private objectUrl: string | null = null;
  private readyPromise: Promise<void> | null = null;

  private ensureRecorder(): InstanceType<typeof LinguaRecorder> {
    if (!this.recorder) {
      this.recorder = new LinguaRecorder({
        autoStart: false,
        maxLength: 30
      });
      this.readyPromise = new Promise((resolve, reject) => {
        this.recorder!.on('ready', () => resolve());
        this.recorder!.on('readyFail', (err: unknown) =>
          reject(err instanceof Error ? err : new Error('Microphone init failed'))
        );
      });
    }
    return this.recorder;
  }

  async init(): Promise<void> {
    this.ensureRecorder();
    await this.readyPromise;
  }

  async start(onVolume?: (level: number) => void): Promise<void> {
    const rec = this.ensureRecorder();
    await this.readyPromise;
    this.releasePreview();
    this.blob = null;

    if (onVolume) {
      rec.off('listening');
      rec.on('listening', (samples: Float32Array) => {
        if (!samples?.length) return;
        let sum = 0;
        for (let i = 0; i < samples.length; i++) sum += Math.abs(samples[i]);
        onVolume(Math.min(1, sum / samples.length));
      });
    }

    rec.start();
  }

  async stop(): Promise<Blob | null> {
    const rec = this.ensureRecorder();
    return new Promise((resolve) => {
      rec.off('stopped');
      rec.on('stopped', (record: { getBlob: () => Blob }) => {
        this.blob = record.getBlob();
        resolve(this.blob);
      });
      rec.stop();
    });
  }

  getBlob(): Blob | null {
    return this.blob;
  }

  getPreviewUrl(): string | null {
    if (!this.blob) return null;
    this.releasePreview();
    this.objectUrl = URL.createObjectURL(this.blob);
    return this.objectUrl;
  }

  releasePreview(): void {
    if (this.objectUrl) {
      URL.revokeObjectURL(this.objectUrl);
      this.objectUrl = null;
    }
  }

  reset(): void {
    this.releasePreview();
    this.blob = null;
    this.recorder?.cancel();
  }

  destroy(): void {
    this.releasePreview();
    this.recorder?.cancel();
    this.recorder = null;
    this.readyPromise = null;
  }
}
