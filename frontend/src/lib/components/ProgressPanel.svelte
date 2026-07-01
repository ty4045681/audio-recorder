<script lang="ts">
  import type { ProgressResponse } from '$lib/api/client';

  interface Props {
    progress: ProgressResponse;
    legend?: string;
  }

  let { progress, legend = '' }: Props = $props();

  function formatLegend(text: string): string {
    return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br/>');
  }

  const totalDone = $derived(
    Object.values(progress.categories).reduce((sum, cat) => sum + cat.done, 0)
  );
  const totalAll = $derived(
    Object.values(progress.categories).reduce((sum, cat) => sum + cat.total, 0)
  );
</script>

<div class="card-quiet space-y-5">
  <div class="flex items-end justify-between gap-3">
    <div>
      <p class="section-label">Progress</p>
      <h2 class="mt-1 font-serif text-lg font-medium text-studio-ink">采集进度</h2>
    </div>
    <span class="font-mono text-xs text-studio-muted">{totalDone}/{totalAll}</span>
  </div>

  {#if legend}
    <div class="prose-studio hidden text-xs leading-relaxed lg:block">{@html formatLegend(legend)}</div>
  {/if}

  <div class="space-y-4">
    {#each Object.entries(progress.categories) as [, cat]}
      {@const pct = cat.total ? (100 * cat.done) / cat.total : 0}
      <div>
        <div class="mb-1.5 flex justify-between gap-2 text-xs">
          <span class="text-studio-ink">{cat.label.trim()}</span>
          <span class="font-mono text-studio-muted">{cat.done}/{cat.total}</span>
        </div>
        <div class="meter-track">
          <div class="meter-fill" style="width: {pct}%"></div>
        </div>
      </div>
    {/each}
  </div>
</div>
