<script lang="ts">
	import { untrack } from 'svelte';
	import { BarChart, defaultChartPadding } from 'layerchart';
	import { adminApi, fetchAudioBlobUrl, type AdminStatsResponse } from '$lib/api/admin';
	import { directionFor, locale, t, type MessageKey } from '$lib/i18n';
	import TaskFilterBanner from '$lib/components/TaskFilterBanner.svelte';
	import { taskScope } from '$lib/stores/taskScope';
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

	const catLabel = (id: string) => $t(`category.${id}` as MessageKey);

	/** LayerChart places its y-axis on the physical left unless told otherwise. */
	const rtl = $derived(directionFor($locale) === 'rtl');
	const yAxisPlacement = $derived<'left' | 'right'>(rtl ? 'right' : 'left');

	const valueConfig = $derived({
		value: { label: $t('admin.chart.count'), color: Chart.ink.lead }
	} satisfies Chart.ChartConfig);

	const valueSeries = $derived([
		{
			key: 'value',
			label: valueConfig.value.label,
			color: valueConfig.value.color
		}
	]);

	/** Room under the plot for the tick labels and the unit label that follows them. */
	const histogramPadding = $derived({ ...defaultChartPadding(), bottom: 36 });

	const secondsProps = $derived(
		Chart.barProps(
			Chart.plainAxis({ label: $t('admin.chart.axis_seconds'), labelPlacement: 'end' as const }),
			Chart.gridAxis({ placement: yAxisPlacement })
		)
	);

	const dbfsProps = $derived(
		Chart.barProps(
			Chart.plainAxis({ label: $t('admin.chart.axis_dbfs'), labelPlacement: 'end' as const }),
			Chart.gridAxis({ placement: yAxisPlacement })
		)
	);

	async function load(taskId: number | null) {
		loading = true;
		try {
			stats = await adminApi.getStats({ task_id: taskId ?? undefined });
			error = '';
		} catch (e) {
			error = e instanceof Error ? e.message : $t('admin.common.load_failed');
		} finally {
			loading = false;
		}
	}

	$effect(() => {
		const taskId = $taskScope;
		untrack(() => void load(taskId));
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

<svelte:head><title>{$t('admin.qc.title')}</title></svelte:head>

<div class="space-y-4">
	<TaskFilterBanner />

	<h1 class="text-2xl font-semibold">{$t('admin.qc.title')}</h1>

	{#if loading}
		<p class="text-muted-foreground text-sm">{$t('app.loading')}</p>
	{:else if error}
		<p class="text-destructive text-sm">{error}</p>
	{:else if stats}
		<div class="grid gap-4 lg:grid-cols-3">
			<Card.Card>
				<Card.CardHeader>
					<Card.CardTitle class="text-base">{$t('admin.chart.duration_hist')}</Card.CardTitle>
				</Card.CardHeader>
				<Card.CardContent class="h-56">
					<Chart.Container config={valueConfig} class="aspect-auto h-full min-h-[180px] w-full">
						{#if Chart.isBlank(durationData, (d) => d.value)}
							<Chart.Empty label={$t('admin.common.no_data')} />
						{:else}
							<BarChart
								data={durationData}
								x="label"
								series={valueSeries}
								padding={histogramPadding}
								grid={false}
								props={secondsProps}
							>
								{#snippet tooltip()}
									<Chart.Tooltip />
								{/snippet}
							</BarChart>
						{/if}
					</Chart.Container>
				</Card.CardContent>
			</Card.Card>
			<Card.Card>
				<Card.CardHeader>
					<Card.CardTitle class="text-base">{$t('admin.qc.peak_hist')}</Card.CardTitle>
				</Card.CardHeader>
				<Card.CardContent class="h-56">
					<Chart.Container config={valueConfig} class="aspect-auto h-full min-h-[180px] w-full">
						{#if Chart.isBlank(peakData, (d) => d.value)}
							<Chart.Empty label={$t('admin.common.no_data')} />
						{:else}
							<BarChart
								data={peakData}
								x="label"
								series={valueSeries}
								padding={histogramPadding}
								grid={false}
								props={dbfsProps}
							>
								{#snippet tooltip()}
									<Chart.Tooltip />
								{/snippet}
							</BarChart>
						{/if}
					</Chart.Container>
				</Card.CardContent>
			</Card.Card>
			<Card.Card>
				<Card.CardHeader>
					<Card.CardTitle class="text-base">{$t('admin.qc.rms_hist')}</Card.CardTitle>
				</Card.CardHeader>
				<Card.CardContent class="h-56">
					<Chart.Container config={valueConfig} class="aspect-auto h-full min-h-[180px] w-full">
						{#if Chart.isBlank(rmsData, (d) => d.value)}
							<Chart.Empty label={$t('admin.common.no_data')} />
						{:else}
							<BarChart
								data={rmsData}
								x="label"
								series={valueSeries}
								padding={histogramPadding}
								grid={false}
								props={dbfsProps}
							>
								{#snippet tooltip()}
									<Chart.Tooltip />
								{/snippet}
							</BarChart>
						{/if}
					</Chart.Container>
				</Card.CardContent>
			</Card.Card>
		</div>

		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">{$t('admin.qc.thresholds')}</Card.CardTitle>
			</Card.CardHeader>
			<Card.CardContent class="text-sm">
				<div class="grid gap-x-8 gap-y-3 sm:grid-cols-3">
					<p>{$t('admin.qc.peak_max', { value: stats.qc.quality_check.max_peak_dbfs })}</p>
					<p>{$t('admin.qc.rms_min', { value: stats.qc.quality_check.min_rms_dbfs })}</p>
					<p class="text-muted-foreground">
						{$t('admin.qc.originals_total', { total: stats.qc.total_originals })}
					</p>
				</div>
			</Card.CardContent>
		</Card.Card>

		{#if audioSrc}
			<audio src={audioSrc} controls autoplay class="w-full max-w-md"></audio>
		{/if}

		<Card.Card>
			<Card.CardHeader>
				<Card.CardTitle class="text-base">{$t('admin.qc.boundary')}</Card.CardTitle>
				<Card.CardDescription>{$t('admin.qc.boundary_hint')}</Card.CardDescription>
			</Card.CardHeader>
			<Card.CardContent>
				<Table>
					<TableHeader>
						<TableRow>
							<TableHead>{$t('admin.col.time')}</TableHead>
							<TableHead>{$t('admin.col.category')}</TableHead>
							<TableHead>{$t('admin.col.word')}</TableHead>
							<TableHead>{$t('admin.col.duration')}</TableHead>
							<TableHead>{$t('admin.col.peak')}</TableHead>
							<TableHead>{$t('admin.col.rms')}</TableHead>
							<TableHead></TableHead>
						</TableRow>
					</TableHeader>
					<TableBody>
						{#each stats.qc.boundary_samples as row}
							<TableRow>
								<TableCell class="text-xs">{row.recorded_at.slice(0, 16)}</TableCell>
								<TableCell>{catLabel(row.category)}</TableCell>
								<TableCell dir="auto">{row.wake_word}</TableCell>
								<TableCell>{row.duration.toFixed(2)}s</TableCell>
								<TableCell>{row.peak_dbfs.toFixed(1)}</TableCell>
								<TableCell>{row.rms_dbfs.toFixed(1)}</TableCell>
								<TableCell>
									<Button size="sm" variant="outline" onclick={() => preview(row.id)}>
										{$t('admin.common.play')}
									</Button>
								</TableCell>
							</TableRow>
						{/each}
					</TableBody>
				</Table>
			</Card.CardContent>
		</Card.Card>
	{/if}
</div>
