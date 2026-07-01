<script lang="ts">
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
    onchange?: (e: Event) => void;
  } = $props();
</script>

<select
  bind:value
  {onchange}
	class={cn(
		'border-input bg-background ring-offset-background focus-visible:ring-ring flex h-10 w-full rounded-md border px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2',
		className
	)}
>
	<option value="">{placeholder}</option>
	{#each items as item}
		<option value={item.value}>{item.label}</option>
	{/each}
</select>
