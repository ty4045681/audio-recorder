<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { toast } from 'svelte-sonner';
	import {
		adminApi,
		exportZipUrl,
		triggerDownload,
		triggerUrlDownload,
		type ExportCountResponse,
		type TaskSummary
	} from '$lib/api/admin';
	import { locale, t, type MessageKey } from '$lib/i18n';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Select } from '$lib/components/ui/select/index.js';

	const CATEGORY_IDS = ['positive', 'near_negative', 'incomplete', 'free_speech'];

	let category = $state('');
	let taskId = $state('');
	let speakerId = $state('');
	let originalsOnly = $state(false);
	let includeCsv = $state(true);
	let dateFrom = $state('');
	let dateTo = $state('');
	let loadingCsv = $state(false);
	let loadingZip = $state(false);
	let countLoading = $state(false);
	let count = $state<ExportCountResponse | null>(null);
	let tasks = $state<TaskSummary[]>([]);

	const categoryItems = $derived(
		CATEGORY_IDS.map((id) => ({ value: id, label: $t(`category.${id}` as MessageKey) }))
	);

	const taskItems = $derived(tasks.map((task) => ({ value: String(task.id), label: task.title })));

	function sharedFilters() {
		return {
			category: category || undefined,
			task_id: taskId ? Number(taskId) : undefined,
			speaker_id: speakerId ? Number(speakerId) : undefined,
			originals_only: originalsOnly || undefined,
			date_from: dateFrom || undefined,
			date_to: dateTo || undefined
		};
	}

	function csvFilters() {
		return {
			...sharedFilters(),
			is_original: originalsOnly ? true : undefined
		};
	}

	async function refreshCount() {
		countLoading = true;
		try {
			count = await adminApi.getExportCount(sharedFilters());
		} catch (e) {
			count = null;
			toast.error(e instanceof Error ? e.message : $t('admin.export.count_failed'));
		} finally {
			countLoading = false;
		}
	}

	$effect(() => {
		category;
		taskId;
		speakerId;
		originalsOnly;
		dateFrom;
		dateTo;
		void refreshCount();
	});

	onMount(async () => {
		try {
			tasks = (await adminApi.getTasks()).items;
		} catch (e) {
			toast.error(e instanceof Error ? e.message : $t('admin.common.load_failed'));
		}
		const fromUrl = $page.url.searchParams.get('task_id');
		if (fromUrl && tasks.some((task) => String(task.id) === fromUrl)) taskId = fromUrl;
	});

	async function downloadCsv() {
		loadingCsv = true;
		try {
			const blob = await adminApi.downloadCsv(csvFilters());
			triggerDownload(blob, 'recording-info.csv');
			toast.success($t('admin.export.csv_done'));
		} catch (e) {
			toast.error(e instanceof Error ? e.message : $t('admin.export.csv_failed'));
		} finally {
			loadingCsv = false;
		}
	}

	async function downloadZip() {
		loadingZip = true;
		try {
			const { ticket } = await adminApi.createExportTicket();
			triggerUrlDownload(exportZipUrl(sharedFilters(), ticket));
			toast.success($t('admin.export.zip_started'));
		} catch (e) {
			toast.error(e instanceof Error ? e.message : $t('admin.export.zip_failed'));
		} finally {
			loadingZip = false;
		}
	}

	function formatCount(n: number | undefined) {
		return n === undefined ? '—' : n.toLocaleString($locale === 'zh' ? 'zh-CN' : 'en-US');
	}
</script>

<svelte:head><title>{$t('admin.export.title')}</title></svelte:head>

<div class="space-y-4">
	<h1 class="text-2xl font-semibold">{$t('admin.export.title')}</h1>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardTitle class="text-base">{$t('admin.export.filters')}</Card.CardTitle>
			<Card.CardDescription>{$t('admin.export.filters_hint')}</Card.CardDescription>
		</Card.CardHeader>
		<Card.CardContent class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
			<Select
				bind:value={category}
				items={categoryItems}
				placeholder={$t('admin.common.all_categories')}
			/>
			<Select bind:value={taskId} items={taskItems} placeholder={$t('admin.export.all_tasks')} />
			<Input
				bind:value={speakerId}
				placeholder={$t('admin.common.speaker_id')}
				type="number"
			/>
			<Input bind:value={dateFrom} type="date" />
			<Input bind:value={dateTo} type="date" />
			<label class="flex items-center gap-2 text-sm">
				<input type="checkbox" bind:checked={originalsOnly} />
				{$t('admin.export.originals_only')}
			</label>
		</Card.CardContent>
	</Card.Card>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardTitle class="text-base">{$t('admin.export.count_title')}</Card.CardTitle>
		</Card.CardHeader>
		<Card.CardContent class="space-y-2 text-sm">
			{#if countLoading}
				<p class="text-muted-foreground">{$t('admin.export.counting')}</p>
			{:else if count}
				<p class="tabular-nums">
					{$t('admin.export.count', { total: formatCount(count.total) })}
				</p>
				{#if count.total === 0}
					<p class="text-muted-foreground">{$t('admin.export.no_match')}</p>
				{/if}
			{:else}
				<p class="text-muted-foreground">{$t('admin.export.count_failed')}</p>
			{/if}
		</Card.CardContent>
	</Card.Card>

	<div class="grid gap-4 lg:grid-cols-2">
		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">{$t('admin.export.csv_title')}</Card.CardTitle>
				<Card.CardDescription>{$t('admin.export.csv_hint')}</Card.CardDescription>
			</Card.CardHeader>
			<Card.CardContent class="space-y-4">
				<ul class="text-muted-foreground list-disc space-y-1 ps-5 text-sm">
					<li>
						{$t('admin.export.csv_limit', { limit: formatCount(count?.csv_limit ?? 100_000) })}
					</li>
					{#if count?.csv_truncated}
						<li class="text-amber-700">
							{$t('admin.export.csv_truncated', {
								total: formatCount(count.total),
								rows: formatCount(count.csv_export_rows)
							})}
						</li>
					{:else if count}
						<li>
							{$t('admin.export.csv_rows', { rows: formatCount(count.csv_export_rows) })}
						</li>
					{/if}
				</ul>
				<Button
					onclick={downloadCsv}
					disabled={loadingCsv || countLoading || !count || count.total === 0}
				>
					{loadingCsv ? $t('admin.export.csv_building') : $t('admin.export.csv_download')}
				</Button>
			</Card.CardContent>
		</Card.Card>

		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">{$t('admin.export.zip_title')}</Card.CardTitle>
				<Card.CardDescription>{$t('admin.export.zip_hint')}</Card.CardDescription>
			</Card.CardHeader>
			<Card.CardContent class="space-y-4">
				<ul class="text-muted-foreground list-disc space-y-1 ps-5 text-sm">
					<li>{$t('admin.export.zip_no_limit')}</li>
					{#if count}
						<li>{$t('admin.export.zip_files', { total: formatCount(count.total) })}</li>
					{/if}
					<li>{$t('admin.export.zip_include_csv')}</li>
				</ul>
				<label class="flex items-center gap-2 text-sm">
					<input type="checkbox" bind:checked={includeCsv} />
					{$t('admin.export.zip_include_csv_label')}
				</label>
				<Button
					variant="secondary"
					onclick={downloadZip}
					disabled={loadingZip || countLoading || !count || count.total === 0}
				>
					{loadingZip ? $t('admin.export.zip_packaging') : $t('admin.export.zip_download')}
				</Button>
			</Card.CardContent>
		</Card.Card>
	</div>
</div>
