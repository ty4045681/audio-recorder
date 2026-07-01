<script lang="ts">
  interface Props {
    src: string | null;
  }

  let { src }: Props = $props();
</script>

{#if src}
  <div class="card">
    <p class="mb-2 text-xs font-medium uppercase tracking-wide text-slate-500">参考示例</p>
    <audio class="w-full" controls src={src} preload="metadata"></audio>
  </div>
{/if}
