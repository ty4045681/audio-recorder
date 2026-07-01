<script lang="ts">
  import { AudioRecorderWrapper, type CategoryConfig, type RecorderState } from '$lib/recorder/lingua';
  import { Button } from '$lib/components/ui/button/index.js';

  import type { Snippet } from 'svelte';

  interface Props {
    disabled?: boolean;
    sticky?: boolean;
    category?: string | null;
    categories?: Record<string, CategoryConfig>;
    onblob?: (blob: Blob | null) => void;
    actions?: Snippet;
  }

  let {
    disabled = false,
    sticky = false,
    category = null,
    categories = {},
    onblob,
    actions
  }: Props = $props();

  let recorderState: RecorderState = $state('idle');
  let volume = $state(0);
  let previewUrl = $state<string | null>(null);
  let error = $state('');
  const recorder = new AudioRecorderWrapper();

  $effect(() => {
    recorder.configureForCategory(category, categories);
  });

  export function reset() {
    recorder.reset();
    previewUrl = null;
    recorderState = 'idle';
    volume = 0;
    onblob?.(null);
  }

  async function startRecording() {
    error = '';
    try {
      recorderState = 'recording';
      await recorder.start((v) => (volume = v));
    } catch (e) {
      error = e instanceof Error ? e.message : '无法启动麦克风，请检查权限或 HTTPS';
      recorderState = 'idle';
    }
  }

  async function stopRecording() {
    const blob = await recorder.stop();
    recorderState = 'stopped';
    previewUrl = recorder.getPreviewUrl();
    onblob?.(blob);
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
          style="width: {recorderState === 'recording' ? Math.min(100, volume * 100) : 0}%"
        ></div>
      </div>
      <span class="text-xs text-slate-500">
        {#if recorderState === 'recording'}录音中…{:else if recorderState === 'stopped'}已停止{:else}待录音{/if}
      </span>
    </div>

    <div class="flex flex-wrap gap-2">
      {#if recorderState !== 'recording'}
        <Button class="flex-1 lg:flex-none" {disabled} onclick={startRecording}>🎙 开始录音</Button>
      {:else}
        <Button class="flex-1 lg:flex-none" onclick={stopRecording}>⏹ 停止</Button>
      {/if}
      {#if recorderState === 'stopped'}
        <Button variant="outline" onclick={reset}>重录</Button>
      {/if}
    </div>

    {#if previewUrl}
      <div class="mt-4">
        <p class="mb-2 text-xs text-slate-500">试听</p>
        <audio class="w-full" controls src={previewUrl}></audio>
      </div>
    {/if}

    {#if actions}
      <div class="mt-4 flex flex-wrap gap-2">
        {@render actions()}
      </div>
    {/if}
  </div>
</div>
