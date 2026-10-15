<script lang="ts">
	import type { CategoryConfig, LibrosaDimension, QualityConfig, TaskConfig } from '$lib/api/admin';
	import { LIBROSA_DIMENSIONS } from '$lib/augmentation/fields';
	import { t, type MessageKey } from '$lib/i18n';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import AudioAugEditor from '$lib/components/AudioAugEditor.svelte';

	let {
		config = $bindable(),
		categories
	}: { config: TaskConfig; categories: string[] } = $props();

	const QUALITY_FIELDS: { key: keyof QualityConfig; id: string; label: MessageKey }[] = [
		{
			key: 'min_peak_dbfs',
			id: 'cfg-quality-min_peak_dbfs',
			label: 'admin.tasks.cfg.quality_min_peak_dbfs'
		},
		{
			key: 'max_peak_dbfs',
			id: 'cfg-quality-max_peak_dbfs',
			label: 'admin.tasks.cfg.quality_max_peak_dbfs'
		},
		{
			key: 'min_rms_dbfs',
			id: 'cfg-quality-min_rms_dbfs',
			label: 'admin.tasks.cfg.quality_min_rms_dbfs'
		},
		{
			key: 'min_nonsilent_ratio',
			id: 'cfg-quality-min_nonsilent_ratio',
			label: 'admin.tasks.cfg.quality_min_nonsilent_ratio'
		}
	];

	const VALUE_LISTS: {
		key: 'volume_db' | 'pitch_semitones' | 'speed';
		id: string;
		label: MessageKey;
		fallback: number;
	}[] = [
		{
			key: 'volume_db',
			id: 'cfg-list-volume_db',
			label: 'admin.tasks.cfg.volume_db',
			fallback: 0
		},
		{
			key: 'pitch_semitones',
			id: 'cfg-list-pitch_semitones',
			label: 'admin.tasks.cfg.pitch_semitones',
			fallback: 0
		},
		{ key: 'speed', id: 'cfg-list-speed', label: 'admin.tasks.cfg.speed', fallback: 1 }
	];

	function parseNumber(raw: string): number | null {
		const text = raw.trim();
		if (text === '') return null;
		const value = Number(text);
		return Number.isFinite(value) ? value : null;
	}

	function writeQuality(key: keyof QualityConfig, raw: string) {
		const value = parseNumber(raw);
		if (value !== null) config.quality[key] = value;
	}

	function writeDuration(block: CategoryConfig, key: 'duration_min' | 'duration_max', raw: string) {
		const value = parseNumber(raw);
		if (value !== null) block[key] = value;
	}

	function writeListValue(values: number[], index: number, raw: string) {
		const value = parseNumber(raw);
		if (value !== null) values[index] = value;
	}

	function toggleDimension(category: CategoryConfig, dimension: LibrosaDimension, on: boolean) {
		const next = new Set(category.librosa);
		if (on) next.add(dimension);
		else next.delete(dimension);
		category.librosa = LIBROSA_DIMENSIONS.filter((item) => next.has(item));
	}
</script>

{#snippet numberList(values: number[], label: MessageKey, idPrefix: string, fallback: number)}
	<div class="grid gap-1">
		<span class="text-muted-foreground text-xs font-medium">{$t(label)}</span>
		<div class="flex flex-wrap items-center gap-2" id={idPrefix}>
			{#each values as value, index}
				<span class="flex items-center gap-1">
					<Input
						class="h-9 w-20"
						type="number"
						id={idPrefix + '-' + index}
						value={String(value)}
						oninput={(event) => writeListValue(values, index, event.currentTarget.value)}
					/>
					<Button
						variant="outline"
						size="sm"
						class="h-9 px-2"
						aria-label={$t('admin.tasks.cfg.remove_value', { value })}
						onclick={() => values.splice(index, 1)}
					>
						×
					</Button>
				</span>
			{/each}
			<Button variant="outline" size="sm" class="h-9" onclick={() => values.push(fallback)}>
				{$t('admin.tasks.cfg.add_value')}
			</Button>
		</div>
	</div>
{/snippet}

<div class="space-y-4 border-t pt-4" id="task-config">
	<h2 class="text-sm font-semibold">{$t('admin.tasks.cfg.title')}</h2>

	<fieldset class="grid gap-3" id="cfg-quality">
		<legend class="text-sm font-medium">{$t('admin.tasks.cfg.quality')}</legend>
		<div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
			{#each QUALITY_FIELDS as field (field.key)}
				<label class="grid gap-1" for={field.id}>
					<span class="text-muted-foreground text-xs font-medium">
						{$t(field.label)}
					</span>
					<Input
						id={field.id}
						type="number"
						class="h-9"
						value={String(config.quality[field.key])}
						oninput={(event) => writeQuality(field.key, event.currentTarget.value)}
					/>
				</label>
			{/each}
		</div>
	</fieldset>

	<fieldset class="grid gap-3" id="cfg-lists">
		<legend class="text-sm font-medium">{$t('admin.tasks.cfg.lists')}</legend>
		<div class="grid gap-3 lg:grid-cols-3">
			{#each VALUE_LISTS as list (list.key)}
				{@render numberList(
					config[list.key],
					list.label,
					list.id,
					list.fallback
				)}
			{/each}
		</div>
		<label class="flex items-center gap-2 text-sm">
			<input type="checkbox" class="h-4 w-4" bind:checked={config.clip_after_volume} />
			{$t('admin.tasks.cfg.clip_after_volume')}
		</label>
	</fieldset>

	<fieldset class="grid gap-3" id="cfg-categories">
		<legend class="text-sm font-medium">{$t('admin.tasks.cfg.categories')}</legend>

		{#each categories as category (category)}
			{@const block = config.categories[category]}
			<fieldset class="rounded-md border p-3" id={'cfg-cat-' + category}>
				<legend class="px-1 text-sm font-medium">
					{$t(('category.' + category) as MessageKey)}
				</legend>

				<div class="grid gap-3 sm:grid-cols-3">
					<label class="grid gap-1" for={'cfg-cat-' + category + '-duration_min'}>
						<span class="text-muted-foreground text-xs font-medium">
							{$t('admin.tasks.cfg.duration_min')}
						</span>
						<Input
							id={'cfg-cat-' + category + '-duration_min'}
							type="number"
							class="h-9"
							value={String(block.duration_min)}
							oninput={(event) => writeDuration(block, 'duration_min', event.currentTarget.value)}
						/>
					</label>
					<label class="grid gap-1" for={'cfg-cat-' + category + '-duration_max'}>
						<span class="text-muted-foreground text-xs font-medium">
							{$t('admin.tasks.cfg.duration_max')}
						</span>
						<Input
							id={'cfg-cat-' + category + '-duration_max'}
							type="number"
							class="h-9"
							value={String(block.duration_max)}
							oninput={(event) => writeDuration(block, 'duration_max', event.currentTarget.value)}
						/>
					</label>
					<label class="flex items-end gap-2 pb-2 text-sm">
						<input type="checkbox" class="h-4 w-4" bind:checked={block.augment} />
						{$t('admin.tasks.cfg.augment')}
					</label>
				</div>

				<div class="mt-3 grid gap-1">
					<span class="text-muted-foreground text-xs font-medium">
						{$t('admin.tasks.cfg.librosa')}
					</span>
					<div class="flex flex-wrap gap-3">
						{#each LIBROSA_DIMENSIONS as dimension (dimension)}
							<label class="flex items-center gap-1.5 text-sm">
								<input
									type="checkbox"
									class="h-4 w-4"
									checked={block.librosa.includes(dimension)}
									onchange={(event) =>
										toggleDimension(block, dimension, event.currentTarget.checked)}
								/>
								{$t(('admin.tasks.cfg.dim.' + dimension) as MessageKey)}
							</label>
						{/each}
					</div>
				</div>

				<div class="mt-3 border-t pt-3">
					<span class="text-muted-foreground text-xs font-medium">
						{$t('admin.tasks.cfg.audio_aug')}
					</span>
					<div class="mt-2">
						<AudioAugEditor bind:methods={block.audio_aug} categoryId={category} />
					</div>
				</div>
			</fieldset>
		{/each}
	</fieldset>
</div>
