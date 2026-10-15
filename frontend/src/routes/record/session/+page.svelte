<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { toast } from 'svelte-sonner';
  import {
    api,
    clearSession,
    loadSession,
    type Choice,
    type HistoryItem,
    type ProgressResponse,
    type RecordParams,
    type RecordingSubmitResponse,
    type StoredSession,
    type TaskResponse
  } from '$lib/api/client';
  import { locale, t, type MessageKey } from '$lib/i18n';
  import TaskCard from '$lib/components/TaskCard.svelte';
  import SamplePlayer from '$lib/components/SamplePlayer.svelte';
  import RecordControls from '$lib/components/RecordControls.svelte';
  import ProgressPanel from '$lib/components/ProgressPanel.svelte';
  import HistoryList from '$lib/components/HistoryList.svelte';
  import GuidelinesAccordion from '$lib/components/GuidelinesAccordion.svelte';
  import { Button } from '$lib/components/ui/button/index.js';

  let session = $state<StoredSession | null>(null);
  let progress = $state<ProgressResponse | null>(null);
  let task = $state<TaskResponse | null>(null);
  let history = $state<HistoryItem[]>([]);
  let genderChoices = $state<Choice[]>([]);
  let blob = $state<Blob | null>(null);
  let submitting = $state(false);
  let loading = $state(true);
  let recorderRef = $state<RecordControls | null>(null);

  const complete = $derived(task?.complete_reason != null);
  const genderLabel = $derived(genderChoices.find((c) => c.value === session?.gender)?.key ?? null);
  const categoryLabel = $derived.by(() => {
    if (!task?.category) return '';
    const key = `category.${task.category}` as MessageKey;
    const label = $t(key);
    return label === key ? task.category : label;
  });

  onMount(async () => {
    session = loadSession();
    if (!session) {
      await goto('/record');
      return;
    }
    try {
      const cfg = await api.getConfig();
      genderChoices = cfg.gender_choices;
      await refresh();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : $t('record.session.load_failed'));
    } finally {
      loading = false;
    }
  });

  async function refresh(after?: number | null) {
    if (!session) return;
    progress = await api.getProgress(session.sessionId);
    task = await api.getNextTask(session.sessionId, after);
    const hist = await api.getHistory(session.sessionId);
    history = hist.items;
  }

  const FIXED2: Intl.NumberFormatOptions = { minimumFractionDigits: 2, maximumFractionDigits: 2 };
  const WHOLE: Intl.NumberFormatOptions = { maximumFractionDigits: 0 };

  const PARAM_FORMATS: Partial<Record<MessageKey, Record<string, Intl.NumberFormatOptions>>> = {
    'record.success.saved': { duration: FIXED2, aug_count: WHOLE },
    'qc.too_short': { duration: FIXED2, min: FIXED2, max: FIXED2 },
    'qc.too_long': { duration: FIXED2, min: FIXED2, max: FIXED2 },
    'qc.clipping': { peak: FIXED2, max: FIXED2 },
    'qc.peak_too_low': { peak: FIXED2, min: FIXED2 },
    'qc.rms_too_low': { rms: FIXED2, min: FIXED2 },
    'qc.too_much_silence': { ratio: WHOLE, min: WHOLE }
  };

  function formatParams(key: MessageKey, params: RecordParams): Record<string, string> {
    const formats = PARAM_FORMATS[key] ?? {};
    const tag = $locale === 'zh' ? 'zh-CN' : 'en-US';
    return Object.fromEntries(
      Object.entries(params).map(([name, value]) => [
        name,
        typeof value === 'number' ? value.toLocaleString(tag, formats[name] ?? {}) : value
      ])
    );
  }

  function showSubmitResult(res: RecordingSubmitResponse) {
    const key: MessageKey = res.code ?? 'record.session.submit_failed';
    const message = $t(key, formatParams(key, res.params));
    if (res.success) {
      toast.success(message);
      return;
    }
    const issues = res.errors.map((issue) =>
      $t(issue.code, formatParams(issue.code, issue.params))
    );
    toast.error(message, { description: issues.length ? issues.join('\n') : undefined });
  }

  async function submitRecording() {
    if (!session || !task?.category || !blob) {
      toast.error($t('record.session.need_recording'));
      return;
    }
    submitting = true;
    try {
      const res = await api.submitRecording(
        session.sessionId,
        task.category,
        task.text,
        task.task_item_id,
        blob
      );
      showSubmitResult(res);
      recorderRef?.reset();
      blob = null;
      if (res.success) await refresh();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : $t('record.session.submit_failed'));
    } finally {
      submitting = false;
    }
  }

  async function skipTask() {
    recorderRef?.reset();
    blob = null;
    await refresh(task?.task_item_id ?? null);
  }

  function editInfo() {
    clearSession();
    goto('/record');
  }
</script>

{#if loading}
  <p class="py-16 text-center text-sm text-studio-muted">{$t('record.session.loading')}</p>
{:else if session && progress && task}
  <div class="mb-6 flex flex-wrap items-center justify-between gap-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="font-serif text-lg font-medium text-studio-ink" dir="auto">{session.name}</span>
      <span class="chip">{genderLabel ? $t(genderLabel) : session.gender}</span>
      <span class="chip">{session.age}</span>
      {#if task.task_title}
        <span class="chip" dir="auto">{task.task_title}</span>
      {/if}
    </div>
    <Button
      variant="outline"
      size="sm"
      class="rounded-xl border-studio-border text-studio-muted hover:text-studio-ink"
      onclick={editInfo}
    >
      {$t('record.session.edit_info')}
    </Button>
  </div>

  <div class="grid gap-6 lg:grid-cols-[300px_1fr]">
    <aside class="space-y-4">
      <ProgressPanel {progress} />
      <GuidelinesAccordion />
      <div class="hidden lg:block">
        <HistoryList items={history} />
      </div>
    </aside>

    <section class="space-y-5 pb-80 lg:pb-0">
      {#key task.task_item_id}
        <TaskCard
          categoryLabel={categoryLabel}
          text={task.text}
          completeReason={task.complete_reason}
        />
        <SamplePlayer src={task.sample_audio_url} />

        {#if !complete}
          <RecordControls
            sticky
            bind:this={recorderRef}
            disabled={submitting}
            onblob={(b) => (blob = b)}
          >
            {#snippet actions()}
              <Button
                variant="outline"
                size="sm"
                class="max-lg:flex-1 rounded-xl border-studio-border"
                onclick={skipTask}
              >
                {$t('record.session.skip')}
              </Button>
              <Button
                size="sm"
                class="max-lg:flex-1 rounded-xl bg-studio-accent hover:bg-[#195850]"
                disabled={!blob || submitting}
                onclick={submitRecording}
              >
                {submitting ? $t('record.session.submitting') : $t('record.submit')}
              </Button>
            {/snippet}
          </RecordControls>
        {/if}
      {/key}

      <div class="lg:hidden">
        <HistoryList items={history} />
      </div>
    </section>
  </div>
{:else}
  <div class="py-16 text-center">
    <p class="text-sm text-studio-muted">{$t('record.session.invalid')}</p>
    <a href="/record" class="btn-secondary mt-4 inline-flex">{$t('record.session.back')}</a>
  </div>
{/if}
