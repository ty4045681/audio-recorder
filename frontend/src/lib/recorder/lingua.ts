import linguaRecorderModule from 'lingua-recorder';

const LinguaRecorder = linguaRecorderModule.LinguaRecorder;

export type RecorderState = 'idle' | 'recording' | 'stopped';

export interface CategoryConfig {
  duration_range?: [number, number];
  [key: string]: unknown;
}

function micErrorMessage(err: unknown): string {
  if (err instanceof DOMException) {
    if (err.name === 'NotAllowedError') {
      return '麦克风权限被拒绝，请在浏览器设置中允许访问';
    }
    if (err.name === 'NotFoundError') {
      return '未检测到麦克风设备';
    }
  }
  if (typeof window !== 'undefined' && !window.isSecureContext) {
    return '录音需要 HTTPS 或 localhost 安全上下文';
  }
  if (err instanceof Error && err.message) {
    return err.message;
  }
  return '无法启动麦克风，请检查权限或 HTTPS';
}

export class AudioRecorderWrapper {
  private recorder: InstanceType<typeof LinguaRecorder> | null = null;
  private blob: Blob | null = null;
  private objectUrl: string | null = null;
  private readyPromise: Promise<void> | null = null;
  private maxLength = 30;

  configureForCategory(category: string | null, categories: Record<string, CategoryConfig>): void {
    if (!category) {
      this.maxLength = 30;
      return;
    }
    const range = categories[category]?.duration_range ?? [0.5, 2.5];
    this.maxLength = Math.min(30, Math.ceil(range[1] + 2));
    if (this.recorder) {
      this.destroy();
    }
  }

  private ensureRecorder(): InstanceType<typeof LinguaRecorder> {
    if (!this.recorder) {
      this.recorder = new LinguaRecorder({
        autoStart: false,
        maxLength: this.maxLength
      });
      this.readyPromise = new Promise((resolve, reject) => {
        this.recorder!.on('ready', () => resolve());
        this.recorder!.on('readyFail', (err: unknown) => reject(err));
      });
    }
    return this.recorder;
  }

  async init(): Promise<void> {
    try {
      this.ensureRecorder();
      await this.readyPromise;
    } catch (err) {
      throw new Error(micErrorMessage(err));
    }
  }

  async start(onVolume?: (level: number) => void): Promise<void> {
    await this.init();
    const rec = this.ensureRecorder();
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
