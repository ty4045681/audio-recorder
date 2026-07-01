<script lang="ts">
  import type { HistoryItem } from '$lib/api/client';

  interface Props {
    items: HistoryItem[];
  }

  let { items }: Props = $props();
</script>

<div class="card-quiet">
  <p class="section-label mb-1">Log</p>
  <h2 class="font-serif text-lg font-medium text-studio-ink">最近录音</h2>

  {#if items.length === 0}
    <p class="mt-4 text-sm text-studio-muted">暂无记录，完成第一条后会显示在这里。</p>
  {:else}
    <div class="mt-4 hidden overflow-x-auto lg:block">
      <table class="w-full text-left text-xs">
        <thead>
          <tr class="border-b border-studio-border text-studio-muted">
            <th class="pb-2 pr-3 font-medium">时间</th>
            <th class="pb-2 pr-3 font-medium">类别</th>
            <th class="pb-2 pr-3 font-medium">词条</th>
            <th class="pb-2 font-medium">路径</th>
          </tr>
        </thead>
        <tbody>
          {#each items as item}
            <tr class="border-b border-studio-border/50">
              <td class="py-2.5 pr-3 whitespace-nowrap text-studio-muted">{item.time}</td>
              <td class="py-2.5 pr-3 text-studio-ink">{item.category}</td>
              <td class="max-w-[8rem] truncate py-2.5 pr-3 font-medium text-studio-ink">{item.wake_word}</td>
              <td class="py-2.5 font-mono text-[10px] text-studio-muted/80">{item.audio_path}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <ul class="mt-4 space-y-2 lg:hidden">
      {#each items as item}
        <li class="rounded-xl border border-studio-border/70 bg-white px-3 py-2.5 text-xs">
          <p class="font-medium text-studio-ink">{item.wake_word}</p>
          <p class="mt-0.5 text-studio-muted">{item.time} · {item.category}</p>
        </li>
      {/each}
    </ul>
  {/if}
</div>
