<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';

  onMount(() => {
    goto('/record');
  });
</script>

<p class="py-16 text-center text-sm text-studio-muted">跳转中…</p>
