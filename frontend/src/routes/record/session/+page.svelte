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
  import { Card, CardContent, CardHeader, CardTitle } from '$lib/components/ui/card/index.js';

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
  <p class="text-center text-slate-500">加载会话…</p>
{:else if session && progress && task}
  <div class="mb-4 flex items-center justify-between">
    <div class="text-sm text-slate-600">
      <span class="font-medium text-slate-900">{session.name}</span>
      · {genderLabels[session.gender] ?? session.gender} · {session.age}
    </div>
    <Button variant="outline" size="sm" onclick={editInfo}>修改信息</Button>
  </div>

  <div class="grid gap-6 lg:grid-cols-[320px_1fr]">
    <aside class="space-y-4">
      <ProgressPanel {progress} {legend} />
      <GuidelinesAccordion {legend} />
      <div class="hidden lg:block">
        <HistoryList items={history} />
      </div>
    </aside>

    <section class="space-y-4 pb-64 lg:pb-0">
      {#key task.wake_word}
        <TaskCard
          categoryLabel={task.category_label}
          wakeWord={task.wake_word}
          completed={task.completed}
        />
        <SamplePlayer src={task.sample_audio_url} />

        {#if task.completed}
          <Card class="border-emerald-200 bg-emerald-50">
            <CardHeader>
              <CardTitle class="text-emerald-800">感谢参与！</CardTitle>
            </CardHeader>
            <CardContent>
              <p class="text-sm text-emerald-700">您已完成全部采集任务，感谢您的贡献。</p>
            </CardContent>
          </Card>
        {:else}
          <RecordControls
            sticky
            bind:this={recorderRef}
            category={task.category}
            {categories}
            disabled={submitting}
            onblob={(b) => (blob = b)}
          >
            {#snippet actions()}
              <Button variant="outline" size="sm" class="max-lg:flex-1 max-lg:text-xs" onclick={skipTask}>
                跳过此条
              </Button>
              <Button
                size="sm"
                class="max-lg:flex-1 max-lg:text-xs"
                disabled={!blob || submitting}
                onclick={submitRecording}
              >
                {submitting ? '提交中…' : '✅ 提交本条录音'}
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
  <p class="text-center text-slate-500">会话无效，请返回第一步。</p>
{/if}
