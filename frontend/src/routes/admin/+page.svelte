<script lang="ts">
  import { onMount } from 'svelte';
  import { BarChart, LineChart, PieChart, defaultChartPadding } from 'layerchart';
  import { adminApi, type AdminStatsResponse } from '$lib/api/admin';
  import * as Card from '$lib/components/ui/card/index.js';
  import { Button } from '$lib/components/ui/button/index.js';
  import * as Chart from '$lib/components/ui/chart/index.js';

  let stats = $state<AdminStatsResponse | null>(null);
  let error = $state('');
  let loading = $state(true);

  const categoryLabels: Record<string, string> = {
    positive: '正样本',
    near_negative: '近音负样本',
    incomplete: '不完整',
    free_speech: '自由说话'
  };

  const countChartConfig = {
    count: { label: '数量', color: 'hsl(168 55% 27%)' }
  } satisfies Chart.ChartConfig;

  const countSeries = [
    {
      key: 'count',
      label: countChartConfig.count.label,
      color: countChartConfig.count.color
    }
  ];

  const origAugChartConfig = {
    原始: { label: '原始', color: 'hsl(168 55% 27%)' },
    增广: { label: '增广', color: 'hsl(34 14% 80%)' }
  } satisfies Chart.ChartConfig;

  const completionChartConfig = {
    done: { label: '已完成', color: 'hsl(168 55% 27%)' },
    target: { label: '目标', color: 'hsl(34 14% 80%)' }
  } satisfies Chart.ChartConfig;

  const horizontalBarChartProps = {
    padding: { ...defaultChartPadding(), left: 72, right: 12 },
    props: {
      xAxis: { format: 'integer' as const },
      yAxis: { format: 'none' as const }
    }
  };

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

  const categoryData = $derived(
    stats?.category_counts
      ? Object.entries(stats.category_counts).map(([k, v]) => ({
          label: categoryLabels[k] ?? k,
          count: v
        }))
      : []
  );

  const completionData = $derived(
    stats?.completion
      ? Object.entries(stats.completion).map(([cat, c]) => ({
          label: categoryLabels[cat] ?? cat,
          done: c.done,
          target: c.target
        }))
      : []
  );

  const origAugData = $derived(
    stats?.original_vs_augmented
      ? [
          { label: '原始', value: stats.original_vs_augmented.original },
          { label: '增广', value: stats.original_vs_augmented.augmented }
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

<div class="space-y-6">
  <div class="flex items-center justify-between">
    <h1 class="text-2xl font-semibold">Dashboard</h1>
    <div class="flex gap-2">
      <Button href="/admin/export" variant="outline" size="sm">导出 CSV</Button>
      <Button href="/admin/export" size="sm">导出 ZIP</Button>
    </div>
  </div>

  {#if loading}
    <p class="text-muted-foreground text-sm">加载中…</p>
  {:else if error}
    <p class="text-destructive text-sm">{error}</p>
  {:else if stats}
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card.Card>
        <Card.CardHeader class="pb-2"><Card.CardDescription>说话人数</Card.CardDescription></Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.speaker_count}</p></Card.CardContent>
      </Card.Card>
      <Card.Card>
        <Card.CardHeader class="pb-2"><Card.CardDescription>原始录音</Card.CardDescription></Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.original_count}</p></Card.CardContent>
      </Card.Card>
      <Card.Card>
        <Card.CardHeader class="pb-2"><Card.CardDescription>增广文件</Card.CardDescription></Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.augmented_count}</p></Card.CardContent>
      </Card.Card>
      <Card.Card>
        <Card.CardHeader class="pb-2"><Card.CardDescription>今日新增</Card.CardDescription></Card.CardHeader>
        <Card.CardContent><p class="text-3xl font-bold">{stats.today_count}</p></Card.CardContent>
      </Card.Card>
    </div>

    <div class="grid gap-4 lg:grid-cols-2">
      <Card.Card>
        <Card.CardHeader><Card.CardTitle class="text-base">各类别原始录音数</Card.CardTitle></Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if categoryData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-full min-h-[200px] w-full">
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
        <Card.CardHeader><Card.CardTitle class="text-base">原始 vs 增广</Card.CardTitle></Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if origAugData.length}
            <Chart.Container config={origAugChartConfig} class="aspect-auto h-full min-h-[200px] w-full">
              <PieChart
                data={origAugData}
                key="label"
                label="label"
                value="value"
                innerRadius={0.5}
                cRange={[origAugChartConfig.原始.color, origAugChartConfig.增广.color]}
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
        <Card.CardHeader><Card.CardTitle class="text-base">每日提交量</Card.CardTitle></Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if dailyData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-full min-h-[200px] w-full">
              <LineChart
                data={dailyData}
                x="date"
                y="count"
                series={countSeries}
                padding={{ ...defaultChartPadding(), left: 36, right: 12, bottom: 24 }}
                props={{
                  xAxis: {
                    format: (d: Date) =>
                      `${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
                  },
                  yAxis: { format: 'integer' }
                }}
              >
                {#snippet tooltip()}
                  <Chart.Tooltip />
                {/snippet}
              </LineChart>
            </Chart.Container>
          {:else}
            <p class="text-muted-foreground text-sm">暂无数据</p>
          {/if}
        </Card.CardContent>
      </Card.Card>

      <Card.Card>
        <Card.CardHeader><Card.CardTitle class="text-base">说话人贡献 Top 10</Card.CardTitle></Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if topSpeakerData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-full min-h-[200px] w-full">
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
        <Card.CardHeader><Card.CardTitle class="text-base">时长分布</Card.CardTitle></Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if durationData.length}
            <Chart.Container config={countChartConfig} class="aspect-auto h-full min-h-[200px] w-full">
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
        <Card.CardHeader><Card.CardTitle class="text-base">各类别完成率</Card.CardTitle></Card.CardHeader>
        <Card.CardContent class="h-64">
          {#if completionData.length}
            <Chart.Container config={completionChartConfig} class="aspect-auto h-full min-h-[200px] w-full">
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
