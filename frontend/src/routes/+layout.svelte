<script lang="ts">
  import '../app.css';
  import { Toaster } from '$lib/components/ui/sonner/index.js';

  let { children } = $props();
</script>

<div class="min-h-screen">
  <header class="border-b border-slate-200 bg-white">
    <div class="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
      <a href="/record" class="text-lg font-semibold text-slate-900">KWS 采集平台</a>
      <span class="text-xs text-slate-500">Phase 1 · Svelte + FastAPI</span>
    </div>
  </header>
  <main class="mx-auto max-w-6xl px-4 py-8">
    {@render children()}
  </main>
</div>

<Toaster richColors closeButton position="top-center" />

<style>
  :global(a) {
    text-decoration: none;
  }
</style>
