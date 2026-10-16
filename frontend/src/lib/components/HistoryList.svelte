<script lang="ts">
  import type { HistoryItem } from '$lib/api/client';
  import { t, type MessageKey } from '$lib/i18n';

  interface Props {
    items: HistoryItem[];
  }

  let { items }: Props = $props();

  const CATEGORY_IDS = ['positive', 'near_negative', 'incomplete', 'free_speech'];

  function categoryLabel(id: string): string {
    return CATEGORY_IDS.includes(id) ? $t(`category.${id}` as MessageKey) : id;
  }
</script>

<div class="card-quiet">
  <p class="section-label mb-1">{$t('record.history.eyebrow')}</p>
  <h2 class="font-serif text-lg font-medium text-studio-ink">{$t('record.history.title')}</h2>

  {#if items.length === 0}
    <p class="mt-4 text-sm text-studio-muted">{$t('record.history.empty')}</p>
  {:else}
    <div class="mt-4 hidden overflow-x-auto lg:block">
      <table class="w-full text-start text-xs">
        <thead>
          <tr class="border-b border-studio-border text-studio-muted">
            <th class="pb-2 pe-3 font-medium">{$t('record.history.time')}</th>
            <th class="pb-2 pe-3 font-medium">{$t('record.history.category')}</th>
            <th class="pb-2 pe-3 font-medium">{$t('record.history.item')}</th>
            <th class="pb-2 font-medium">{$t('record.history.path')}</th>
          </tr>
        </thead>
        <tbody>
          {#each items as item}
            <tr class="border-b border-studio-border/50">
              <td class="py-2.5 pe-3 whitespace-nowrap text-studio-muted">{item.time}</td>
              <td class="py-2.5 pe-3 text-studio-ink">{categoryLabel(item.category)}</td>
              <td class="max-w-[8rem] truncate py-2.5 pe-3 font-medium text-studio-ink" dir="auto">{item.wake_word}</td>
              <td class="py-2.5 font-mono text-[10px] text-studio-muted/80">{item.audio_path}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <ul class="mt-4 space-y-2 lg:hidden">
      {#each items as item}
        <li class="rounded-xl border border-studio-border/70 bg-white px-3 py-2.5 text-xs">
          <p class="font-medium text-studio-ink" dir="auto">{item.wake_word}</p>
          <p class="mt-0.5 text-studio-muted">{item.time} · {categoryLabel(item.category)}</p>
        </li>
      {/each}
    </ul>
  {/if}
</div>
