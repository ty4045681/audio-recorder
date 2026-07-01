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

  const statusLabel = $derived.by(() => {
    if (recorderState === 'recording') return '录音中';
    if (recorderState === 'stopped') return '已停止';
    return '待录音';
  });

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

<div class="space-y-3" class:recorder-sticky={sticky}>
  {#if error}
    <div class="rounded-xl border border-amber-200/80 bg-amber-50 px-3 py-2.5 text-sm text-amber-900">{error}</div>
  {/if}

  <div class="card">
    <div class="mb-5 flex items-center gap-3">
      <div class="flex items-center gap-2">
        <span
          class="h-2 w-2 rounded-full transition-colors {recorderState === 'recording'
            ? 'animate-record-pulse bg-studio-record'
            : 'bg-studio-muted/30'}"
        ></span>
        <span class="font-mono text-[11px] uppercase tracking-widest text-studio-muted">{statusLabel}</span>
      </div>
      <div class="meter-track flex-1">
        <div
          class="meter-fill bg-studio-record"
          style="width: {recorderState === 'recording' ? Math.min(100, volume * 100) : 0}%"
        ></div>
      </div>
    </div>

    <div class="flex flex-wrap gap-2">
      {#if recorderState !== 'recording'}
        <button
          type="button"
          class="btn-record flex-1 lg:flex-none"
          class:btn-record-active={false}
          {disabled}
          onclick={startRecording}
        >
          开始录音
        </button>
      {:else}
        <button type="button" class="btn-secondary flex-1 lg:flex-none" onclick={stopRecording}>
          停止
        </button>
      {/if}
      {#if recorderState === 'stopped'}
        <Button variant="outline" class="rounded-xl border-studio-border" onclick={reset}>重录</Button>
      {/if}
    </div>

    {#if previewUrl}
      <div class="mt-5 border-t border-studio-border/60 pt-5">
        <p class="section-label mb-2">Preview</p>
        <audio class="w-full accent-studio-accent" controls src={previewUrl}></audio>
      </div>
    {/if}

    {#if actions}
      <div class="mt-4 flex flex-wrap gap-2 border-t border-studio-border/60 pt-4">
        {@render actions()}
      </div>
    {/if}
  </div>
</div>
