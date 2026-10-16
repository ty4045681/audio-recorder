<script lang="ts">
	import { onMount } from 'svelte';
	import { toast } from 'svelte-sonner';
	import {
		AdminApiError,
		adminApi,
		TASK_TEMPLATE_FILENAME,
		triggerDownload,
		type CategoryConfig,
		type ImportOutcome,
		type TaskConfig,
		type TaskDetail,
		type TaskStatus,
		type TaskSummary,
		type TaskWriteBody
	} from '$lib/api/admin';
	import { adoptTaskConfig, defaultTaskConfig } from '$lib/augmentation/defaults';
	import TaskConfigEditor from '$lib/components/TaskConfigEditor.svelte';
	import { t, type MessageKey } from '$lib/i18n';
	import * as Card from '$lib/components/ui/card/index.js';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import { Select } from '$lib/components/ui/select/index.js';
	import { Badge } from '$lib/components/ui/badge/index.js';
	import {
		Table,
		TableBody,
		TableCell,
		TableHead,
		TableHeader,
		TableRow
	} from '$lib/components/ui/table/index.js';

	const CATEGORY_IDS = ['positive', 'near_negative', 'incomplete', 'free_speech'];

	type Row = { uid: number; category: string; text: string; repeats: string };

type SkippedRow = { row: number; problems: string[] };

	let nextUid = 0;

	function newRow(): Row {
		return { uid: nextUid++, category: CATEGORY_IDS[0], text: '', repeats: '1' };
	}

	let rows = $state<Row[]>([newRow()]);
	let title = $state('');
	let config = $state<TaskConfig>(defaultTaskConfig());
	let draftId = $state<number | null>(null);
	let saving = $state(false);
	let publishing = $state(false);

	let tasks = $state<TaskSummary[]>([]);
	let loading = $state(true);
	let error = $state('');

	const categoryItems = $derived(
		CATEGORY_IDS.map((id) => ({ value: id, label: $t(`category.${id}` as MessageKey) }))
	);

	/** The label list lives only here, so the server hands the cell back untouched. */
	function resolveCategory(cell: string): string | null {
		const value = cell.trim().toLowerCase();
		const match = categoryItems.find(
			(item) => item.value.toLowerCase() === value || item.label.trim().toLowerCase() === value
		);
		return match ? match.value : null;
	}

	// The write boundary rejects a config that names a category no row uses, and one that omits a
	// category a row names, so the section shows exactly the categories the rows ask for.
	const usedCategories = $derived(CATEGORY_IDS.filter((id) => rows.some((row) => row.category === id)));

	const ERROR_KEYS: Record<string, MessageKey> = {
		task_not_draft: 'admin.error.task_not_draft',
		category_config_mismatch: 'admin.error.category_config_mismatch',
		invalid_duration_range: 'admin.error.invalid_duration_range',
		invalid_quality_thresholds: 'admin.error.invalid_quality_thresholds',
		unknown_aug_method: 'admin.error.unknown_aug_method',
		recipe_not_allowed: 'admin.error.recipe_not_allowed',
		invalid_aug_params: 'admin.error.invalid_aug_params',
		task_item_required: 'admin.error.task_item_required',
		import_failed: 'admin.error.import_failed',
		import_no_file: 'admin.error.import_no_file',
		import_unsupported_type: 'admin.error.import_unsupported_type',
		import_legacy_xls: 'admin.error.import_legacy_xls',
		import_empty: 'admin.error.import_empty',
		import_unreadable: 'admin.error.import_unreadable'
	};

	const STATUS_KEYS: Record<TaskStatus, MessageKey> = {
		draft: 'admin.tasks.status_draft',
		published: 'admin.tasks.status_published',
		archived: 'admin.tasks.status_archived'
	};

	function errorLabel(code: string): string {
		const key = ERROR_KEYS[code];
		return key ? $t(key) : code;
	}

	function readError(e: unknown, fallback: MessageKey): string {
		if (e instanceof AdminApiError) return errorLabel(e.detail);
		return e instanceof Error && e.message ? e.message : $t(fallback);
	}

	async function loadTasks() {
		loading = true;
		try {
			tasks = (await adminApi.getTasks()).items;
			error = '';
		} catch (e) {
			error = readError(e, 'admin.common.load_failed');
		} finally {
			loading = false;
		}
	}

	onMount(loadTasks);

	function addRow() {
		rows.push(newRow());
	}

	function removeRow(index: number) {
		if (rows.length === 1) {
			toast.error($t('admin.tasks.need_rows'));
			return;
		}
		rows.splice(index, 1);
	}

	function move(index: number, delta: number) {
		const target = index + delta;
		if (target < 0 || target >= rows.length) return;
		[rows[index], rows[target]] = [rows[target], rows[index]];
	}

	let importFile = $state<File | null>(null);
	let importInput = $state<HTMLInputElement | null>(null);
	let importing = $state(false);
	let importOutcome = $state<ImportOutcome | null>(null);
	let importAdded = $state(0);
	let importSkipped = $state<SkippedRow[]>([]);

	const IMPORT_PROBLEM_KEYS: Record<string, MessageKey> = {
		unknown_category: 'admin.tasks.import_problem.unknown_category',
		too_few_columns: 'admin.tasks.import_problem.too_few_columns',
		empty_category: 'admin.tasks.import_problem.empty_category',
		empty_text: 'admin.tasks.import_problem.empty_text',
		invalid_repeats: 'admin.tasks.import_problem.invalid_repeats'
	};

	function problemLabel(code: string): string {
		const key = IMPORT_PROBLEM_KEYS[code];
		return key ? $t(key) : code;
	}

	function onFilePicked(event: Event) {
		importInput = event.currentTarget as HTMLInputElement;
		importFile = importInput.files?.[0] ?? null;
		importOutcome = null;
		importSkipped = [];
	}

	async function importSheet() {
		if (!importFile) {
			toast.error($t('admin.tasks.import_choose_file'));
			return;
		}
		importing = true;
		const appended: Row[] = [];
		const skipped: SkippedRow[] = [];
		try {
			const outcome = await adminApi.importTask(importFile);
			if (outcome.kind === 'ok') {
				for (const item of outcome.rows) {
					if (item.problems.length || item.repeats === null) {
						skipped.push({
							row: item.row,
							problems: item.problems.length ? item.problems : ['invalid_repeats']
						});
						continue;
					}
					const category = resolveCategory(item.category);
					if (!category) {
						skipped.push({ row: item.row, problems: ['unknown_category'] });
						continue;
					}
					appended.push({
						uid: nextUid++,
						category,
						text: item.text,
						repeats: String(item.repeats)
					});
				}
				rows.push(...appended);
			}
			importOutcome = outcome;
			importAdded = appended.length;
			importSkipped = skipped;
			if (importInput) importInput.value = '';
			importFile = null;
		} catch {
			importOutcome = { kind: 'error', code: 'import_failed' };
			importAdded = 0;
			importSkipped = [];
		} finally {
			importing = false;
		}
	}

	const TEMPLATE_HEADERS: MessageKey[] = [
		'admin.tasks.import_column_category',
		'admin.tasks.import_column_text',
		'admin.tasks.import_column_quantity'
	];

	let downloadingTemplate = $state(false);

	/** The server writes the file and learns none of these words. */
	async function downloadTemplate() {
		downloadingTemplate = true;
		try {
			const blob = await adminApi.downloadTaskTemplate({
				headers: TEMPLATE_HEADERS.map((key) => $t(key)),
				categories: categoryItems.map((item) => item.label)
			});
			triggerDownload(blob, TASK_TEMPLATE_FILENAME);
		} catch (e) {
			toast.error(readError(e, 'admin.error.import_template_failed'));
		} finally {
			downloadingTemplate = false;
		}
	}
	function validationError(): MessageKey | null {
		if (!title.trim()) return 'admin.tasks.need_title';
		if (rows.some((row) => !row.category)) return 'admin.tasks.need_category';
		if (rows.some((row) => !row.text.trim())) return 'admin.tasks.need_text';
		if (rows.some((row) => !(Number(row.repeats) >= 1))) return 'admin.tasks.need_repeats';
		for (const id of usedCategories) {
			const block = config.categories[id];
			if (!(block.duration_min > 0 && block.duration_max > block.duration_min)) {
				return 'admin.tasks.need_duration';
			}
		}
		const quality = config.quality;
		if (!(quality.min_rms_dbfs < quality.min_peak_dbfs && quality.min_peak_dbfs < quality.max_peak_dbfs)) {
			return 'admin.tasks.need_quality';
		}
		return null;
	}

	function writeBody(): TaskWriteBody {
		return {
			title: title.trim(),
			items: rows.map((row) => ({
				category: row.category,
				text: row.text.trim(),
				repeats: Math.max(1, Math.trunc(Number(row.repeats)))
			})),
			config: writeConfig()
		};
	}

	/** A save sends the whole configuration, projected onto the categories the rows name. */
	function writeConfig(): TaskConfig {
		const categories: Record<string, CategoryConfig> = {};
		for (const id of usedCategories) categories[id] = config.categories[id];
		return { ...config, categories };
	}

	async function persist(): Promise<TaskDetail | null> {
		const invalid = validationError();
		if (invalid) {
			toast.error($t(invalid));
			return null;
		}
		const body = writeBody();
		return draftId === null ? adminApi.createTask(body) : adminApi.updateTask(draftId, body);
	}

	function resetForm() {
		title = '';
		draftId = null;
		nextUid = 0;
		rows = [newRow()];
		config = defaultTaskConfig();
	}

	async function saveDraft() {
		saving = true;
		try {
			const saved = await persist();
			if (!saved) return;
			draftId = saved.id;
			toast.success($t('admin.tasks.draft_saved'));
			await loadTasks();
		} catch (e) {
			toast.error(readError(e, 'admin.common.save_failed'));
		} finally {
			saving = false;
		}
	}

	async function publish() {
		publishing = true;
		try {
			const saved = await persist();
			if (!saved) return;
			await adminApi.publishTask(saved.id);
			toast.success($t('admin.tasks.published'));
			resetForm();
			await loadTasks();
		} catch (e) {
			toast.error(readError(e, 'admin.tasks.publish_failed'));
		} finally {
			publishing = false;
		}
	}

	async function editDraft(task: TaskSummary) {
		try {
			const detail = await adminApi.getTask(task.id);
			title = detail.title;
			draftId = detail.id;
			config = adoptTaskConfig(detail.config);
			rows = detail.items
				.slice()
				.sort((a, b) => a.position - b.position)
				.map((item) => ({
					uid: nextUid++,
					category: item.category,
					text: item.text,
					repeats: String(item.repeats)
				}));
			if (rows.length === 0) rows = [newRow()];
		} catch (e) {
			toast.error(readError(e, 'admin.common.load_failed'));
		}
	}

</script>

<svelte:head><title>{$t('admin.tasks.title')}</title></svelte:head>

<div class="space-y-4">
	<h1 class="text-2xl font-semibold">{$t('admin.tasks.title')}</h1>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardTitle class="text-base">{$t('admin.tasks.new')}</Card.CardTitle>
		</Card.CardHeader>
		<Card.CardContent class="space-y-4">
			<div class="grid gap-1.5">
				<label class="text-sm font-medium" for="task-title">{$t('admin.tasks.title_label')}</label>
				<Input
					id="task-title"
					bind:value={title}
					placeholder={$t('admin.tasks.title_placeholder')}
					dir="auto"
				/>
			</div>

			<div class="space-y-2">
				{#each rows as row, index (row.uid)}
					<div class="flex items-center gap-2">
						<Select bind:value={row.category} items={categoryItems} class="w-48 shrink-0" />
						<Input
							bind:value={row.text}
							placeholder={$t('admin.tasks.text_placeholder')}
							dir="auto"
						/>
						<Input
							bind:value={row.repeats}
							type="number"
							class="w-24 shrink-0"
							aria-label={$t('admin.tasks.repeats')}
						/>
						<Button
							variant="outline"
							size="icon"
							class="shrink-0"
							disabled={index === 0}
							aria-label={$t('admin.tasks.move_up')}
							onclick={() => move(index, -1)}
						>
							↑
						</Button>
						<Button
							variant="outline"
							size="icon"
							class="shrink-0"
							disabled={index === rows.length - 1}
							aria-label={$t('admin.tasks.move_down')}
							onclick={() => move(index, 1)}
						>
							↓
						</Button>
						<Button
							variant="outline"
							size="icon"
							class="shrink-0"
							aria-label={$t('admin.tasks.remove_row')}
							onclick={() => removeRow(index)}
						>
							×
						</Button>
					</div>
				{/each}
			</div>

			<div class="space-y-2 rounded-md border p-3">
				<p class="text-sm font-medium">{$t('admin.tasks.import_title')}</p>
				<p class="text-muted-foreground text-xs">{$t('admin.tasks.import_hint')}</p>
				<div class="flex flex-wrap items-center gap-2">
					<Input
						id="task-import-file"
						type="file"
						accept=".xlsx,.csv"
						class="max-w-xs"
						onchange={onFilePicked}
					/>
					<Button id="task-import" variant="outline" onclick={importSheet} disabled={importing}>
						{importing ? $t('admin.tasks.importing') : $t('admin.tasks.import')}
					</Button>
					<Button
						id="task-import-template"
						variant="outline"
						onclick={downloadTemplate}
						disabled={downloadingTemplate}
					>
						{$t('admin.tasks.import_template')}
					</Button>
				</div>
				{#if importOutcome}
					{#if importOutcome.kind === 'error'}
						<p class="text-destructive text-sm">{errorLabel(importOutcome.code)}</p>
					{:else}
						<p class="text-sm">
							{$t('admin.tasks.import_summary', {
								sheet: importOutcome.sheet,
								added: importAdded,
								skipped: importSkipped.length
							})}
						</p>
						{#if importOutcome.headerSkipped}
							<p class="text-muted-foreground text-xs">{$t('admin.tasks.import_header')}</p>
						{/if}
						{#if importSkipped.length}
							<ul class="text-muted-foreground list-inside list-disc space-y-1 text-xs">
								{#each importSkipped as item (item.row)}
									<li>
										{$t('admin.tasks.import_skipped_row', {
											row: item.row,
											reason: item.problems.map(problemLabel).join(', ')
										})}
									</li>
								{/each}
							</ul>
						{/if}
					{/if}
				{/if}
			</div>

			<TaskConfigEditor bind:config categories={usedCategories} />

			<div class="flex flex-wrap gap-2">
				<Button id="task-add-row" variant="outline" onclick={addRow}>
					{$t('admin.tasks.add_row')}
				</Button>
				<Button id="task-save-draft" onclick={saveDraft} disabled={saving || publishing}>
					{saving ? $t('admin.tasks.saving') : $t('admin.tasks.save_draft')}
				</Button>
				<Button
					id="task-publish"
					variant="secondary"
					onclick={publish}
					disabled={saving || publishing}
				>
					{publishing ? $t('admin.tasks.publishing') : $t('admin.tasks.publish')}
				</Button>
			</div>
		</Card.CardContent>
	</Card.Card>

	<Card.Card>
		<Card.CardHeader>
			<Card.CardTitle class="text-base">{$t('admin.tasks.existing')}</Card.CardTitle>
		</Card.CardHeader>
		<Card.CardContent>
			{#if loading}
				<p class="text-muted-foreground text-sm">{$t('app.loading')}</p>
			{:else if error}
				<p class="text-destructive text-sm">{error}</p>
			{:else if tasks.length === 0}
				<p class="text-muted-foreground text-sm">{$t('admin.tasks.empty')}</p>
			{:else}
				<Table>
					<TableHeader>
						<TableRow>
							<TableHead>{$t('admin.tasks.col_title')}</TableHead>
							<TableHead>{$t('admin.tasks.col_status')}</TableHead>
							<TableHead>{$t('admin.tasks.col_rows')}</TableHead>
							<TableHead>{$t('admin.tasks.col_repeats')}</TableHead>
							<TableHead>{$t('admin.tasks.col_done')}</TableHead>
							<TableHead>{$t('admin.tasks.col_created')}</TableHead>
							<TableHead></TableHead>
						</TableRow>
					</TableHeader>
					<TableBody>
						{#each tasks as task}
							<TableRow>
								<TableCell dir="auto">{task.title}</TableCell>
								<TableCell>
									<Badge variant={task.status === 'published' ? 'default' : 'secondary'}>
										{$t(STATUS_KEYS[task.status])}
									</Badge>
								</TableCell>
								<TableCell>{$t('admin.tasks.rows', { count: task.item_count })}</TableCell>
								<TableCell>
									{$t('admin.tasks.repeat_total', { total: task.total_repeats })}
								</TableCell>
								<TableCell>
									{$t('admin.tasks.done_of', {
										done: task.completed_repeats,
										total: task.total_repeats
									})}
								</TableCell>
								<TableCell class="text-xs">{task.created_at.slice(0, 16)}</TableCell>
								<TableCell>
									<div class="flex justify-end gap-2">
										{#if task.status === 'draft'}
											<Button size="sm" variant="outline" onclick={() => editDraft(task)}>
												{$t('admin.tasks.edit')}
											</Button>
										{/if}
										<Button size="sm" variant="outline" href={`/admin/export?task_id=${task.id}`}>
											{$t('admin.nav.export')}
										</Button>
									</div>
								</TableCell>
							</TableRow>
						{/each}
					</TableBody>
				</Table>
			{/if}
		</Card.CardContent>
	</Card.Card>
</div>
