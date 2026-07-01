<script lang="ts">
  import type { ProgressResponse } from '$lib/api/client';
  import { Progress } from '$lib/components/ui/progress/index.js';

  interface Props {
    progress: ProgressResponse;
    legend?: string;
  }

  let { progress, legend = '' }: Props = $props();

  function formatLegend(text: string): string {
    return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br/>');
  }
</script>

<div class="card space-y-4">
  <h2 class="text-sm font-semibold text-slate-900">采集进度</h2>

  {#if legend}
    <div class="hidden text-xs leading-relaxed text-slate-600 lg:block">{@html formatLegend(legend)}</div>
  {/if}

  <div class="space-y-2">
    {#each Object.entries(progress.categories) as [key, cat]}
      <div>
        <div class="mb-1 flex justify-between text-xs text-slate-600">
          <span>{cat.label.trim()}</span>
          <span>{cat.done}/{cat.total}</span>
        </div>
        <Progress value={cat.total ? (100 * cat.done) / cat.total : 0} max={100} class="h-2" />
      </div>
    {/each}
  </div>
</div>
