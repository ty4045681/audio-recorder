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

<th
	class={cn(
		'text-muted-foreground h-10 px-4 text-start align-middle font-medium whitespace-nowrap [&:has([role=checkbox])]:pe-0',
		className
	)}
	{...restProps}
>
	{@render children?.()}
</th>
