<script lang="ts">
	import { Checkbox as CheckboxPrimitive } from 'bits-ui';
	import Check from '@lucide/svelte/icons/check';
	import { cn } from '$lib/utils.js';

	let {
		class: className,
		checked = $bindable(false),
		disabled = false,
		label,
		...restProps
	}: CheckboxPrimitive.RootProps & { label: string } = $props();
</script>

<label class={cn('flex items-center gap-2 text-sm', disabled && 'opacity-50', className)}>
	<CheckboxPrimitive.Root
		bind:checked
		{disabled}
		class="border-input focus-visible:ring-ring data-[state=checked]:border-primary data-[state=checked]:bg-primary data-[state=checked]:text-primary-foreground size-4 shrink-0 rounded-sm border focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed"
		{...restProps}
	>
		{#snippet children({ checked })}
			{#if checked}
				<Check class="size-3.5" />
			{/if}
		{/snippet}
	</CheckboxPrimitive.Root>
	<span>{label}</span>
</label>
