<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { HTMLAttributes } from 'svelte/elements';
	import { cn } from '$lib/utils.js';

	let {
		class: className,
		children,
		...restProps
	}: HTMLAttributes<HTMLTableCellElement> & { children?: Snippet } = $props();
</script>

<td class={cn('px-4 py-2.5 align-middle [&:has([role=checkbox])]:pe-0', className)} {...restProps}>
	{@render children?.()}
</td>
