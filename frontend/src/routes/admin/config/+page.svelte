<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import { adminApi, type SiteSettings } from '$lib/api/admin';
	import { t, type MessageKey } from '$lib/i18n';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';

	const FIELDS: { key: keyof SiteSettings; id: string; label: MessageKey }[] = [
		{ key: 'sample_rate', id: 'settings-sample_rate', label: 'admin.settings.sample_rate' },
		{ key: 'channels', id: 'settings-channels', label: 'admin.settings.channels' },
		{ key: 'bit_depth', id: 'settings-bit_depth', label: 'admin.settings.bit_depth' },
		{ key: 'history_limit', id: 'settings-history_limit', label: 'admin.settings.history_limit' }
	];

	let settings = $state<SiteSettings>({
		sample_rate: 16000,
		channels: 1,
		bit_depth: 16,
		history_limit: 8
	});
	let loading = $state(true);
	let saving = $state(false);

	onMount(async () => {
		try {
			settings = await adminApi.getSettings();
		} catch (e) {
			toast.error(readError(e, 'admin.common.load_failed'));
		} finally {
			loading = false;
		}
	});

	function readError(e: unknown, fallback: 'admin.common.load_failed' | 'admin.common.save_failed') {
		return e instanceof Error && e.message ? e.message : $t(fallback);
	}

	function write(key: keyof SiteSettings, raw: string) {
		const text = raw.trim();
		if (text === '') return;
		const value = Number(text);
		if (Number.isFinite(value)) settings[key] = Math.trunc(value);
	}

	async function save() {
		saving = true;
		try {
			settings = await adminApi.putSettings(settings);
			toast.success($t('admin.settings.saved'));
		} catch (e) {
			toast.error(readError(e, 'admin.common.save_failed'));
		} finally {
			saving = false;
		}
	}
</script>

<svelte:head><title>{$t('admin.settings.title')}</title></svelte:head>

<div class="space-y-4" id="settings-page">
	<div class="flex items-center justify-between">
		<h1 class="text-2xl font-semibold">{$t('admin.settings.title')}</h1>
		<Button id="settings-save" onclick={save} disabled={saving || loading}>
			{saving ? $t('admin.settings.saving') : $t('admin.settings.save')}
		</Button>
	</div>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardDescription>{$t('admin.settings.hint')}</Card.CardDescription>
		</Card.CardHeader>
		<Card.CardContent>
			{#if loading}
				<p class="text-muted-foreground text-sm">{$t('app.loading')}</p>
			{:else}
				<div class="grid gap-4 sm:grid-cols-2" id="settings-form">
					{#each FIELDS as field (field.key)}
						<label class="grid gap-1.5" for={field.id}>
							<span class="text-sm font-medium">{$t(field.label)}</span>
							<Input
								id={field.id}
								type="number"
								value={String(settings[field.key])}
								oninput={(event) => write(field.key, event.currentTarget.value)}
							/>
						</label>
					{/each}
				</div>
			{/if}
		</Card.CardContent>
	</Card.Card>
</div>
