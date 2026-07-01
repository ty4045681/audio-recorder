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
  <Accordion type="single" class="rounded-lg border border-slate-200 bg-white px-4">
    <AccordionItem value="guidelines" class="border-none">
      <AccordionTrigger class="text-sm font-medium">录音指南</AccordionTrigger>
      <AccordionContent>
        <div class="text-sm leading-relaxed text-slate-600">
          {@html formatLegend(legend)}
          {#if tips}
            <hr class="my-3" />
            <pre class="whitespace-pre-wrap font-sans text-xs">{tips}</pre>
          {/if}
        </div>
      </AccordionContent>
    </AccordionItem>
  </Accordion>
</div>

<!-- Desktop always visible -->
<div class="card hidden lg:block">
  <h2 class="mb-3 text-sm font-semibold">录音注意事项</h2>
  <div class="prose prose-sm max-w-none text-slate-600">
    {@html formatLegend(legend)}
  </div>
  {#if tips}
    <pre class="mt-4 whitespace-pre-wrap text-xs text-slate-600">{tips}</pre>
  {/if}
</div>
