<script lang="ts">
	import { t } from '$lib/i18n';
	import { Button } from '$lib/components/ui/button/index.js';
	import { cn } from '$lib/utils.js';
	import CircleAlert from '@lucide/svelte/icons/circle-alert';
	import FileSpreadsheet from '@lucide/svelte/icons/file-spreadsheet';
	import LoaderCircle from '@lucide/svelte/icons/loader-circle';
	import Upload from '@lucide/svelte/icons/upload';
	import X from '@lucide/svelte/icons/x';

	let {
		file,
		suffixes,
		onselect,
		disabled = false,
		class: className
	}: {
		file: File | null;
		suffixes: string[];
		onselect: (file: File | null) => void;
		disabled?: boolean;
		class?: string;
	} = $props();

	type Zone =
		| { kind: 'idle' }
		| { kind: 'active' }
		| { kind: 'refused'; name: string }
		| { kind: 'chosen'; name: string; size: string }
		| { kind: 'busy'; name: string | null };

	const SURFACE =
		'block rounded-xl border-2 px-6 py-8 transition-colors focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-2 focus-within:ring-offset-background';

	const SURFACE_BY_ZONE: Record<Zone['kind'], string> = {
		idle: 'cursor-pointer border-dashed border-muted-foreground/40 bg-muted/30 hover:border-primary/60 hover:bg-accent/40',
		active: 'cursor-copy border-solid border-primary bg-accent ring-4 ring-primary/20',
		chosen: 'cursor-pointer border-solid border-primary/50 bg-accent/50',
		busy: 'cursor-not-allowed border-solid border-primary/40 bg-accent/50 opacity-60',
		refused: 'cursor-pointer border-dashed border-destructive bg-destructive/5'
	};

	let surface = $state<HTMLLabelElement | null>(null);
	let dragging = $state(false);
	let refusedName = $state<string | null>(null);

	function readableSize(bytes: number): string {
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
	}

	function zoneOf(state: {
		disabled: boolean;
		dragging: boolean;
		refused: string | null;
		file: File | null;
	}): Zone {
		if (state.disabled) return { kind: 'busy', name: state.file?.name ?? null };
		if (state.dragging) return { kind: 'active' };
		if (state.refused !== null) return { kind: 'refused', name: state.refused };
		if (state.file) return { kind: 'chosen', name: state.file.name, size: readableSize(state.file.size) };
		return { kind: 'idle' };
	}

	const zone = $derived(zoneOf({ disabled, dragging, refused: refusedName, file }));

	function accepts(name: string): boolean {
		const lower = name.toLowerCase();
		return suffixes.some((suffix) => lower.endsWith(suffix.toLowerCase()));
	}

	function attach(candidate: File) {
		if (!accepts(candidate.name)) {
			refusedName = candidate.name;
			onselect(null);
			return;
		}
		refusedName = null;
		onselect(candidate);
	}

	function clear() {
		refusedName = null;
		onselect(null);
	}

	function onChange(event: Event) {
		const field = event.currentTarget as HTMLInputElement;
		const picked = field.files?.[0] ?? null;
		field.value = '';
		if (picked) attach(picked);
	}

	function carriesFiles(event: DragEvent): boolean {
		const types = event.dataTransfer?.types;
		return types ? Array.from(types).includes('Files') : true;
	}

	function onDragEnter(event: DragEvent) {
		if (disabled || !carriesFiles(event)) return;
		event.preventDefault();
		dragging = true;
	}

	function onDragOver(event: DragEvent) {
		if (disabled || !carriesFiles(event)) return;
		event.preventDefault();
		if (event.dataTransfer) event.dataTransfer.dropEffect = 'copy';
	}

	function onDragLeave(event: DragEvent) {
		if (disabled) return;
		// A leave whose target is still inside the surface is an internal boundary, not an exit.
		const next = event.relatedTarget;
		if (next instanceof Node && surface?.contains(next)) return;
		dragging = false;
	}

	function onDrop(event: DragEvent) {
		if (disabled) return;
		event.preventDefault();
		dragging = false;
		const dropped = event.dataTransfer?.files?.[0];
		if (dropped) attach(dropped);
	}
</script>

<label
	bind:this={surface}
	data-state={zone.kind}
	class={cn(SURFACE, SURFACE_BY_ZONE[zone.kind], className)}
	ondragenter={onDragEnter}
	ondragover={onDragOver}
	ondragleave={onDragLeave}
	ondrop={onDrop}
>
	<input type="file" class="sr-only" accept={suffixes.join(',')} {disabled} onchange={onChange} />
	{#if zone.kind === 'chosen' || zone.kind === 'busy'}
		<span class="flex w-full items-center gap-3">
			{#if zone.kind === 'chosen'}
				<FileSpreadsheet class="size-6 shrink-0 text-primary" />
			{:else}
				<LoaderCircle class="size-6 shrink-0 animate-spin text-muted-foreground" />
			{/if}
			<span class="min-w-0 flex-1">
				{#if zone.kind === 'chosen'}
					<span class="block truncate text-sm font-medium" dir="auto">{zone.name}</span>
					<span class="block text-xs text-muted-foreground">{zone.size}</span>
				{:else}
					{#if zone.name}
						<span class="block truncate text-sm font-medium" dir="auto">{zone.name}</span>
					{/if}
					<span class="block text-xs text-muted-foreground">{$t('admin.tasks.importing')}</span>
				{/if}
			</span>
			{#if zone.kind === 'chosen'}
				<Button
					variant="ghost"
					size="icon"
					class="size-8 shrink-0"
					aria-label={$t('admin.tasks.dropzone.clear')}
					onclick={clear}
				>
					<X />
				</Button>
			{/if}
		</span>
	{:else}
		<span class="flex flex-col items-center gap-1.5 text-center">
			{#if zone.kind === 'active'}
				<Upload class="size-8 text-primary" />
				<span class="text-sm font-medium text-primary">{$t('admin.tasks.dropzone.active')}</span>
			{:else if zone.kind === 'refused'}
				<CircleAlert class="size-8 text-destructive" />
				<span class="text-sm font-medium text-destructive">
					{$t('admin.tasks.dropzone.refused', { name: zone.name })}
				</span>
			{:else}
				<FileSpreadsheet class="size-8 text-muted-foreground" />
				<span class="text-sm font-medium">{$t('admin.tasks.dropzone.idle')}</span>
				<span class="text-xs text-muted-foreground">{$t('admin.tasks.dropzone.formats')}</span>
			{/if}
		</span>
	{/if}
</label>
