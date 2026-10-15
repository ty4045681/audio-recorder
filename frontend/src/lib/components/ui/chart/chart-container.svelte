<script lang="ts">
	import type { WithElementRef } from "bits-ui";
	import { cn } from "$lib/utils.js";
	import type { HTMLAttributes } from "svelte/elements";
	import ChartStyle from "./chart-style.svelte";
	import { setChartContext, type ChartConfig } from "./chart-utils.js";

	const uid = $props.id();

	let {
		ref = $bindable(null),
		id = uid,
		class: className,
		children,
		config,
		...restProps
	}: WithElementRef<HTMLAttributes<HTMLElement>> & {
		config: ChartConfig;
	} = $props();

	const chartId = $derived(`chart-${id || uid.replace(/:/g, "")}`);

	setChartContext({
		get config() {
			return config;
		},
	});
</script>

<div
	bind:this={ref}
	data-chart={chartId}
	data-slot="chart"
	class={cn(
		"flex aspect-video justify-center overflow-visible text-xs",
		// Overrides
		//
		// Stroke around dots/marks when hovering
		"[&_.lc-highlight-point]:stroke-transparent",
		// by default, layerchart shows a line intersecting the point when hovering, this hides that
		"[&_.lc-highlight-line]:stroke-0",

		// by default, when you hover a point on a stacked series chart, it will drop the opacity
		// of the other series, this overrides that
		"[&_.lc-area-path]:opacity-100 [&_.lc-highlight-line]:opacity-100 [&_.lc-highlight-point]:opacity-100 [&_.lc-spline-path]:opacity-100 [&_.lc-text-svg]:overflow-visible",

		// We don't want the little tick lines between the axis labels and the chart, so we remove
		// the stroke. The alternative is to manually disable `tickMarks` on the x/y axis of every
		// chart.
		"[&_.lc-axis-tick]:stroke-0",

		// We don't want to display the rule on the x/y axis, as there is already going to be
		// a grid line there and rule ends up overlapping the marks because it is rendered after
		// the marks. Grid lines drawn by an axis carry `lc-axis-grid`, so they survive.
		"[&_.lc-rule-x-line:not(.lc-axis-grid)]:stroke-0 [&_.lc-rule-y-line:not(.lc-axis-grid)]:stroke-0",
		"[&_.lc-grid-x-radial-line]:stroke-border [&_.lc-grid-x-radial-circle]:stroke-border",
		"[&_.lc-grid-y-radial-line]:stroke-border [&_.lc-grid-y-radial-circle]:stroke-border",

		// Legend: a centred row of dots in the band the chart's own padding reserves for it, never
		// over the plot. Layerchart ships no stylesheet with the build, so the row is laid out here.
		"[&_.lc-legend-container]:absolute [&_.lc-legend-container]:inset-x-0 [&_.lc-legend-container]:bottom-0",
		"[&_.lc-legend-container]:flex [&_.lc-legend-container]:justify-center",
		"[&_.lc-legend-swatch-group]:flex [&_.lc-legend-swatch-group]:flex-wrap [&_.lc-legend-swatch-group]:items-center [&_.lc-legend-swatch-group]:justify-center [&_.lc-legend-swatch-group]:gap-x-4 [&_.lc-legend-swatch-group]:gap-y-1",
		"[&_.lc-legend-swatch-button]:flex [&_.lc-legend-swatch-button]:items-center [&_.lc-legend-swatch-button]:gap-1.5",
		"[&_.lc-legend-swatch]:size-2 [&_.lc-legend-swatch]:shrink-0 [&_.lc-legend-swatch]:rounded-full",
		"[&_.lc-legend-swatch-label]:text-muted-foreground [&_.lc-legend-swatch-label]:text-[11px]",

		// Labels
		"[&_.lc-labels-text:not([fill])]:fill-foreground [&_text]:stroke-transparent",

		// Axis labels: small and muted, and a unit only where the axis carries one
		"[&_.lc-axis-tick-label]:fill-muted-foreground [&_.lc-axis-tick-label]:text-[11px]",
		"[&_.lc-axis-label]:fill-muted-foreground [&_.lc-axis-label]:text-[10px]",
		// Layerchart lays its layers out from its own stylesheet, which the build does not ship:
		// every chart, legend and overlay svg is `position: absolute; inset: 0` there. Without it
		// each svg stacks in normal flow, which drops the tooltip's hit rects a full chart height
		// below the plot, so hovering a bar hits nothing and the tooltip mounts in the wrong place.
		"[&_.lc-layout-svg]:absolute [&_.lc-layout-svg]:inset-0 [&_.lc-layout-svg]:overflow-visible",
		"[&_.lc-tooltip-context]:absolute [&_.lc-tooltip-context]:touch-none",
		"[&_.lc-tooltip-context-container]:absolute",
		"[&_.lc-tooltip-root]:absolute [&_.lc-tooltip-root]:z-50 [&_.lc-tooltip-root]:select-none",
		"[&_.lc-tooltip-rects-g]:fill-transparent",
		"[&_.lc-layout-svg-g]:fill-transparent",
		"[&_.lc-root-container]:w-full",
		className
	)}
	{...restProps}
>
	<ChartStyle id={chartId} {config} />
	{@render children?.()}
</div>