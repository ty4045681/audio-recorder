<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { adminApi } from '$lib/api/admin';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';

	let content = $state('');
	let path = $state('');
	let loading = $state(true);
	let saving = $state(false);

	onMount(async () => {
		try {
			const res = await adminApi.getConfigRaw();
			content = res.content;
			path = res.path;
		} catch (e) {
			toast.error(String(e));
		} finally {
			loading = false;
		}
	});

	async function save() {
		saving = true;
		try {
			const res = await adminApi.putConfigRaw(content);
			content = res.content;
			toast.success('配置已保存（自动备份到 config/backups/）');
		} catch (e) {
			toast.error(String(e));
		} finally {
			saving = false;
		}
	}
</script>

<svelte:head><title>配置编辑</title></svelte:head>

<div class="space-y-4">
	<div class="flex items-center justify-between">
		<h1 class="text-2xl font-semibold">配置编辑</h1>
		<Button onclick={save} disabled={saving || loading}>{saving ? '保存中…' : '保存'}</Button>
	</div>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardDescription>{path}</Card.CardDescription>
		</Card.CardHeader>
		<Card.CardContent>
			{#if loading}
				<p class="text-muted-foreground text-sm">加载中…</p>
			{:else}
				<textarea
					bind:value={content}
					class="border-input bg-background min-h-[480px] w-full rounded-md border p-3 font-mono text-xs leading-relaxed"
					spellcheck="false"
				></textarea>
			{/if}
		</Card.CardContent>
	</Card.Card>
</div>
