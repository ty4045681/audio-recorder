<script lang="ts">
  import {
    Accordion,
    AccordionContent,
    AccordionItem,
    AccordionTrigger
  } from '$lib/components/ui/accordion/index.js';

  interface Props {
    legend: string;
    tips?: string;
  }

  let { legend, tips = '' }: Props = $props();

  function formatLegend(text: string): string {
    return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br/>');
  }
</script>

<!-- Mobile accordion -->
<div class="lg:hidden">
  <Accordion type="single" class="rounded-2xl border border-studio-border bg-studio-surface px-4 shadow-panel">
    <AccordionItem value="guidelines" class="border-none">
      <AccordionTrigger class="text-sm font-medium text-studio-ink">录音指南</AccordionTrigger>
      <AccordionContent>
        <div class="prose-studio pb-2 text-sm leading-relaxed">
          {@html formatLegend(legend)}
          {#if tips}
            <hr class="my-3 border-studio-border" />
            <p class="text-xs">{tips}</p>
          {/if}
        </div>
      </AccordionContent>
    </AccordionItem>
  </Accordion>
</div>

<!-- Desktop always visible -->
<div class="card-quiet hidden lg:block">
  <p class="section-label mb-1">Guide</p>
  <h2 class="font-serif text-lg font-medium text-studio-ink">录音注意事项</h2>
  <div class="prose-studio mt-4 max-w-none">
    {@html formatLegend(legend)}
  </div>
  {#if tips}
    <p class="mt-4 text-xs leading-relaxed text-studio-muted">{tips}</p>
  {/if}
</div>
