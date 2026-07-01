<script lang="ts">
	import { onMount } from 'svelte';
	import { BarChart } from 'layerchart';
	import { adminApi, fetchAudioBlobUrl, type AdminStatsResponse } from '$lib/api/admin';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';
	import * as Chart from '$lib/components/ui/chart/index.js';
	import {
		Table,
		TableBody,
		TableCell,
		TableHead,
		TableHeader,
		TableRow
	} from '$lib/components/ui/table/index.js';

	let stats = $state<AdminStatsResponse | null>(null);
	let error = $state('');
	let loading = $state(true);
	let audioSrc = $state<string | null>(null);

	const valueChartConfig = {
		value: { label: '数量', color: 'hsl(168 55% 27%)' }
	} satisfies Chart.ChartConfig;

	const valueSeries = [
		{
			key: 'value',
			label: valueChartConfig.value.label,
			color: valueChartConfig.value.color
		}
	];

	onMount(async () => {
		loading = true;
		try {
			stats = await adminApi.getStats();
		} catch (e) {
			error = e instanceof Error ? e.message : '加载失败';
		} finally {
			loading = false;
		}
	});

	const durationData = $derived(
		stats?.qc.duration_histogram.map((b) => ({
			label: `${b.bin_start}-${b.bin_end}`,
			value: b.count
		})) ?? []
	);

	const peakData = $derived(
		stats?.qc.peak_histogram.map((b) => ({
			label: `${b.bin_start}`,
			value: b.count
		})) ?? []
	);

	const rmsData = $derived(
		stats?.qc.rms_histogram.map((b) => ({
			label: `${b.bin_start}`,
			value: b.count
		})) ?? []
	);

	async function preview(id: number) {
		if (audioSrc) URL.revokeObjectURL(audioSrc);
		audioSrc = await fetchAudioBlobUrl(id);
	}
</script>

<svelte:head><title>QC 分析</title></svelte:head>

<div class="space-y-4">
	<h1 class="text-2xl font-semibold">QC 分析</h1>

	{#if loading}
		<p class="text-muted-foreground text-sm">加载中…</p>
	{:else if error}
		<p class="text-destructive text-sm">{error}</p>
	{:else if stats}
		<div class="grid gap-4 lg:grid-cols-3">
			<Card.Card>
				<Card.CardHeader><Card.CardTitle class="text-base">时长分布</Card.CardTitle></Card.CardHeader>
				<Card.CardContent class="h-56">
					<Chart.Container config={valueChartConfig} class="aspect-auto h-full min-h-[180px] w-full">
						<BarChart data={durationData} x="label" axis="x" series={valueSeries}>
							{#snippet tooltip()}
								<Chart.Tooltip />
							{/snippet}
						</BarChart>
					</Chart.Container>
				</Card.CardContent>
			</Card.Card>
			<Card.Card>
				<Card.CardHeader><Card.CardTitle class="text-base">峰值 dBFS</Card.CardTitle></Card.CardHeader>
				<Card.CardContent class="h-56">
					<Chart.Container config={valueChartConfig} class="aspect-auto h-full min-h-[180px] w-full">
						<BarChart data={peakData} x="label" axis="x" series={valueSeries}>
							{#snippet tooltip()}
								<Chart.Tooltip />
							{/snippet}
						</BarChart>
					</Chart.Container>
				</Card.CardContent>
			</Card.Card>
			<Card.Card>
				<Card.CardHeader><Card.CardTitle class="text-base">RMS dBFS</Card.CardTitle></Card.CardHeader>
				<Card.CardContent class="h-56">
					<Chart.Container config={valueChartConfig} class="aspect-auto h-full min-h-[180px] w-full">
						<BarChart data={rmsData} x="label" axis="x" series={valueSeries}>
							{#snippet tooltip()}
								<Chart.Tooltip />
							{/snippet}
						</BarChart>
					</Chart.Container>
				</Card.CardContent>
			</Card.Card>
		</div>

		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">QC 阈值</Card.CardTitle>
			</Card.CardHeader>
			<Card.CardContent class="text-sm">
				<p>峰值上限: {stats.qc.quality_check.peak_dbfs_max} dBFS</p>
				<p>RMS 下限: {stats.qc.quality_check.rms_dbfs_min} dBFS</p>
				<p class="text-muted-foreground mt-2">原始录音总数: {stats.qc.total_originals}</p>
			</Card.CardContent>
		</Card.Card>

		{#if audioSrc}
			<audio src={audioSrc} controls autoplay class="w-full max-w-md"></audio>
		{/if}

		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">边界样本</Card.CardTitle>
				<Card.CardDescription>接近 QC 阈值的录音（最多 100 条）</Card.CardDescription>
			</Card.CardHeader>
			<Card.CardContent>
				<Table>
					<TableHeader>
						<TableRow>
							<TableHead>时间</TableHead>
							<TableHead>类别</TableHead>
							<TableHead>词条</TableHead>
							<TableHead>时长</TableHead>
							<TableHead>峰值</TableHead>
							<TableHead>RMS</TableHead>
							<TableHead></TableHead>
						</TableRow>
					</TableHeader>
					<TableBody>
						{#each stats.qc.boundary_samples as row}
							<TableRow>
								<TableCell class="text-xs">{row.recorded_at.slice(0, 16)}</TableCell>
								<TableCell>{row.category}</TableCell>
								<TableCell>{row.wake_word}</TableCell>
								<TableCell>{row.duration.toFixed(2)}s</TableCell>
								<TableCell>{row.peak_dbfs.toFixed(1)}</TableCell>
								<TableCell>{row.rms_dbfs.toFixed(1)}</TableCell>
								<TableCell>
									<Button size="sm" variant="outline" onclick={() => preview(row.id)}>试听</Button>
								</TableCell>
							</TableRow>
						{/each}
					</TableBody>
				</Table>
			</Card.CardContent>
		</Card.Card>
	{/if}
</div>
