<script lang="ts">
  interface Props {
    legend: string;
    tips?: string;
  }

  let { legend, tips = '' }: Props = $props();
  let open = $state(false);
</script>

<!-- Mobile accordion -->
<div class="lg:hidden">
  <button
    type="button"
    class="flex w-full items-center justify-between rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm font-medium"
    onclick={() => (open = !open)}
  >
    录音指南
    <span>{open ? '▲' : '▼'}</span>
  </button>
  {#if open}
    <div class="mt-2 rounded-lg border border-slate-200 bg-white p-4 text-sm leading-relaxed text-slate-600">
      {@html legend.replace(/\*\*/g, '<strong>').replace(/\n/g, '<br/>')}
      {#if tips}
        <hr class="my-3" />
        <pre class="whitespace-pre-wrap font-sans text-xs">{tips}</pre>
      {/if}
    </div>
  {/if}
</div>

<!-- Desktop always visible -->
<div class="card hidden lg:block">
  <h2 class="mb-3 text-sm font-semibold">录音注意事项</h2>
  <div class="prose prose-sm max-w-none text-slate-600">
    {@html legend.replace(/\*\*/g, '<strong>').replace(/\n/g, '<br/>')}
  </div>
  {#if tips}
    <pre class="mt-4 whitespace-pre-wrap text-xs text-slate-600">{tips}</pre>
  {/if}
</div>
