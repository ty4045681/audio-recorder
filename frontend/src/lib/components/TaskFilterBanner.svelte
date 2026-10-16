<script lang="ts">
	import { onMount } from 'svelte';
	import { adminApi, type TaskSummary } from '$lib/api/admin';
	import { api, type ActiveTask } from '$lib/api/client';
	import { Select } from '$lib/components/ui/select/index.js';
	import { t } from '$lib/i18n';
	import { setTaskScope, taskScope } from '$lib/stores/taskScope';

	let active = $state<ActiveTask | null>(null);
	let tasks = $state<TaskSummary[]>([]);
	let ready = $state(false);

	onMount(async () => {
		try {
			const [published, list] = await Promise.all([api.getActiveTask(), adminApi.getTasks()]);
			active = published;
			tasks = list.items;
		} finally {
			ready = true;
		}
	});

	/** The select already carries its own unfiltered row, labelled by the placeholder. */
	const options = $derived(
		tasks.map((task) => ({ value: String(task.id), label: task.title }))
	);

	/** bits-ui drives a single string value, and an empty string is the unfiltered row. */
	const selected = $derived($taskScope === null ? '' : String($taskScope));
</script>

<div class="bg-card flex flex-wrap items-center gap-x-4 gap-y-2 rounded-lg border p-3">
	<p class="text-sm">
		<span class="text-muted-foreground">{$t('admin.task_filter.published')}</span>
		{#if !ready}
			<span class="text-muted-foreground">{$t('app.loading')}</span>
		{:else if active}
			<span class="font-medium" dir="auto">{active.title}</span>
		{:else}
			<span class="text-muted-foreground">{$t('admin.task_filter.none_published')}</span>
		{/if}
	</p>
	<div class="ms-auto flex items-center gap-2">
		<span class="text-muted-foreground text-sm">{$t('admin.task_filter.label')}</span>
		<Select
			class="w-56"
			value={selected}
			items={options}
			placeholder={$t('admin.task_filter.all')}
			onchange={(value) => setTaskScope(value ? Number(value) : null)}
		/>
	</div>
</div>
