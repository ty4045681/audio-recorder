<script lang="ts">
  interface Props {
    categoryLabel: string;
    wakeWord: string;
    completed?: boolean;
  }

  let { categoryLabel, wakeWord, completed = false }: Props = $props();
</script>

{#if completed}
  <div class="card border-studio-accent/30 bg-studio-accent-soft">
    <p class="section-label text-studio-accent">已完成</p>
    <p class="mt-1 text-sm text-studio-muted">{categoryLabel}</p>
    <p class="mt-6 font-serif text-2xl font-medium text-studio-ink">{wakeWord}</p>
    <p class="mt-3 text-sm text-studio-muted">全部采集任务已完成，感谢参与。</p>
  </div>
{:else}
  <div class="teleprompter">
    <div class="relative">
      <div class="flex items-start justify-between gap-4">
        <div>
          <p class="font-mono text-[11px] uppercase tracking-[0.16em] text-white/45">当前类别</p>
          <p class="mt-1 text-sm text-white/70">{categoryLabel}</p>
        </div>
        <span class="chip border-white/10 bg-white/5 text-white/60">待朗读</span>
      </div>

      <p class="mt-10 font-mono text-[11px] uppercase tracking-[0.16em] text-white/45">请朗读</p>
      <p class="mono-task mt-3 whitespace-pre-wrap">{wakeWord}</p>
    </div>
  </div>
{/if}
