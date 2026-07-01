<script lang="ts">
  import type { ProgressResponse } from '$lib/api/client';

  interface Props {
    progress: ProgressResponse;
    legend?: string;
  }

  let { progress, legend = '' }: Props = $props();
</script>

<div class="card space-y-4">
  <h2 class="text-sm font-semibold text-slate-900">采集进度</h2>

  {#if legend}
    <div class="hidden text-xs leading-relaxed text-slate-600 lg:block">{@html legend.replace(/\*\*/g, '').replace(/\n/g, '<br/>')}</div>
  {/if}

  <pre class="overflow-x-auto rounded-lg bg-slate-900 p-4 font-mono text-xs leading-relaxed text-emerald-400">{progress.progress_text}</pre>

  <div class="space-y-2 lg:hidden">
    {#each Object.entries(progress.categories) as [key, cat]}
      <div>
        <div class="mb-1 flex justify-between text-xs text-slate-600">
          <span>{cat.label.trim()}</span>
          <span>{cat.done}/{cat.total}</span>
        </div>
        <div class="h-2 overflow-hidden rounded-full bg-slate-200">
          <div
            class="h-full rounded-full bg-brand-500 transition-all"
            style="width: {cat.total ? (100 * cat.done) / cat.total : 0}%"
          ></div>
        </div>
      </div>
    {/each}
  </div>
</div>
