<script lang="ts">
  import {
    Accordion,
    AccordionContent,
    AccordionItem,
    AccordionTrigger
  } from '$lib/components/ui/accordion/index.js';
  import { t } from '$lib/i18n';

  interface Props {
    tips?: string;
  }

  let { tips = '' }: Props = $props();

  function plainText(text: string): string {
    return text.replace(/\*\*/g, '');
  }
</script>

<!-- Mobile accordion -->
<div class="lg:hidden">
  <Accordion type="single" class="rounded-2xl border border-studio-border bg-studio-surface px-4 shadow-panel">
    <AccordionItem value="guidelines" class="border-none">
      <AccordionTrigger class="text-sm font-medium text-studio-ink">{$t('record.guide.mobile')}</AccordionTrigger>
      <AccordionContent>
        <div class="prose-studio pb-2 text-sm leading-relaxed">
          <p class="whitespace-pre-line">{plainText($t('category.legend'))}</p>
          {#if tips}
            <hr class="my-3 border-studio-border" />
            <p class="text-xs" dir="auto">{tips}</p>
          {/if}
        </div>
      </AccordionContent>
    </AccordionItem>
  </Accordion>
</div>

<!-- Desktop always visible -->
<div class="card-quiet hidden lg:block">
  <p class="section-label mb-1">{$t('record.guide.eyebrow')}</p>
  <h2 class="font-serif text-lg font-medium text-studio-ink">{$t('record.guide.title')}</h2>
  <div class="prose-studio mt-4 max-w-none">
    <p class="whitespace-pre-line">{plainText($t('category.legend'))}</p>
  </div>
  {#if tips}
    <p class="mt-4 text-xs leading-relaxed text-studio-muted" dir="auto">{tips}</p>
  {/if}
</div>
