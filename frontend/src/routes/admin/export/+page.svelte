<script lang="ts">
	import { toast } from 'svelte-sonner';
	import { adminApi, triggerDownload, type ExportCountResponse } from '$lib/api/admin';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Select } from '$lib/components/ui/select/index.js';

	let category = $state('');
	let speakerId = $state('');
	let originalsOnly = $state(false);
	let includeCsv = $state(true);
	let dateFrom = $state('');
	let dateTo = $state('');
	let loadingCsv = $state(false);
	let loadingZip = $state(false);
	let countLoading = $state(false);
	let count = $state<ExportCountResponse | null>(null);

	const categoryItems = [
		{ value: 'positive', label: '正样本' },
		{ value: 'near_negative', label: '近音负样本' },
		{ value: 'incomplete', label: '不完整' },
		{ value: 'free_speech', label: '自由说话' }
	];

	function sharedFilters() {
		return {
			category: category || undefined,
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

	function zipFilters() {
		return {
			...sharedFilters(),
			include_csv: includeCsv || undefined
		};
	}

	async function refreshCount() {
		countLoading = true;
		try {
			count = await adminApi.getExportCount(sharedFilters());
		} catch (e) {
			count = null;
			toast.error(e instanceof Error ? e.message : '无法获取预估数量');
		} finally {
			countLoading = false;
		}
	}

	$effect(() => {
		category;
		speakerId;
		originalsOnly;
		dateFrom;
		dateTo;
		void refreshCount();
	});

	async function downloadCsv() {
		loadingCsv = true;
		try {
			const blob = await adminApi.downloadCsv(csvFilters());
			triggerDownload(blob, 'recording-info.csv');
			toast.success('CSV 下载完成');
		} catch (e) {
			toast.error(e instanceof Error ? e.message : 'CSV 导出失败');
		} finally {
			loadingCsv = false;
		}
	}

	async function downloadZip() {
		loadingZip = true;
		try {
			const blob = await adminApi.downloadZip(zipFilters());
			triggerDownload(blob, 'recordings.zip');
			toast.success('ZIP 下载完成');
		} catch (e) {
			toast.error(e instanceof Error ? e.message : 'ZIP 导出失败');
		} finally {
			loadingZip = false;
		}
	}

	function formatCount(n: number | undefined) {
		return n === undefined ? '—' : n.toLocaleString('zh-CN');
	}
</script>

<svelte:head><title>导出中心</title></svelte:head>

<div class="space-y-4">
	<h1 class="text-2xl font-semibold">导出中心</h1>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardTitle class="text-base">筛选条件</Card.CardTitle>
			<Card.CardDescription>调整范围后，下方会显示匹配的录音数量</Card.CardDescription>
		</Card.CardHeader>
		<Card.CardContent class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
			<Select bind:value={category} items={categoryItems} placeholder="全部类别" />
			<Input bind:value={speakerId} placeholder="说话人 ID" type="number" />
			<Input bind:value={dateFrom} type="date" />
			<Input bind:value={dateTo} type="date" />
			<label class="flex items-center gap-2 text-sm">
				<input type="checkbox" bind:checked={originalsOnly} />
				仅原始录音
			</label>
		</Card.CardContent>
	</Card.Card>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardTitle class="text-base">预估数量</Card.CardTitle>
		</Card.CardHeader>
		<Card.CardContent class="space-y-2 text-sm">
			{#if countLoading}
				<p class="text-muted-foreground">计算中…</p>
			{:else if count}
				<p>
					当前筛选匹配
					<span class="font-semibold tabular-nums">{formatCount(count.total)}</span>
					条录音记录
				</p>
				{#if count.total === 0}
					<p class="text-muted-foreground">没有匹配的记录，请调整筛选条件。</p>
				{/if}
			{:else}
				<p class="text-muted-foreground">无法获取数量</p>
			{/if}
		</Card.CardContent>
	</Card.Card>

	<div class="grid gap-4 lg:grid-cols-2">
		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">CSV 元数据</Card.CardTitle>
				<Card.CardDescription>
					导出录音索引表（路径、时长、QC 指标等），不含音频文件本身。
				</Card.CardDescription>
			</Card.CardHeader>
			<Card.CardContent class="space-y-4">
				<ul class="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
					<li>单次最多导出 {formatCount(count?.csv_limit ?? 100_000)} 条</li>
					{#if count?.csv_truncated}
						<li class="text-amber-700">
							当前匹配 {formatCount(count.total)} 条，CSV 将只导出前
							{formatCount(count.csv_export_rows)} 条，请缩小筛选范围后分批导出
						</li>
					{:else if count}
						<li>本次将导出 {formatCount(count.csv_export_rows)} 条</li>
					{/if}
				</ul>
				<Button
					onclick={downloadCsv}
					disabled={loadingCsv || countLoading || !count || count.total === 0}
				>
					{loadingCsv ? '生成中…' : '下载 CSV'}
				</Button>
			</Card.CardContent>
		</Card.Card>

		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">ZIP 音频包</Card.CardTitle>
				<Card.CardDescription>
					流式打包 WAV 文件，数量不限；大型导出可能需要较长时间，请保持页面开启。
				</Card.CardDescription>
			</Card.CardHeader>
			<Card.CardContent class="space-y-4">
				<ul class="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
					<li>无文件数量上限，按当前筛选打包全部匹配文件</li>
					{#if count}
						<li>本次将打包 {formatCount(count.total)} 个音频文件</li>
					{/if}
					<li>勾选「附带 CSV」时，ZIP 内包含完整索引（不受 CSV 单次上限影响）</li>
				</ul>
				<label class="flex items-center gap-2 text-sm">
					<input type="checkbox" bind:checked={includeCsv} />
					ZIP 内附带 CSV
				</label>
				<Button
					variant="secondary"
					onclick={downloadZip}
					disabled={loadingZip || countLoading || !count || count.total === 0}
				>
					{loadingZip ? '打包中…' : '下载 ZIP'}
				</Button>
			</Card.CardContent>
		</Card.Card>
	</div>
</div>
