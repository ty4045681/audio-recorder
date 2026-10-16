<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { get } from 'svelte/store';
	import { page } from '$app/stores';
	import { adminApi, fetchAudioBlobUrl, type AdminRecordingItem } from '$lib/api/admin';
	import { t, type MessageKey } from '$lib/i18n';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Select } from '$lib/components/ui/select/index.js';
	import { Checkbox } from '$lib/components/ui/checkbox/index.js';
	import { Badge } from '$lib/components/ui/badge/index.js';
	import TaskFilterBanner from '$lib/components/TaskFilterBanner.svelte';
	import { taskScope } from '$lib/stores/taskScope';
	import {
		Table,
		TableBody,
		TableCell,
		TableHead,
		TableHeader,
		TableRow
	} from '$lib/components/ui/table/index.js';

	const CATEGORY_IDS = ['positive', 'near_negative', 'incomplete', 'free_speech'];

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

	const categoryItems = $derived(
		CATEGORY_IDS.map((id) => ({ value: id, label: $t(`category.${id}` as MessageKey) }))
	);

	const catLabel = (id: string) => $t(`category.${id}` as MessageKey);

	async function load(taskId: number | null = get(taskScope)) {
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
				date_to: dateTo || undefined,
				task_id: taskId ?? undefined
			});
			items = res.items;
			total = res.total;
		} finally {
			loading = false;
		}
	}

	$effect(() => {
		const taskId = $taskScope;
		offset = 0;
		untrack(() => void load(taskId));
	});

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

<svelte:head><title>{$t('admin.recordings.title')}</title></svelte:head>

<div class="space-y-4">
	<TaskFilterBanner />
	<h1 class="text-2xl font-semibold">{$t('admin.recordings.title')}</h1>

	<Card.Card>
		<Card.CardContent class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
			<Select
				bind:value={category}
				items={categoryItems}
				placeholder={$t('admin.common.all_categories')}
			/>
			<Input
				bind:value={speakerId}
				placeholder={$t('admin.common.speaker_id')}
				type="number"
			/>
			<Input bind:value={wakeWord} placeholder={$t('admin.recordings.wake_word')} />
			<Input bind:value={dateFrom} type="date" />
			<Input bind:value={dateTo} type="date" />
			<Checkbox bind:checked={originalsOnly} label={$t('admin.recordings.originals_only')} />
			<Button onclick={() => { offset = 0; load(); }}>{$t('admin.recordings.filter')}</Button>
		</Card.CardContent>
	</Card.Card>

	{#if audioSrc}
		<audio src={audioSrc} controls autoplay class="w-full max-w-md"></audio>
	{/if}

	<Card.Card>
		<Card.CardContent>
			{#if loading}
				<p class="text-muted-foreground text-sm">{$t('app.loading')}</p>
			{:else}
				<Table>
					<TableHeader>
						<TableRow>
							<TableHead>{$t('admin.col.time')}</TableHead>
							<TableHead>{$t('admin.col.speaker')}</TableHead>
							<TableHead>{$t('admin.col.category')}</TableHead>
							<TableHead>{$t('admin.col.word')}</TableHead>
							<TableHead>{$t('admin.col.type')}</TableHead>
							<TableHead>{$t('admin.col.duration')}</TableHead>
							<TableHead>{$t('admin.col.peak')}</TableHead>
							<TableHead></TableHead>
						</TableRow>
					</TableHeader>
					<TableBody>
						{#each items as rec}
							<TableRow>
								<TableCell class="text-xs">{rec.recorded_at.slice(0, 16)}</TableCell>
								<TableCell>{rec.speaker_name}</TableCell>
								<TableCell>{catLabel(rec.category)}</TableCell>
								<TableCell dir="auto">{rec.wake_word}</TableCell>
								<TableCell>
									<Badge variant={rec.is_original ? 'default' : 'secondary'}>
										{rec.is_original ? $t('admin.common.original') : rec.aug_type}
									</Badge>
								</TableCell>
								<TableCell>{rec.duration.toFixed(2)}s</TableCell>
								<TableCell>{rec.peak_dbfs.toFixed(1)}</TableCell>
								<TableCell>
									<Button size="sm" variant="outline" onclick={() => play(rec)}>
										{playingId === rec.id ? $t('admin.common.playing') : $t('admin.common.play')}
									</Button>
								</TableCell>
							</TableRow>
						{/each}
					</TableBody>
				</Table>
				<div class="mt-4 flex items-center justify-between text-sm">
					<span class="text-muted-foreground">{offset + 1}–{Math.min(offset + limit, total)} / {total}</span>
					<div class="flex gap-2">
						<Button variant="outline" size="sm" disabled={offset === 0} onclick={prevPage}>
							{$t('admin.recordings.prev')}
						</Button>
						<Button variant="outline" size="sm" disabled={offset + limit >= total} onclick={nextPage}>
							{$t('admin.recordings.next')}
						</Button>
					</div>
				</div>
			{/if}
		</Card.CardContent>
	</Card.Card>
</div>
