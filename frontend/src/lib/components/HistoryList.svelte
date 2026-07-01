<script lang="ts">
  import type { HistoryItem } from '$lib/api/client';

  interface Props {
    items: HistoryItem[];
  }

  let { items }: Props = $props();
</script>

<div class="card">
  <h2 class="mb-3 text-sm font-semibold text-slate-900">最近录音</h2>

  {#if items.length === 0}
    <p class="text-sm text-slate-500">暂无记录</p>
  {:else}
    <div class="hidden overflow-x-auto lg:block">
      <table class="w-full text-left text-xs">
        <thead>
          <tr class="border-b text-slate-500">
            <th class="pb-2 pr-2">时间</th>
            <th class="pb-2 pr-2">类别</th>
            <th class="pb-2 pr-2">词条</th>
            <th class="pb-2">路径</th>
          </tr>
        </thead>
        <tbody>
          {#each items as item}
            <tr class="border-b border-slate-100">
              <td class="py-2 pr-2 whitespace-nowrap">{item.time}</td>
              <td class="py-2 pr-2">{item.category}</td>
              <td class="py-2 pr-2 max-w-[8rem] truncate">{item.wake_word}</td>
              <td class="py-2 font-mono text-[10px] text-slate-500">{item.audio_path}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>

    <ul class="space-y-2 lg:hidden">
      {#each items as item}
        <li class="rounded-lg border border-slate-100 p-3 text-xs">
          <p class="font-medium text-slate-800">{item.wake_word}</p>
          <p class="text-slate-500">{item.time} · {item.category}</p>
        </li>
      {/each}
    </ul>
  {/if}
</div>
