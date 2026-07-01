<script lang="ts">
	import type { Snippet } from 'svelte';
	import type { HTMLAttributes } from 'svelte/elements';
	import { cn } from '$lib/utils.js';

	let {
		class: className,
		variant = 'default',
		children,
		...restProps
	}: HTMLAttributes<HTMLSpanElement> & {
		variant?: 'default' | 'secondary' | 'outline';
		children?: Snippet;
	} = $props();
</script>

<span
	class={cn(
		'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors',
		variant === 'default' && 'bg-primary text-primary-foreground border-transparent',
		variant === 'secondary' && 'bg-secondary text-secondary-foreground border-transparent',
		variant === 'outline' && 'text-foreground',
		className
	)}
	{...restProps}
>
	{@render children?.()}
</span>
