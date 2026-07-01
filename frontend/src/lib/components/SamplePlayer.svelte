<script lang="ts">
  interface Props {
    src: string | null;
  }

  let { src }: Props = $props();
</script>

{#if src}
  <div class="card-quiet">
    <p class="section-label mb-3">Reference</p>
    <p class="mb-3 text-sm text-studio-muted">参考示例，可先听一遍再开始录音。</p>
    <audio class="w-full accent-studio-accent" controls src={src} preload="metadata"></audio>
  </div>
{/if}
