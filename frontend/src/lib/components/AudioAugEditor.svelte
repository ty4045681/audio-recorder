<script lang="ts">
	import type { AudioAugMethod, AudioAugParamSet } from '$lib/api/admin';
	import {
		AUDIO_AUG_METHODS,
		defaultParamSet,
		fieldLabelKey,
		foldedFields,
		methodLabelKey,
		visibleFields,
		writeField,
		type AudioAugField
	} from '$lib/augmentation/fields';
	import { t, type MessageKey } from '$lib/i18n';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Select } from '$lib/components/ui/select/index.js';
	import Plus from '@lucide/svelte/icons/plus';
	import Trash2 from '@lucide/svelte/icons/trash-2';
	import X from '@lucide/svelte/icons/x';

	let {
		methods = $bindable(),
		categoryId,
		disabled = false
	}: {
		methods: Partial<Record<AudioAugMethod, AudioAugParamSet[]>>;
		categoryId: string;
		disabled?: boolean;
	} = $props();

	let pending = $state('');

	const present = $derived(AUDIO_AUG_METHODS.filter((schema) => schema.method in methods));

	const available = $derived(
		AUDIO_AUG_METHODS.filter((schema) => !(schema.method in methods)).map((schema) => ({
			value: schema.method,
			label: $t(methodLabelKey(schema.method) as MessageKey)
		}))
	);

	function addMethod() {
		if (!pending) return;
		const method = pending as AudioAugMethod;
		methods[method] = [defaultParamSet(method)];
		pending = '';
	}

	function addSet(method: AudioAugMethod) {
		const sets = methods[method] ?? (methods[method] = []);
		sets.push(defaultParamSet(method));
	}

	// The last set is the method, so dropping it turns the method off rather than leaving it empty.
	function removeSet(method: AudioAugMethod, index: number) {
		const sets = methods[method];
		if (!sets) return;
		sets.splice(index, 1);
		if (sets.length === 0) delete methods[method];
	}

	function rangeHint(field: AudioAugField): string {
		if (field.min !== undefined && field.max !== undefined) return field.min + ' … ' + field.max;
		if (field.min !== undefined) return '≥ ' + field.min;
		if (field.max !== undefined) return '≤ ' + field.max;
		return '';
	}
</script>

{#snippet fieldInput(set: AudioAugParamSet, field: AudioAugField, idPrefix: string)}
	<label class="grid gap-1" for={idPrefix + '-' + field.key}>
		<span class="text-muted-foreground text-xs font-medium">
			{$t(fieldLabelKey(field) as MessageKey)}
		</span>
		{#if field.kind === 'select'}
			<Select
				value={String(set[field.key] ?? '')}
				items={(field.options ?? []).map((option) => ({ value: option, label: option }))}
				onchange={(next) => writeField(set, field, next)}
			/>
		{:else}
			<Input
				id={idPrefix + '-' + field.key}
				type="number"
				class="h-9"
				disabled={disabled}
				value={String(set[field.key] ?? '')}
				oninput={(event) => writeField(set, field, event.currentTarget.value)}
			/>
		{/if}
		{#if rangeHint(field)}
			<span class="text-muted-foreground font-mono text-[11px]">{rangeHint(field)}</span>
		{/if}
	</label>
{/snippet}

<div class="space-y-3" id={'cfg-aug-' + categoryId}>
	{#if present.length === 0}
		<p class="text-muted-foreground text-xs">{$t('admin.tasks.cfg.no_methods')}</p>
	{/if}

	{#each present as schema (schema.method)}
		<fieldset
			class="rounded-md border p-3"
			id={'cfg-method-' + categoryId + '-' + schema.method}
		>
			<legend class="px-1 text-sm font-medium">
				{$t(methodLabelKey(schema.method) as MessageKey)}
			</legend>

			<div class="space-y-2">
				{#each methods[schema.method] ?? [] as set, index (index)}
					<div
						class="bg-muted/40 space-y-2 rounded-md p-2"
						id={'cfg-set-' + categoryId + '-' + schema.method + '-' + index}
					>
						<div class="flex items-center justify-between gap-2">
							<span class="text-muted-foreground text-xs">
								{$t('admin.tasks.cfg.set_n', { n: index + 1 })}
							</span>
							<Button
								id={'cfg-remove-set-' + categoryId + '-' + schema.method + '-' + index}
								variant="ghost"
								size="sm"
								class="text-muted-foreground hover:bg-destructive/10 hover:text-destructive h-6 w-6 rounded-full p-0"
								aria-label={$t('admin.tasks.cfg.remove_set')}
								disabled={disabled}
								onclick={() => removeSet(schema.method, index)}
							>
								<X />
							</Button>
						</div>

						<div class="grid gap-3 sm:grid-cols-3">
							{#each visibleFields(schema.method) as field (field.key)}
								{@render fieldInput(set, field, 'cfg-f-' + categoryId + '-' + schema.method + '-' + index)}
							{/each}
						</div>

						{#if foldedFields(schema.method).length > 0}
							<details inert={disabled ? true : undefined}>
								<summary class="text-muted-foreground cursor-pointer text-xs">
									{$t('admin.tasks.cfg.advanced')}
								</summary>
								<div class="mt-2 grid gap-3 sm:grid-cols-3">
									{#each foldedFields(schema.method) as field (field.key)}
										{@render fieldInput(set, field, 'cfg-f-' + categoryId + '-' + schema.method + '-' + index)}
									{/each}
								</div>
							</details>
						{/if}
					</div>
				{/each}
			</div>

			<div class="mt-3 flex flex-wrap gap-1.5">
				<Button
					id={'cfg-add-set-' + categoryId + '-' + schema.method}
					size="sm"
					variant="ghost"
					class="text-muted-foreground h-7 px-2.5"
					disabled={disabled}
					onclick={() => addSet(schema.method)}
				>
					<Plus />
					{$t('admin.tasks.cfg.add_set')}
				</Button>
				<Button
					id={'cfg-remove-method-' + categoryId + '-' + schema.method}
					size="sm"
					variant="ghost"
					class="text-muted-foreground hover:bg-destructive/10 hover:text-destructive h-7 px-2.5"
					disabled={disabled}
					onclick={() => delete methods[schema.method]}
				>
					<Trash2 />
					{$t('admin.tasks.cfg.remove_method')}
				</Button>
			</div>
		</fieldset>
	{/each}

	{#if available.length > 0}
		<div
			class="flex flex-wrap items-center gap-2"
			id={'cfg-add-method-' + categoryId}
		>
			<Select
				class="w-56"
				bind:value={pending}
				items={available}
				placeholder={$t('admin.tasks.cfg.method_placeholder')}
			/>
			<Button
				id={'cfg-add-method-btn-' + categoryId}
				size="sm"
				variant="outline"
				disabled={disabled || !pending}
				onclick={addMethod}
			>
				{$t('admin.tasks.cfg.add_method')}
			</Button>
		</div>
	{/if}
</div>
