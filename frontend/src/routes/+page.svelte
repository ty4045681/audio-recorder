<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';

  onMount(() => {
    goto('/record');
  });
</script>

<p class="text-center text-sm text-slate-500">跳转中…</p>
