<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { clearAdminToken } from '$lib/stores/auth';
	import { initTaskScope, taskHref, taskScope } from '$lib/stores/taskScope';
	import { goto } from '$app/navigation';
	import { Button } from '$lib/components/ui/button/index.js';
	import { t, type MessageKey } from '$lib/i18n';

	let { children } = $props();

	const nav: { href: string; key: MessageKey }[] = [
		{ href: '/admin', key: 'admin.nav.dashboard' },
		{ href: '/admin/speakers', key: 'admin.nav.speakers' },
		{ href: '/admin/recordings', key: 'admin.nav.recordings' },
		{ href: '/admin/tasks', key: 'admin.nav.tasks' },
		{ href: '/admin/export', key: 'admin.nav.export' },
		{ href: '/admin/config', key: 'admin.nav.settings' },
		{ href: '/admin/qc', key: 'admin.nav.qc' }
	];

	const isLogin = $derived($page.url.pathname === '/admin/login');

	onMount(() => {
		if (!isLogin) initTaskScope();
	});

	function logout() {
		clearAdminToken();
		goto('/admin/login');
	}
</script>

{#if isLogin}
	{@render children()}
{:else}
	<!-- h-screen with overflow-hidden, so the document never scrolls and the pointer can rest over
	     the sidebar without the page moving under it. Only the nav and the content scroll. -->
	<div class="bg-muted/30 flex h-full overflow-hidden">
		<aside class="bg-card flex w-56 shrink-0 flex-col border-e">
			<div class="shrink-0 px-4 pt-5 pb-4">
				<p class="text-lg leading-tight font-semibold">{$t('admin.brand')}</p>
				<p class="text-muted-foreground mt-0.5 text-xs">{$t('admin.title')}</p>
			</div>
			<nav class="min-h-0 flex-1 space-y-0.5 overflow-y-auto px-2.5 pb-3">
				{#each nav as item}
					<a
						href={taskHref(item.href, $taskScope)}
						class="hover:bg-accent block rounded-md px-2.5 py-1.5 text-sm transition-colors {$page.url.pathname ===
						item.href
							? 'bg-accent font-medium'
							: 'text-muted-foreground hover:text-foreground'}"
					>
						{$t(item.key)}
					</a>
				{/each}
			</nav>
			<div class="shrink-0 border-t p-3">
				<Button variant="outline" size="sm" class="w-full" onclick={logout}>
					{$t('admin.logout')}
				</Button>
			</div>
		</aside>
		<main class="min-w-0 flex-1 overflow-y-auto">
			<div class="mx-auto w-full max-w-[1400px] px-6 py-5">
				{@render children()}
			</div>
		</main>
	</div>
{/if}
