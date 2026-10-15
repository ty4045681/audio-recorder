<script lang="ts">
  import type { ProgressResponse } from '$lib/api/client';
  import { t, type MessageKey } from '$lib/i18n';

  interface Props {
    progress: ProgressResponse;
  }

  let { progress }: Props = $props();

  const totalDone = $derived(
    Object.values(progress.categories).reduce((sum, cat) => sum + cat.done, 0)
  );
  const totalAll = $derived(
    Object.values(progress.categories).reduce((sum, cat) => sum + cat.total, 0)
  );

  function plainText(text: string): string {
    return text.replace(/\*\*/g, '');
  }
</script>

<div class="card-quiet space-y-5">
  <div class="flex items-end justify-between gap-3">
    <div>
      <p class="section-label">{$t('record.progress.eyebrow')}</p>
      <h2 class="mt-1 font-serif text-lg font-medium text-studio-ink">{$t('record.progress.title')}</h2>
    </div>
    <span class="font-mono text-xs text-studio-muted">{totalDone}/{totalAll}</span>
  </div>

  <div class="prose-studio hidden text-xs leading-relaxed lg:block">
    <p class="whitespace-pre-line">{plainText($t('category.legend'))}</p>
  </div>

  <div class="space-y-4">
    {#each Object.entries(progress.categories) as [id, cat]}
      {@const key = `category.${id}` as MessageKey}
      {@const label = $t(key)}
      {@const pct = cat.total ? (100 * cat.done) / cat.total : 0}
      <div>
        <div class="mb-1.5 flex justify-between gap-2 text-xs">
          <span class="text-studio-ink">{label === key ? id : label}</span>
          <span class="font-mono text-studio-muted">{cat.done}/{cat.total}</span>
        </div>
        <div class="meter-track">
          <div class="meter-fill" style="width: {pct}%"></div>
        </div>
      </div>
    {/each}
  </div>
</div>
