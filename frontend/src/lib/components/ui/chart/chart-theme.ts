import type { ComponentProps } from 'svelte';
import type { Axis } from 'layerchart';

/**
 * Three roles, not two constants repeated per page. The studio green leads every chart; a second
 * series of the same family takes `sibling`; `context` is the warm neutral for a mark that is not
 * a peer series, a target or a track. Each stop is legible on the near-white card and on the warm
 * page canvas.
 */
export const ink = {
	lead: 'hsl(168 55% 27%)',
	sibling: 'hsl(168 34% 46%)',
	context: 'hsl(34 13% 73%)'
} as const;

/** Layerchart outlines every bar in 1px black and squares its corners unless told otherwise. */
export const bar = { radius: 4, rounded: 'edge', stroke: 'none', strokeWidth: 0 } as const;

/**
 * Grid lines are drawn by the value axis from its own tick values, so each one lands under a
 * label instead of on d3's own fractional step. Dashed and faint enough to read past.
 */
export const grid = { style: 'stroke: hsl(var(--border)); stroke-dasharray: 3 5' };

type AxisProps = Partial<ComponentProps<typeof Axis>>;

/** The counted axis: whole numbers, no unit suffix, and the grid. */
export function gridAxis(extra: AxisProps = {}): AxisProps {
	return { format: 'integer', grid, ...extra };
}

/** The naming axis: categories, bins or dates. No grid of its own, no domain line. */
export function plainAxis(extra: AxisProps = {}): AxisProps {
	return { grid: false, ...extra };
}

/** Rounded bars on their baseline, plus the two axes. */
export function barProps(xAxis: AxisProps, yAxis: AxisProps) {
	return { bars: bar, xAxis, yAxis };
}

/** A line needs a visible point, or a series of one row reads as a stray rule across the card. */
export const point = { r: 3.5, strokeWidth: 2 } as const;

const TICK_FONT = '11px Figtree, ui-sans-serif, system-ui, sans-serif';
const GUTTER_MIN = 64;
const GUTTER_MAX = 176;
let measureCtx: CanvasRenderingContext2D | null | undefined;

/**
 * Layerchart's category gutter is a fixed number, so a long name is clipped in one language and
 * wastes plot in another. Measure the widest name in the tick font instead.
 */
export function gutter(labels: string[], font = TICK_FONT): number {
	if (typeof document === 'undefined') return 96;
	if (measureCtx === undefined) measureCtx = document.createElement('canvas').getContext('2d');
	if (!measureCtx) return 96;
	measureCtx.font = font;
	const widest = labels.reduce((max, label) => Math.max(max, measureCtx!.measureText(label).width), 0);
	return Math.min(Math.max(Math.ceil(widest) + 18, GUTTER_MIN), GUTTER_MAX);
}

/** No rows, or every value zero: axes around nothing read as a bug, so draw a placeholder instead. */
export function isBlank<T>(rows: T[], value: (row: T) => number): boolean {
	return !rows.some((row) => value(row) > 0);
}
