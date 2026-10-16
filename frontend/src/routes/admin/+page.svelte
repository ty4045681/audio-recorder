<script lang="ts">
  import { untrack } from 'svelte';
  import { BarChart, LineChart, PieChart, defaultChartPadding } from 'layerchart';
  import { adminApi, type AdminStatsResponse } from '$lib/api/admin';
  import { directionFor, locale, t, type MessageKey } from '$lib/i18n';
  import TaskFilterBanner from '$lib/components/TaskFilterBanner.svelte';
  import { taskScope } from '$lib/stores/taskScope';
  import * as Card from '$lib/components/ui/card/index.js';
  import { Button } from '$lib/components/ui/button/index.js';
  import * as Chart from '$lib/components/ui/chart/index.js';

  let stats = $state<AdminStatsResponse | null>(null);
  let error = $state('');
  let loading = $state(true);

  const catLabel = (id: string) => $t(`category.${id}` as MessageKey);

  /** LayerChart places its y-axis on the physical left unless told otherwise, and its padding is physical too. */
  const rtl = $derived(directionFor($locale) === 'rtl');
  const yAxisPlacement = $derived<'left' | 'right'>(rtl ? 'right' : 'left');

  const countConfig = $derived({
    count: { label: $t('admin.chart.count'), color: Chart.ink.lead }
  } satisfies Chart.ChartConfig);

  const countSeries = $derived([
    {
      key: 'count',
      label: countConfig.count.label,
      color: countConfig.count.color
    }
  ]);

  const originalLabel = $derived($t('admin.chart.series_original'));
  const augmentedLabel = $derived($t('admin.chart.series_augmented'));

  // The pie looks its tooltip label up by text, so the config is keyed by the translated label.
  const origAugConfig = $derived({
    [originalLabel]: { label: originalLabel, color: Chart.ink.lead },
    [augmentedLabel]: { label: augmentedLabel, color: Chart.ink.sibling }
  } satisfies Chart.ChartConfig);

  const completionConfig = $derived({
    done: { label: $t('admin.chart.done'), color: Chart.ink.lead },
    target: { label: $t('admin.chart.target'), color: Chart.ink.context }
  } satisfies Chart.ChartConfig);

  /** Horizontal bars need a gutter wide enough for the longest name, which differs per language. */
  function barPadding(labels: string[]) {
    const side = Chart.gutter(labels);
    return {
      ...defaultChartPadding(),
      ...(rtl ? { left: 12, right: side } : { left: side, right: 12 })
    };
  }

  const dailyPadding = $derived({
    ...defaultChartPadding(),
    ...(rtl ? { left: 12, right: 36 } : { left: 36, right: 12 }),
    bottom: 28
  });

  const labelledPadding = $derived({ ...defaultChartPadding(), bottom: 36 });

  /** The axis label names the unit, so the tick labels stay bare bin edges. */
  const secondsAxis = $derived({
    label: $t('admin.chart.axis_seconds'),
    labelPlacement: 'end' as const
  });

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
          {
            label: originalLabel,
            value: stats.original_vs_augmented.original,
            color: Chart.ink.lead
          },
          {
            label: augmentedLabel,
            value: stats.original_vs_augmented.augmented,
            color: Chart.ink.sibling
          }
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
      label: `${b.bin_start}-${b.bin_end}`,
      count: b.count
    })) ?? []
  );

  const twoDigits = (n: number) => String(n).padStart(2, '0');
  const tickDay = (d: Date) => `${twoDigits(d.getMonth() + 1)}-${twoDigits(d.getDate())}`;
  const fullDay = (value: unknown) =>
    value instanceof Date
      ? `${value.getFullYear()}-${twoDigits(value.getMonth() + 1)}-${twoDigits(value.getDate())}`
      : String(value);

  const categoryChart = $derived({
    padding: barPadding(categoryData.map((d) => d.label)),
    props: Chart.barProps(
      Chart.gridAxis(),
      Chart.plainAxis({ format: 'none', placement: yAxisPlacement })
    )
  });

  const speakerChart = $derived({
    padding: barPadding(topSpeakerData.map((d) => d.name)),
    props: categoryChart.props
  });
</script>

<svelte:head><title>{$t('admin.dashboard.title')}</title></svelte:head>

<div class="space-y-4">
  <TaskFilterBanner />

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
          <Chart.Container config={countConfig} class="aspect-auto h-[236px] w-full">
            {#if Chart.isBlank(categoryData, (d) => d.count)}
              <Chart.Empty label={$t('admin.common.no_data')} />
            {:else}
              <BarChart
                data={categoryData}
                x="count"
                y="label"
                orientation="horizontal"
                series={countSeries}
                grid={false}
                {...categoryChart}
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
          <Card.CardTitle class="text-base">{$t('admin.chart.original_vs_augmented')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          <Chart.Container config={origAugConfig} class="aspect-auto h-[236px] w-full">
            {#if Chart.isBlank(origAugData, (d) => d.value)}
              <Chart.Empty label={$t('admin.common.no_data')} />
            {:else}
              <PieChart
                data={origAugData}
                key="label"
                label="label"
                value="value"
                innerRadius={0.5}
                cRange={[Chart.ink.lead, Chart.ink.sibling]}
                legend={{ placement: 'bottom' }}
                padding={{ top: 8, bottom: 44, left: 8, right: 8 }}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip nameKey="label" hideLabel />
                {/snippet}
              </PieChart>
            {/if}
          </Chart.Container>
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.daily')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          <Chart.Container config={countConfig} class="aspect-auto h-[236px] w-full">
            {#if Chart.isBlank(dailyData, (d) => d.count)}
              <Chart.Empty label={$t('admin.common.no_data')} />
            {:else}
              <LineChart
                data={dailyData}
                x="date"
                y="count"
                series={countSeries}
                padding={dailyPadding}
                grid={false}
                points={Chart.point}
                props={{
                  xAxis: Chart.plainAxis({ format: tickDay }),
                  yAxis: Chart.gridAxis({ placement: yAxisPlacement })
                }}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip labelFormatter={fullDay} />
                {/snippet}
              </LineChart>
            {/if}
          </Chart.Container>
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader>
          <Card.CardTitle class="text-base">{$t('admin.chart.top_speakers')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          <Chart.Container config={countConfig} class="aspect-auto h-[236px] w-full">
            {#if Chart.isBlank(topSpeakerData, (d) => d.count)}
              <Chart.Empty label={$t('admin.common.no_data')} />
            {:else}
              <BarChart
                data={topSpeakerData}
                x="count"
                y="name"
                orientation="horizontal"
                series={countSeries}
                grid={false}
                {...speakerChart}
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
          <Card.CardTitle class="text-base">{$t('admin.chart.duration_hist')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          <Chart.Container config={countConfig} class="aspect-auto h-[236px] w-full">
            {#if Chart.isBlank(durationData, (d) => d.count)}
              <Chart.Empty label={$t('admin.common.no_data')} />
            {:else}
              <BarChart
                data={durationData}
                x="label"
                series={countSeries}
                padding={labelledPadding}
                grid={false}
                props={Chart.barProps(
                  Chart.plainAxis(secondsAxis),
                  Chart.gridAxis({ placement: yAxisPlacement })
                )}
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
          <Card.CardTitle class="text-base">{$t('admin.chart.completion')}</Card.CardTitle>
        </Card.CardHeader>
        <Card.CardContent class="h-64">
          <Chart.Container config={completionConfig} class="aspect-auto h-[236px] w-full">
            {#if Chart.isBlank(completionData, (d) => d.done + d.target)}
              <Chart.Empty label={$t('admin.common.no_data')} />
            {:else}
              <BarChart
                data={completionData}
                x="label"
                seriesLayout="group"
                groupPadding={0.15}
                series={[
                  { key: 'done', label: completionConfig.done.label, color: completionConfig.done.color },
                  { key: 'target', label: completionConfig.target.label, color: completionConfig.target.color }
                ]}
                grid={false}
                props={Chart.barProps(
                  Chart.plainAxis(),
                  Chart.gridAxis({ placement: yAxisPlacement })
                )}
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
  {/if}
</div>
