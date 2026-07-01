<script lang="ts">
  interface Props {
    categoryLabel: string;
    wakeWord: string;
    completed?: boolean;
  }

  let { categoryLabel, wakeWord, completed = false }: Props = $props();
</script>

<div
  class="card transition-colors"
  class:border-emerald-300={completed}
  class:bg-emerald-50={completed}
  class:ring-2={completed}
  class:ring-emerald-200={completed}
>
  <p
    class="text-xs font-medium uppercase tracking-wide"
    class:text-brand-600={!completed}
    class:text-emerald-600={completed}
  >
    {completed ? '已完成' : '当前类别'}
  </p>
  <p class="mt-1 text-sm text-slate-600">{categoryLabel}</p>

  <p class="mt-6 text-xs font-medium uppercase tracking-wide text-slate-500">请朗读的内容</p>
  {#if completed}
    <p class="mt-2 text-lg font-semibold text-emerald-800">{wakeWord}</p>
  {:else}
    <p class="mono-task mt-2 whitespace-pre-wrap">{wakeWord}</p>
  {/if}
</div>
