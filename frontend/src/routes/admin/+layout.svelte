<script lang="ts">
	import { page } from '$app/stores';
	import { clearAdminToken } from '$lib/stores/auth';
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

	function logout() {
		clearAdminToken();
		goto('/admin/login');
	}
</script>

{#if isLogin}
	{@render children()}
{:else}
	<div class="flex min-h-screen bg-muted/30">
		<aside class="bg-card w-56 shrink-0 border-e p-4">
			<div class="mb-8">
				<p class="text-lg font-semibold">{$t('admin.brand')}</p>
				<p class="text-muted-foreground text-xs">{$t('admin.title')}</p>
			</div>
			<nav class="space-y-1">
				{#each nav as item}
					<a
						href={item.href}
						class="hover:bg-accent block rounded-md px-3 py-2 text-sm {$page.url.pathname === item.href
							? 'bg-accent font-medium'
							: ''}"
					>
						{$t(item.key)}
					</a>
				{/each}
			</nav>
			<div class="mt-8">
				<Button variant="outline" size="sm" class="w-full" onclick={logout}>
					{$t('admin.logout')}
				</Button>
			</div>
		</aside>
		<main class="flex-1 overflow-auto p-6">
			{@render children()}
		</main>
	</div>
{/if}
