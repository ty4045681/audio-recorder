<script lang="ts">
	import { page } from '$app/stores';
	import { clearAdminToken } from '$lib/stores/auth';
	import { goto } from '$app/navigation';
	import { Button } from '$lib/components/ui/button/index.js';

	let { children } = $props();

	const nav = [
		{ href: '/admin', label: 'Dashboard' },
		{ href: '/admin/speakers', label: '说话人' },
		{ href: '/admin/recordings', label: '录音' },
		{ href: '/admin/export', label: '导出' },
		{ href: '/admin/config', label: '配置' },
		{ href: '/admin/qc', label: 'QC 分析' }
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
		<aside class="bg-card w-56 shrink-0 border-r p-4">
			<div class="mb-8">
				<p class="text-lg font-semibold">KWS Admin</p>
				<p class="text-muted-foreground text-xs">管理控制台</p>
			</div>
			<nav class="space-y-1">
				{#each nav as item}
					<a
						href={item.href}
						class="hover:bg-accent block rounded-md px-3 py-2 text-sm {$page.url.pathname === item.href
							? 'bg-accent font-medium'
							: ''}"
					>
						{item.label}
					</a>
				{/each}
			</nav>
			<div class="mt-8">
				<Button variant="outline" size="sm" class="w-full" onclick={logout}>退出登录</Button>
			</div>
		</aside>
		<main class="flex-1 overflow-auto p-6">
			{@render children()}
		</main>
	</div>
{/if}
