/// <reference types="@sveltejs/kit" />

declare module 'lingua-recorder' {
  const linguaRecorderModule: {
    LinguaRecorder: new (options?: { autoStart?: boolean; maxLength?: number }) => {
      on(event: string, handler: (...args: any[]) => void): void;
      off(event: string): void;
      start(): void;
      stop(): void;
      cancel(): void;
    };
  };
  export default linguaRecorderModule;
}
