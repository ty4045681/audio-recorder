<script lang="ts">
  interface Props {
    categoryLabel: string;
    wakeWord: string;
    completed?: boolean;
  }

  let { categoryLabel, wakeWord, completed = false }: Props = $props();
</script>

<div class="card">
  <p class="text-xs font-medium uppercase tracking-wide text-brand-600">当前类别</p>
  <p class="mt-1 text-sm text-slate-600">{categoryLabel}</p>

  <p class="mt-6 text-xs font-medium uppercase tracking-wide text-slate-500">请朗读的内容</p>
  {#if completed}
    <p class="mt-2 text-lg font-medium text-emerald-700">{wakeWord}</p>
  {:else}
    <p class="mono-task mt-2 whitespace-pre-wrap">{wakeWord}</p>
  {/if}
</div>
