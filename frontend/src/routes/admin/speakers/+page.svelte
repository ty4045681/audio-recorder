<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { adminApi, type AdminSpeakerItem } from '$lib/api/admin';
	import { api, type Choice } from '$lib/api/client';
	import { CATEGORY_IDS } from '$lib/categories';
	import { t, type MessageKey } from '$lib/i18n';
	import TaskFilterBanner from '$lib/components/TaskFilterBanner.svelte';
	import { taskScope } from '$lib/stores/taskScope';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import {
		Table,
		TableBody,
		TableCell,
		TableHead,
		TableHeader,
		TableRow
	} from '$lib/components/ui/table/index.js';

	let items = $state<AdminSpeakerItem[]>([]);
	let total = $state(0);
	let search = $state('');
	let loading = $state(true);

	const catKeys = CATEGORY_IDS;
	const catLabel = (id: string) => $t(`category.${id}` as MessageKey);

	const choices = $state<{ gender: Choice[]; age: Choice[]; env: Choice[]; mic_dist: Choice[] }>({
		gender: [],
		age: [],
		env: [],
		mic_dist: []
	});

	function choiceLabel(list: Choice[], value: string): string {
		const hit = list.find((c) => c.value === value);
		return hit ? $t(hit.key) : value;
	}

	async function load(taskId: number | null) {
		loading = true;
		try {
			const res = await adminApi.getSpeakers({
				limit: 100,
				search: search.trim() || undefined,
				task_id: taskId ?? undefined
			});
			items = res.items;
			total = res.total;
		} finally {
			loading = false;
		}
	}

	$effect(() => {
		const taskId = $taskScope;
		untrack(() => void load(taskId));
	});

	onMount(async () => {
		const config = await api.getConfig();
		choices.gender = config.gender_choices;
		choices.age = config.age_choices;
		choices.env = config.env_choices;
		choices.mic_dist = config.mic_dist_choices;
	});
</script>

<svelte:head><title>{$t('admin.speakers.title')}</title></svelte:head>

<div class="space-y-4">
	<TaskFilterBanner />

	<div class="flex items-center justify-between">
		<h1 class="text-2xl font-semibold">{$t('admin.speakers.title')}</h1>
		<p class="text-muted-foreground text-sm">{$t('admin.speakers.count', { total })}</p>
	</div>

	<Card.Card>
		<Card.CardContent class="flex gap-2">
			<Input
				bind:value={search}
				placeholder={$t('admin.speakers.search_placeholder')}
				dir="auto"
				class="max-w-xs"
			/>
			<button
				class="bg-primary text-primary-foreground hover:bg-primary/90 rounded-md px-4 py-2 text-sm"
				onclick={() => load($taskScope)}
			>
				{$t('admin.speakers.search')}
			</button>
		</Card.CardContent>
	</Card.Card>

	<Card.Card>
		<Card.CardContent>
			{#if loading}
				<p class="text-muted-foreground text-sm">{$t('app.loading')}</p>
			{:else}
				<Table>
					<TableHeader>
						<TableRow>
							<TableHead>{$t('admin.speakers.col_name')}</TableHead>
							<TableHead>{$t('admin.speakers.col_gender')}</TableHead>
							<TableHead>{$t('admin.speakers.col_age')}</TableHead>
							<TableHead>{$t('admin.speakers.col_env')}</TableHead>
							{#each catKeys as cat}
								<TableHead>{catLabel(cat)}</TableHead>
							{/each}
							<TableHead>{$t('admin.speakers.col_last')}</TableHead>
						</TableRow>
					</TableHeader>
					<TableBody>
						{#each items as sp}
							<TableRow>
								<TableCell>
									<a href="/admin/recordings?speaker_id={sp.id}" class="text-primary hover:underline">
										{sp.name}
									</a>
								</TableCell>
								<TableCell>{choiceLabel(choices.gender, sp.gender)}</TableCell>
								<TableCell>{choiceLabel(choices.age, sp.age)}</TableCell>
								<TableCell>{choiceLabel(choices.env, sp.env)}</TableCell>
								{#each catKeys as cat}
									<TableCell>
										{sp.progress[cat]?.done ?? 0}/{sp.progress[cat]?.total ?? 0}
									</TableCell>
								{/each}
								<TableCell class="text-muted-foreground text-xs">
									{sp.last_recorded_at?.slice(0, 16) ?? '—'}
								</TableCell>
							</TableRow>
						{/each}
					</TableBody>
				</Table>
			{/if}
		</Card.CardContent>
	</Card.Card>
</div>
