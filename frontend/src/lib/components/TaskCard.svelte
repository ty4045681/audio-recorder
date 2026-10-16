<script lang="ts">
  import { t } from '$lib/i18n';
  import type { CompleteReason } from '$lib/api/client';

  interface Props {
    categoryLabel: string;
    text: string;
    completeReason: CompleteReason | null;
  }

  let { categoryLabel, text, completeReason }: Props = $props();

  const completeEyebrow = $derived(
    completeReason === 'no_task' ? $t('record.task.eyebrow') : $t('record.complete.eyebrow')
  );
  const completeMessage = $derived(
    completeReason === 'no_task' ? $t('record.complete.none') : $t('record.complete.thanks')
  );
</script>

{#if completeReason}
  <div class="card border-studio-accent/30 bg-studio-accent-soft">
    <p class="section-label text-studio-accent">{completeEyebrow}</p>
    <p class="mt-6 font-serif text-2xl font-medium text-studio-ink">{completeMessage}</p>
  </div>
{:else}
  <div class="teleprompter">
    <div class="relative">
      <div class="flex items-start justify-between gap-4">
        <div>
          <p class="font-mono text-[11px] uppercase tracking-[0.16em] text-white/45">{$t('record.prompt.category')}</p>
          <p class="mt-1 text-sm text-white/70">{categoryLabel}</p>
        </div>
        <span class="chip border-white/10 bg-white/5 text-white/60">{$t('record.prompt.chip')}</span>
      </div>

      <p class="mt-10 font-mono text-[11px] uppercase tracking-[0.16em] text-white/45">{$t('record.prompt.read')}</p>
      <p class="mono-task mt-3 whitespace-pre-wrap" dir="auto">{text}</p>
    </div>
  </div>
{/if}
