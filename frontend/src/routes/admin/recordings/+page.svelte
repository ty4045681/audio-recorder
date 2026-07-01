<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { adminApi, fetchAudioBlobUrl, type AdminRecordingItem } from '$lib/api/admin';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Select } from '$lib/components/ui/select/index.js';
	import { Badge } from '$lib/components/ui/badge/index.js';
	import {
		Table,
		TableBody,
		TableCell,
		TableHead,
		TableHeader,
		TableRow
	} from '$lib/components/ui/table/index.js';

	let items = $state<AdminRecordingItem[]>([]);
	let total = $state(0);
	let offset = $state(0);
	let loading = $state(true);
	let audioSrc = $state<string | null>(null);
	let playingId = $state<number | null>(null);

	const limit = 30;

	let category = $state('');
	let speakerId = $state('');
	let wakeWord = $state('');
	let originalsOnly = $state(false);
	let dateFrom = $state('');
	let dateTo = $state('');

	const categoryItems = [
		{ value: 'positive', label: '正样本' },
		{ value: 'near_negative', label: '近音负样本' },
		{ value: 'incomplete', label: '不完整' },
		{ value: 'free_speech', label: '自由说话' }
	];

	async function load() {
		loading = true;
		try {
			const res = await adminApi.getRecordings({
				offset,
				limit,
				category: category || undefined,
				speaker_id: speakerId ? Number(speakerId) : undefined,
				wake_word: wakeWord.trim() || undefined,
				is_original: originalsOnly ? true : undefined,
				date_from: dateFrom || undefined,
				date_to: dateTo || undefined
			});
			items = res.items;
			total = res.total;
		} finally {
			loading = false;
		}
	}

	async function play(rec: AdminRecordingItem) {
		if (audioSrc) URL.revokeObjectURL(audioSrc);
		audioSrc = await fetchAudioBlobUrl(rec.id);
		playingId = rec.id;
	}

	onMount(() => {
		const q = $page.url.searchParams.get('speaker_id');
		if (q) speakerId = q;
		load();
	});

	function prevPage() {
		offset = Math.max(0, offset - limit);
		load();
	}

	function nextPage() {
		if (offset + limit < total) {
			offset += limit;
			load();
		}
	}
</script>

<svelte:head><title>录音检索</title></svelte:head>

<div class="space-y-4">
	<h1 class="text-2xl font-semibold">录音检索</h1>

	<Card.Card>
		<Card.CardContent class="grid gap-3 pt-6 sm:grid-cols-2 lg:grid-cols-4">
			<Select bind:value={category} items={categoryItems} placeholder="全部类别" />
			<Input bind:value={speakerId} placeholder="说话人 ID" type="number" />
			<Input bind:value={wakeWord} placeholder="唤醒词" />
			<Input bind:value={dateFrom} type="date" />
			<Input bind:value={dateTo} type="date" />
			<label class="flex items-center gap-2 text-sm">
				<input type="checkbox" bind:checked={originalsOnly} />
				仅原始
			</label>
			<Button onclick={() => { offset = 0; load(); }}>筛选</Button>
		</Card.CardContent>
	</Card.Card>

	{#if audioSrc}
		<audio src={audioSrc} controls autoplay class="w-full max-w-md"></audio>
	{/if}

	<Card.Card>
		<Card.CardContent class="pt-6">
			{#if loading}
				<p class="text-muted-foreground text-sm">加载中…</p>
			{:else}
				<Table>
					<TableHeader>
						<TableRow>
							<TableHead>时间</TableHead>
							<TableHead>说话人</TableHead>
							<TableHead>类别</TableHead>
							<TableHead>词条</TableHead>
							<TableHead>类型</TableHead>
							<TableHead>时长</TableHead>
							<TableHead>峰值</TableHead>
							<TableHead></TableHead>
						</TableRow>
					</TableHeader>
					<TableBody>
						{#each items as rec}
							<TableRow>
								<TableCell class="text-xs">{rec.recorded_at.slice(0, 16)}</TableCell>
								<TableCell>{rec.speaker_name}</TableCell>
								<TableCell>{rec.category}</TableCell>
								<TableCell>{rec.wake_word}</TableCell>
								<TableCell>
									<Badge variant={rec.is_original ? 'default' : 'secondary'}>
										{rec.is_original ? '原始' : rec.aug_type}
									</Badge>
								</TableCell>
								<TableCell>{rec.duration.toFixed(2)}s</TableCell>
								<TableCell>{rec.peak_dbfs.toFixed(1)}</TableCell>
								<TableCell>
									<Button size="sm" variant="outline" onclick={() => play(rec)}>
										{playingId === rec.id ? '播放中' : '试听'}
									</Button>
								</TableCell>
							</TableRow>
						{/each}
					</TableBody>
				</Table>
				<div class="mt-4 flex items-center justify-between text-sm">
					<span class="text-muted-foreground">{offset + 1}–{Math.min(offset + limit, total)} / {total}</span>
					<div class="flex gap-2">
						<Button variant="outline" size="sm" disabled={offset === 0} onclick={prevPage}>上一页</Button>
						<Button variant="outline" size="sm" disabled={offset + limit >= total} onclick={nextPage}>
							下一页
						</Button>
					</div>
				</div>
			{/if}
		</Card.CardContent>
	</Card.Card>
</div>
