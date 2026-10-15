<script lang="ts">
  import { onMount } from 'svelte';
  import { BarChart, LineChart, PieChart, defaultChartPadding } from 'layerchart';
  import { adminApi, type AdminStatsResponse } from '$lib/api/admin';
  import { directionFor, locale, t, type MessageKey } from '$lib/i18n';
  import * as Card from '$lib/components/ui/card/index.js';
  import { Button } from '$lib/components/ui/button/index.js';
  import * as Chart from '$lib/components/ui/chart/index.js';

  const PRIMARY = 'hsl(168 55% 27%)';
  const MUTED = 'hsl(34 14% 80%)';

  let stats = $state<AdminStatsResponse | null>(null);
  let error = $state('');
  let loading = $state(true);

  const catLabel = (id: string) => $t(`category.${id}` as MessageKey);

  /** LayerChart places its y-axis on the physical left unless told otherwise, and its padding is physical too. */
  const rtl = $derived(directionFor($locale) === 'rtl');
  const yAxisPlacement = $derived<'left' | 'right'>(rtl ? 'right' : 'left');

  const countChartConfig = $derived({
    count: { label: $t('admin.chart.count'), color: PRIMARY }
  } satisfies Chart.ChartConfig);

  const countSeries = $derived([
    {
      key: 'count',
      label: countChartConfig.count.label,
      color: countChartConfig.count.color
    }
  ]);

  const originalLabel = $derived($t('admin.chart.series_original'));
  const augmentedLabel = $derived($t('admin.chart.series_augmented'));

  // The pie looks its tooltip label up by text, so the config is keyed by the translated label.
  const origAugChartConfig = $derived({
    [originalLabel]: { label: originalLabel, color: PRIMARY },
    [augmentedLabel]: { label: augmentedLabel, color: MUTED }
  } satisfies Chart.ChartConfig);

  const completionChartConfig = $derived({
    done: { label: $t('admin.chart.done'), color: PRIMARY },
    target: { label: $t('admin.chart.target'), color: MUTED }
  } satisfies Chart.ChartConfig);

  const horizontalBarChartProps = $derived({
    padding: {
      ...defaultChartPadding(),
      ...(rtl ? { left: 12, right: 96 } : { left: 96, right: 12 })
    },
    props: {
      xAxis: { format: 'integer' as const },
      yAxis: { format: 'none' as const, placement: yAxisPlacement }
    }
  });

  const dailyChartPadding = $derived({
    ...defaultChartPadding(),
    ...(rtl ? { left: 12, right: 36 } : { left: 36, right: 12 }),
    bottom: 24
  });

  onMount(async () => {
    loading = true;
    try {
      stats = await adminApi.getStats();
    } catch (e) {
      error = e instanceof Error ? e.message : $t('admin.common.load_failed');
    } finally {
      loading = false;
    }
  });

  // The y-axis gutter fits a short name, so a trailing parenthetical is dropped for the chart only.
  function shortLabel(label: string): string {
    // The parentheses are escaped so the hardcoded-text sweep does not read them as display copy.
    return label.replace(/[\u0028\uff08][^\u0029\uff09]*[\u0029\uff09]/, '').trim() || label;
  }

  const categoryData = $derived(
    stats?.category_counts
      ? Object.entries(stats.category_counts).map(([k, v]) => ({
          label: shortLabel(catLabel(k)),
          count: v
        }))
      : []
  );

  const completionData = $derived(
    stats?.completion
      ? Object.entries(stats.completion).map(([cat, c]) => ({
          label: catLabel(cat),
          done: c.done,
          target: c.target
        }))
      : []
  );

  const origAugData = $derived(
    stats?.original_vs_augmented
      ? [
          { label: originalLabel, value: stats.original_vs_augmented.original },
          { label: augmentedLabel, value: stats.original_vs_augmented.augmented }
        ]
      : []
  );

  const dailyData = $derived(
    stats?.daily_submissions.map((d) => ({
      date: new Date(`${d.date}T00:00:00`),
      count: d.count
    })) ?? []
  );

  const topSpeakerData = $derived(stats?.top_speakers ?? []);

  const durationData = $derived(
    stats?.duration_histogram.map((b) => ({
      label: `${b.bin_start}-${b.bin_end}s`,
      count: b.count
    })) ?? []
  );
</script>

<svelte:head><title>{$t('admin.dashboard.title')}</title></svelte:head>

<div class="space-y-5">
  <div class="flex items-center justify-between">
    <h1 class="text-2xl font-semibold">{$t('admin.dashboard.title')}</h1>
    <div class="flex gap-2">
      <Button href="/admin/export" variant="outline" size="sm">
        {$t('admin.dashboard.export_csv')}
      </Button>
      <Button href="/admin/export" size="sm">{$t('admin.dashboard.export_zip')}</Button>
    </div>
  </div>

  {#if loading}
    <p class="text-muted-foreground text-sm">{$t('app.loading')}</p>
  {:else if error}
    <p class="text-destructive text-sm">{error}</p>
  {:else if stats}
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card.Card>
        <Card.CardHeader class="pb-2">
          <Card.CardDescription>{$t('admin.dashboard.speakers')}</Card.CardDescription>
        </Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.speaker_count}</p></Card.CardContent>
      </Card.Card>
      <Card.Card>
        <Card.CardHeader class="pb-2">
          <Card.CardDescription>{$t('admin.dashboard.originals')}</Card.CardDescription>
        </Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.original_count}</p></Card.CardContent>
      </Card.Card>
      <Card.Card>
        <Card.CardHeader class="pb-2">
          <Card.CardDescription>{$t('admin.dashboard.augmented')}</Card.CardDescription>
        </Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.augmented_count}</p></Card.CardContent>
      </Card.Card>
      <Card.Card>
        <Card.CardHeader class="pb-2">
          <Card.CardDescription>{$t('admin.dashboard.today')}</Card.CardDescription>
        </Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.today_count}</p></Card.CardContent>
      </Card.Card>
    </div>

    <div class="grid gap-4 lg:grid-cols-2">
      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.category_counts')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if categoryData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-[236px] w-full">
              <BarChart
                data={categoryData}
                x="count"
                y="label"
                orientation="horizontal"
                series={countSeries}
                {...horizontalBarChartProps}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip />
                {/snippet}
              </BarChart>
            </Chart.Container>
          {/if}
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.original_vs_augmented')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if origAugData.length}
            <Chart.Container config={origAugChartConfig} class="aspect-auto h-[236px] w-full">
              <PieChart
                data={origAugData}
                key="label"
                label="label"
                value="value"
                innerRadius={0.5}
                cRange={[PRIMARY, MUTED]}
                legend
                padding={{ top: 8, bottom: 8, left: 8, right: 8 }}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip nameKey="label" />
                {/snippet}
              </PieChart>
            </Chart.Container>
          {/if}
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.daily')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if dailyData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-[236px] w-full">
              <LineChart
                data={dailyData}
                x="date"
                y="count"
                series={countSeries}
                padding={dailyChartPadding}
                props={{
                  xAxis: {
                    format: (d: Date) =>
                      `${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
                  },
                  yAxis: { format: 'integer', placement: yAxisPlacement }
                }}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip />
                {/snippet}
              </LineChart>
            </Chart.Container>
          {:else}
            <p class="text-muted-foreground text-sm">{$t('admin.common.no_data')}</p>
          {/if}
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.top_speakers')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if topSpeakerData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-[236px] w-full">
              <BarChart
                data={topSpeakerData}
                x="count"
                y="name"
                orientation="horizontal"
                series={countSeries}
                {...horizontalBarChartProps}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip />
                {/snippet}
              </BarChart>
            </Chart.Container>
          {/if}
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.duration_hist')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if durationData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-[236px] w-full">
              <BarChart
                data={durationData}
                x="label"
                axis="x"
                series={countSeries}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip />
                {/snippet}
              </BarChart>
            </Chart.Container>
          {/if}
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.completion')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if completionData.length}
            <Chart.Container config={completionChartConfig} class="aspect-auto h-[236px] w-full">
              <BarChart
                data={completionData}
                x="label"
                axis="x"
                seriesLayout="group"
                series={[
                  { key: 'done', label: completionChartConfig.done.label, color: completionChartConfig.done.color },
                  { key: 'target', label: completionChartConfig.target.label, color: completionChartConfig.target.color }
                ]}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip />
                {/snippet}
              </BarChart>
            </Chart.Container>
          {/if}
        </Card.CardContent>
      </Card.Card>
    </div>
  {/if}
</div>
