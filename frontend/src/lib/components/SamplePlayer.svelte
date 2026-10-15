<script lang="ts">
  import { t } from '$lib/i18n';

  interface Props {
    src: string | null;
  }

  let { src }: Props = $props();
</script>

{#if src}
  <div class="card-quiet">
    <p class="section-label mb-3">{$t('record.sample.eyebrow')}</p>
    <p class="mb-3 text-sm text-studio-muted">{$t('record.sample.hint')}</p>
    <audio class="w-full accent-studio-accent" controls src={src} preload="metadata"></audio>
  </div>
{/if}
