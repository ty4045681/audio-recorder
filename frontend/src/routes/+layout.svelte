<script lang="ts">
  import '../app.css';
  import { Toaster } from '$lib/components/ui/sonner/index.js';
  import { page } from '$app/stores';
  import { isAdminLoggedIn } from '$lib/stores/auth';

  let { children } = $props();

  const isSession = $derived($page.url.pathname.startsWith('/record/session'));
  const isAdmin = $derived($page.url.pathname.startsWith('/admin'));
  const showAdminLink = $derived(isAdminLoggedIn() && !isAdmin);
  const mainClass = $derived(isAdmin ? 'w-full flex-1' : 'mx-auto w-full max-w-6xl flex-1 px-4 py-8 page-enter');
</script>

<div class="flex min-h-screen flex-col">
  <header class="studio-header">
    <div class="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-3.5">
      <a href="/record" class="group flex items-baseline gap-3">
        <span class="font-serif text-xl font-medium tracking-tight text-white">KWS 采集</span>
        <span class="hidden text-[11px] font-mono uppercase tracking-[0.18em] text-white/45 sm:inline">
          voice studio
        </span>
      </a>
      <div class="flex items-center gap-4">
        {#if showAdminLink}
          <a href="/admin" class="font-mono text-[11px] uppercase tracking-widest text-white/60 hover:text-white">
            管理
          </a>
        {/if}
        {#if isSession}
          <span class="font-mono text-[11px] uppercase tracking-widest text-white/40">录制中</span>
        {/if}
      </div>
    </div>
  </header>

  <main class={mainClass}>
    {@render children()}
  </main>
</div>

<Toaster richColors closeButton position="top-center" />

<style>
  :global(a) {
    text-decoration: none;
  }
</style>
