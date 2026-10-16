<script lang="ts">
	import { Select as SelectPrimitive } from 'bits-ui';
	import Check from '@lucide/svelte/icons/check';
	import ChevronDown from '@lucide/svelte/icons/chevron-down';
	import { cn } from '$lib/utils.js';

	let {
		class: className,
		value = $bindable(''),
		items = [] as { value: string; label: string }[],
		placeholder = 'Select…',
		onchange
	}: {
		class?: string;
		value?: string;
		items?: { value: string; label: string }[];
		placeholder?: string;
		onchange?: (value: string) => void;
	} = $props();

	const rows = $derived([{ value: '', label: placeholder }, ...items]);
	const current = $derived(items.find((item) => item.value === value)?.label ?? placeholder);

	let trigger = $state<HTMLElement | null>(null);
	let open = $state(false);
	const dir = $derived<'ltr' | 'rtl'>(
		open && trigger ? (getComputedStyle(trigger).direction as 'ltr' | 'rtl') : 'ltr'
	);
</script>

<SelectPrimitive.Root
	type="single"
	bind:value
	bind:open
	items={rows}
	onValueChange={(next) => onchange?.(next)}
>
	<SelectPrimitive.Trigger
		bind:ref={trigger}
		class={cn(
			'border-input bg-background ring-offset-background focus-visible:ring-ring flex h-10 w-full items-center justify-between gap-2 rounded-md border px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 data-[placeholder]:text-muted-foreground',
			className
		)}
	>
		<span class="truncate">{current}</span>
		<ChevronDown class="size-4 shrink-0 opacity-50" />
	</SelectPrimitive.Trigger>

	<SelectPrimitive.Portal>
		<SelectPrimitive.Content
			{dir}
			align="start"
			sideOffset={4}
			class="bg-popover text-popover-foreground data-[state=open]:animate-in data-[state=open]:fade-in-0 data-[state=open]:zoom-in-95 z-50 max-h-72 min-w-[var(--bits-select-anchor-width)] origin-[var(--bits-select-content-transform-origin)] overflow-hidden rounded-md border shadow-md"
		>
			<SelectPrimitive.Viewport class="max-h-72 overflow-y-auto p-1">
				{#each rows as row (row.value)}
					<SelectPrimitive.Item
						value={row.value}
						label={row.label}
						class="data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground relative flex w-full cursor-default select-none items-center rounded-sm py-1.5 pe-2 ps-8 text-sm outline-none data-[disabled]:pointer-events-none data-[disabled]:opacity-50"
					>
						{#if row.value === value}
							<Check class="absolute start-2 size-4" />
						{/if}
						<span class="truncate">{row.label}</span>
					</SelectPrimitive.Item>
				{/each}
			</SelectPrimitive.Viewport>
		</SelectPrimitive.Content>
	</SelectPrimitive.Portal>
</SelectPrimitive.Root>
