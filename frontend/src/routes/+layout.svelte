<script lang="ts">
  import '../app.css';
  import { onMount } from 'svelte';
  import { Toaster } from '$lib/components/ui/sonner/index.js';
  import { page } from '$app/stores';
  import { isAdminLoggedIn } from '$lib/stores/auth';
  import { initLocale, locale, setLocale, t } from '$lib/i18n';

  let { children } = $props();

  const isSession = $derived($page.url.pathname.startsWith('/record/session'));
  const isAdmin = $derived($page.url.pathname.startsWith('/admin'));
  const showAdminLink = $derived(isAdminLoggedIn() && !isAdmin);
  const mainClass = $derived(
    isAdmin ? 'w-full min-h-0 flex-1' : 'mx-auto w-full max-w-6xl flex-1 px-4 py-8 page-enter'
  );
  // The console scrolls inside its own pane, so the page itself must not scroll and the header
  // stays put while the pointer sits anywhere, the sidebar included.
  const shellClass = $derived(isAdmin ? 'flex h-screen flex-col overflow-hidden' : 'flex min-h-screen flex-col');

  onMount(() => {
    initLocale();
  });
</script>

<div class={shellClass}>
  <header class="studio-header">
    <div class="mx-auto flex w-full max-w-6xl items-center justify-between px-4 py-3.5">
      <a href="/record" class="group flex items-baseline gap-3">
        <span class="font-serif text-xl font-medium tracking-tight text-white">{$t('app.title')}</span>
        <span class="hidden text-[11px] font-mono uppercase tracking-[0.18em] text-white/45 sm:inline">
          {$t('app.eyebrow')}
        </span>
      </a>
      <div class="flex items-center gap-4">
        {#if showAdminLink}
          <a href="/admin" class="font-mono text-[11px] uppercase tracking-widest text-white/60 hover:text-white">
            {$t('app.admin_link')}
          </a>
        {/if}
        {#if isSession}
          <span class="font-mono text-[11px] uppercase tracking-widest text-white/40">
            {$t('app.recording_badge')}
          </span>
        {/if}
        <div
          class="flex items-center gap-0.5 rounded-full border border-white/10 p-0.5"
          role="group"
          aria-label={$t('locale.switch_label')}
        >
          <button
            type="button"
            class="rounded-full px-2.5 py-1 font-mono text-[11px] uppercase tracking-widest transition {$locale === 'zh'
              ? 'bg-white/15 text-white'
              : 'text-white/45'}"
            onclick={() => setLocale('zh')}
          >
            {$t('locale.zh')}
          </button>
          <button
            type="button"
            class="rounded-full px-2.5 py-1 font-mono text-[11px] uppercase tracking-widest transition {$locale === 'en'
              ? 'bg-white/15 text-white'
              : 'text-white/45'}"
            onclick={() => setLocale('en')}
          >
            {$t('locale.en')}
          </button>
        </div>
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
