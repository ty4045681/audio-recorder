<script lang="ts">
	import { onMount } from 'svelte';
	import { adminApi, type AdminSpeakerItem } from '$lib/api/admin';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import {
		Table,
		TableBody,
		TableCell,
		TableHead,
		TableHeader,
		TableRow
	} from '$lib/components/ui/table/index.js';

	let items = $state<AdminSpeakerItem[]>([]);
	let total = $state(0);
	let search = $state('');
	let loading = $state(true);

	const catKeys = ['positive', 'near_negative', 'incomplete', 'free_speech'];
	const catLabels: Record<string, string> = {
		positive: '正样本',
		near_negative: '近音',
		incomplete: '不完整',
		free_speech: '自由说'
	};

	async function load() {
		loading = true;
		try {
			const res = await adminApi.getSpeakers({
				limit: 100,
				search: search.trim() || undefined
			});
			items = res.items;
			total = res.total;
		} finally {
			loading = false;
		}
	}

	onMount(load);
</script>

<svelte:head><title>说话人</title></svelte:head>

<div class="space-y-4">
	<div class="flex items-center justify-between">
		<h1 class="text-2xl font-semibold">说话人</h1>
		<p class="text-muted-foreground text-sm">共 {total} 人</p>
	</div>

	<Card.Card>
		<Card.CardContent class="flex gap-2 pt-6">
			<Input bind:value={search} placeholder="搜索姓名…" class="max-w-xs" />
			<button
				class="bg-primary text-primary-foreground hover:bg-primary/90 rounded-md px-4 py-2 text-sm"
				onclick={load}
			>
				搜索
			</button>
		</Card.CardContent>
	</Card.Card>

	<Card.Card>
		<Card.CardContent class="pt-6">
			{#if loading}
				<p class="text-muted-foreground text-sm">加载中…</p>
			{:else}
				<Table>
					<TableHeader>
						<TableRow>
							<TableHead>姓名</TableHead>
							<TableHead>性别</TableHead>
							<TableHead>年龄</TableHead>
							<TableHead>环境</TableHead>
							{#each catKeys as cat}
								<TableHead>{catLabels[cat]}</TableHead>
							{/each}
							<TableHead>最近录音</TableHead>
						</TableRow>
					</TableHeader>
					<TableBody>
						{#each items as sp}
							<TableRow>
								<TableCell>
									<a href="/admin/recordings?speaker_id={sp.id}" class="text-primary hover:underline">
										{sp.name}
									</a>
								</TableCell>
								<TableCell>{sp.gender}</TableCell>
								<TableCell>{sp.age}</TableCell>
								<TableCell>{sp.env}</TableCell>
								{#each catKeys as cat}
									<TableCell>
										{sp.progress[cat]?.done ?? 0}/{sp.progress[cat]?.total ?? 0}
									</TableCell>
								{/each}
								<TableCell class="text-muted-foreground text-xs">
									{sp.last_recorded_at?.slice(0, 16) ?? '—'}
								</TableCell>
							</TableRow>
						{/each}
					</TableBody>
				</Table>
			{/if}
		</Card.CardContent>
	</Card.Card>
</div>
