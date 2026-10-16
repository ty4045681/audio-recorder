<script lang="ts">
	let { label }: { label: string } = $props();
</script>

<div
	class="flex h-full w-full flex-1 flex-col items-center justify-center gap-3"
	role="img"
	aria-label={label}
>
	<span class="border-border w-1/2 border-t border-dashed" aria-hidden="true"></span>
	<span class="text-muted-foreground text-[11px]">{label}</span>
</div>
