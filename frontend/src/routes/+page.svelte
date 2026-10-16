<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { t } from '$lib/i18n';

  onMount(() => {
    goto('/record');
  });
</script>

<p class="py-16 text-center text-sm text-studio-muted">{$t('record.redirecting')}</p>
