<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { toast } from 'svelte-sonner';
  import {
    api,
    clearSession,
    loadSession,
    type HistoryItem,
    type ProgressResponse,
    type StoredSession,
    type TaskResponse
  } from '$lib/api/client';
  import type { CategoryConfig } from '$lib/recorder/lingua';
  import TaskCard from '$lib/components/TaskCard.svelte';
  import SamplePlayer from '$lib/components/SamplePlayer.svelte';
  import RecordControls from '$lib/components/RecordControls.svelte';
  import ProgressPanel from '$lib/components/ProgressPanel.svelte';
  import HistoryList from '$lib/components/HistoryList.svelte';
  import GuidelinesAccordion from '$lib/components/GuidelinesAccordion.svelte';
  import { Button } from '$lib/components/ui/button/index.js';

  const genderLabels: Record<string, string> = {
    male: '男',
    female: '女'
  };

  let session = $state<StoredSession | null>(null);
  let progress = $state<ProgressResponse | null>(null);
  let task = $state<TaskResponse | null>(null);
  let history = $state<HistoryItem[]>([]);
  let legend = $state('');
  let categories = $state<Record<string, CategoryConfig>>({});
  let blob = $state<Blob | null>(null);
  let submitting = $state(false);
  let loading = $state(true);
  let recorderRef = $state<RecordControls | null>(null);

  onMount(async () => {
    session = loadSession();
    if (!session) {
      await goto('/record');
      return;
    }
    try {
      const cfg = await api.getConfig();
      legend = cfg.category_legend;
      categories = cfg.categories as Record<string, CategoryConfig>;
      await refresh();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : '加载失败');
    } finally {
      loading = false;
    }
  });

  async function refresh() {
    if (!session) return;
    progress = await api.getProgress(session.sessionId);
    task = await api.getNextTask(session.sessionId);
    const hist = await api.getHistory(session.sessionId);
    history = hist.items;
  }

  async function submitRecording() {
    if (!session || !task?.category || !blob) {
      toast.error('请先完成录音');
      return;
    }
    submitting = true;
    try {
      const res = await api.submitRecording(
        session.sessionId,
        task.category,
        task.wake_word,
        blob
      );
      if (res.success) {
        toast.success(res.message);
        recorderRef?.reset();
        blob = null;
        await refresh();
      } else {
        const detail = res.errors.length ? res.errors.join('\n') : res.message;
        toast.error(res.message, { description: detail !== res.message ? detail : undefined });
        recorderRef?.reset();
        blob = null;
      }
    } catch (e) {
      toast.error(e instanceof Error ? e.message : '提交失败');
    } finally {
      submitting = false;
    }
  }

  async function skipTask() {
    recorderRef?.reset();
    blob = null;
    await refresh();
  }

  function editInfo() {
    clearSession();
    goto('/record');
  }
</script>

{#if loading}
  <p class="py-16 text-center text-sm text-studio-muted">加载会话…</p>
{:else if session && progress && task}
  <div class="mb-6 flex flex-wrap items-center justify-between gap-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="font-serif text-lg font-medium text-studio-ink">{session.name}</span>
      <span class="chip">{genderLabels[session.gender] ?? session.gender}</span>
      <span class="chip">{session.age}</span>
    </div>
    <Button
      variant="outline"
      size="sm"
      class="rounded-xl border-studio-border text-studio-muted hover:text-studio-ink"
      onclick={editInfo}
    >
      修改信息
    </Button>
  </div>

  <div class="grid gap-6 lg:grid-cols-[300px_1fr]">
    <aside class="space-y-4">
      <ProgressPanel {progress} {legend} />
      <GuidelinesAccordion {legend} />
      <div class="hidden lg:block">
        <HistoryList items={history} />
      </div>
    </aside>

    <section class="space-y-5 pb-64 lg:pb-0">
      {#key task.wake_word}
        <TaskCard
          categoryLabel={task.category_label}
          wakeWord={task.wake_word}
          completed={task.completed}
        />
        <SamplePlayer src={task.sample_audio_url} />

        {#if !task.completed}
          <RecordControls
            sticky
            bind:this={recorderRef}
            category={task.category}
            {categories}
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
                跳过此条
              </Button>
              <Button
                size="sm"
                class="max-lg:flex-1 rounded-xl bg-studio-accent hover:bg-[#195850]"
                disabled={!blob || submitting}
                onclick={submitRecording}
              >
                {submitting ? '提交中…' : '提交本条录音'}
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
    <p class="text-sm text-studio-muted">会话无效，请返回第一步。</p>
    <a href="/record" class="btn-secondary mt-4 inline-flex">返回填写信息</a>
  </div>
{/if}
