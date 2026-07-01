<script lang="ts">
  import { AudioRecorderWrapper, type RecorderState } from '$lib/recorder/lingua';

  interface Props {
    disabled?: boolean;
    sticky?: boolean;
    onblob?: (blob: Blob | null) => void;
  }

  let { disabled = false, sticky = false, onblob }: Props = $props();

  let state: RecorderState = $state('idle');
  let volume = $state(0);
  let previewUrl = $state<string | null>(null);
  let error = $state('');
  const recorder = new AudioRecorderWrapper();

  async function startRecording() {
    error = '';
    try {
      state = 'recording';
      await recorder.start((v) => (volume = v));
    } catch (e) {
      error = e instanceof Error ? e.message : '无法启动麦克风，请检查权限或 HTTPS';
      state = 'idle';
    }
  }

  async function stopRecording() {
    const blob = await recorder.stop();
    state = 'stopped';
    previewUrl = recorder.getPreviewUrl();
    onblob?.(blob);
  }

  function resetRecording() {
    recorder.reset();
    previewUrl = null;
    state = 'idle';
    volume = 0;
    onblob?.(null);
  }

  $effect(() => {
    return () => recorder.destroy();
  });
</script>

<div
  class="space-y-4"
  class:fixed={sticky}
  class:bottom-0={sticky}
  class:left-0={sticky}
  class:right-0={sticky}
  class:z-40={sticky}
  class:border-t={sticky}
  class:border-slate-200={sticky}
  class:bg-white={sticky}
  class:p-4={sticky}
  class:shadow-lg={sticky}
  class:lg:static={sticky}
  class:lg:border-0={sticky}
  class:lg:bg-transparent={sticky}
  class:lg:p-0={sticky}
  class:lg:shadow-none={sticky}
>
  {#if error}
    <div class="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-800">{error}</div>
  {/if}

  <div class="card">
    <div class="mb-4 flex items-center gap-3">
      <div class="h-2 flex-1 overflow-hidden rounded-full bg-slate-200">
        <div
          class="h-full rounded-full bg-emerald-500 transition-all"
          style="width: {state === 'recording' ? Math.min(100, volume * 100) : 0}%"
        ></div>
      </div>
      <span class="text-xs text-slate-500">
        {#if state === 'recording'}录音中…{:else if state === 'stopped'}已停止{:else}待录音{/if}
      </span>
    </div>

    <div class="flex flex-wrap gap-2">
      {#if state !== 'recording'}
        <button type="button" class="btn-primary flex-1 lg:flex-none" {disabled} onclick={startRecording}>
          🎙 开始录音
        </button>
      {:else}
        <button type="button" class="btn-primary flex-1 lg:flex-none" onclick={stopRecording}>⏹ 停止</button>
      {/if}
      {#if state === 'stopped'}
        <button type="button" class="btn-secondary" onclick={resetRecording}>重录</button>
      {/if}
    </div>

    {#if previewUrl}
      <div class="mt-4">
        <p class="mb-2 text-xs text-slate-500">试听</p>
        <audio class="w-full" controls src={previewUrl}></audio>
      </div>
    {/if}
  </div>
</div>
