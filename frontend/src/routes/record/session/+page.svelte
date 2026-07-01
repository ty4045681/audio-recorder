<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import {
    api,
    clearSession,
    loadSession,
    type HistoryItem,
    type ProgressResponse,
    type TaskResponse
  } from '$lib/api/client';
  import TaskCard from '$lib/components/TaskCard.svelte';
  import SamplePlayer from '$lib/components/SamplePlayer.svelte';
  import RecordControls from '$lib/components/RecordControls.svelte';
  import ProgressPanel from '$lib/components/ProgressPanel.svelte';
  import HistoryList from '$lib/components/HistoryList.svelte';
  import GuidelinesAccordion from '$lib/components/GuidelinesAccordion.svelte';

  let session = loadSession();
  let progress = $state<ProgressResponse | null>(null);
  let task = $state<TaskResponse | null>(null);
  let history = $state<HistoryItem[]>([]);
  let legend = $state('');
  let blob = $state<Blob | null>(null);
  let submitting = $state(false);
  let toast = $state<{ type: 'ok' | 'err'; text: string } | null>(null);
  let loading = $state(true);

  onMount(async () => {
    if (!session) {
      await goto('/record');
      return;
    }
    try {
      const cfg = await api.getConfig();
      legend = cfg.category_legend;
      await refresh();
    } catch (e) {
      toast = { type: 'err', text: e instanceof Error ? e.message : '加载失败' };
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
      toast = { type: 'err', text: '请先完成录音' };
      return;
    }
    submitting = true;
    toast = null;
    try {
      const res = await api.submitRecording(
        session.sessionId,
        task.category,
        task.wake_word,
        blob
      );
      if (res.success) {
        toast = { type: 'ok', text: res.message };
        blob = null;
        await refresh();
      } else {
        const detail = res.errors.length ? res.errors.join('\n') : res.message;
        toast = { type: 'err', text: detail };
      }
    } catch (e) {
      toast = { type: 'err', text: e instanceof Error ? e.message : '提交失败' };
    } finally {
      submitting = false;
    }
  }

  async function skipTask() {
    blob = null;
    toast = null;
    await refresh();
  }

  function editInfo() {
    clearSession();
    goto('/record');
  }
</script>

{#if loading}
  <p class="text-center text-slate-500">加载会话…</p>
{:else if session && progress && task}
  <div class="mb-4 flex items-center justify-between">
    <div class="text-sm text-slate-600">
      <span class="font-medium text-slate-900">{session.name}</span>
      · {session.gender} · {session.age}
    </div>
    <button type="button" class="btn-secondary text-xs" onclick={editInfo}>修改信息</button>
  </div>

  {#if toast}
    <div
      class="mb-4 rounded-lg border px-4 py-3 text-sm whitespace-pre-wrap"
      class:border-emerald-200={toast.type === 'ok'}
      class:bg-emerald-50={toast.type === 'ok'}
      class:text-emerald-800={toast.type === 'ok'}
      class:border-red-200={toast.type === 'err'}
      class:bg-red-50={toast.type === 'err'}
      class:text-red-800={toast.type === 'err'}
    >
      {toast.text}
    </div>
  {/if}

  <div class="grid gap-6 lg:grid-cols-[320px_1fr]">
    <aside class="space-y-4">
      <ProgressPanel {progress} {legend} />
      <GuidelinesAccordion {legend} />
      <div class="hidden lg:block">
        <HistoryList items={history} />
      </div>
    </aside>

    <section class="space-y-4 pb-28 lg:pb-0">
      <TaskCard
        categoryLabel={task.category_label}
        wakeWord={task.wake_word}
        completed={task.completed}
      />
      <SamplePlayer src={task.sample_audio_url} />

      <div class="hidden lg:block">
        <RecordControls disabled={task.completed || submitting} onblob={(b) => (blob = b)} />
        <div class="mt-4 flex gap-2">
          <button type="button" class="btn-secondary" disabled={task.completed} onclick={skipTask}>
            跳过此条
          </button>
          <button
            type="button"
            class="btn-primary"
            disabled={!blob || submitting || task.completed}
            onclick={submitRecording}
          >
            {submitting ? '提交中…' : '✅ 提交本条录音'}
          </button>
        </div>
      </div>

      <div class="lg:hidden">
        <HistoryList items={history} />
      </div>
    </section>
  </div>

  <!-- Mobile sticky recorder -->
  <div class="lg:hidden">
    <RecordControls sticky disabled={task.completed || submitting} onblob={(b) => (blob = b)} />
    <div class="fixed bottom-[9.5rem] left-0 right-0 z-30 flex justify-center gap-2 px-4">
      <button type="button" class="btn-secondary text-xs" disabled={task.completed} onclick={skipTask}>
        跳过
      </button>
      <button
        type="button"
        class="btn-primary text-xs"
        disabled={!blob || submitting || task.completed}
        onclick={submitRecording}
      >
        {submitting ? '提交…' : '提交录音'}
      </button>
    </div>
  </div>
{:else}
  <p class="text-center text-slate-500">会话无效，请返回第一步。</p>
{/if}
