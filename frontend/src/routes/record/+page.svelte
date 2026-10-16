<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { api, saveSession, type ActiveTask, type ConfigResponse } from '$lib/api/client';
  import SpeakerForm from '$lib/components/SpeakerForm.svelte';
  import { t } from '$lib/i18n';

  let config = $state<ConfigResponse | null>(null);
  let activeTask = $state<ActiveTask | null>(null);
  let loading = $state(true);
  let submitting = $state(false);
  let error = $state('');

  let name = $state('');
  let gender = $state('male');
  let age = $state('26~35');
  let env = $state('');
  let micDist = $state('');

  onMount(async () => {
    try {
      const [cfg, task] = await Promise.all([api.getConfig(), api.getActiveTask()]);
      config = cfg;
      activeTask = task;
      env = cfg.env_choices[0]?.value ?? '';
      micDist = cfg.mic_dist_choices[0]?.value ?? '';
    } catch (e) {
      error = e instanceof Error ? e.message : $t('record.form.load_failed');
    } finally {
      loading = false;
    }
  });

  async function handleSubmit(data: {
    name: string;
    gender: string;
    age: string;
    env: string;
    micDist: string;
  }) {
    if (!data.name) {
      error = $t('record.form.name_required');
      return;
    }
    submitting = true;
    error = '';
    try {
      const session = await api.createSession({
        name: data.name,
        gender: data.gender,
        age: data.age,
        env: data.env,
        mic_dist: data.micDist
      });
      saveSession({
        sessionId: session.session_id,
        name: session.name,
        gender: session.gender,
        age: session.age,
        env: session.env,
        micDist: session.mic_dist
      });
      await goto('/record/session');
    } catch (e) {
      error = e instanceof Error ? e.message : $t('record.form.create_failed');
    } finally {
      submitting = false;
    }
  }
</script>

{#if loading}
  <p class="py-16 text-center text-sm text-studio-muted">{$t('app.loading')}</p>
{:else if config}
  <div class="mx-auto mb-6 max-w-xl">
    <div class="card-quiet">
      <p class="section-label mb-1">{$t('record.task.eyebrow')}</p>
      {#if activeTask}
        <h2 class="font-serif text-lg font-medium text-studio-ink" dir="auto">{activeTask.title}</h2>
        <p class="mt-1 text-sm text-studio-muted">
          {$t('record.task.lines', { count: activeTask.items.length })}
        </p>
      {:else}
        <p class="mt-1 text-sm text-studio-muted">{$t('record.task.none')}</p>
      {/if}
    </div>
  </div>
  <SpeakerForm
    {config}
    bind:name
    bind:gender
    bind:age
    bind:env
    bind:micDist
    error={error}
    loading={submitting}
    onsubmit={handleSubmit}
  />
{:else}
  <p class="py-16 text-center text-sm text-red-700">{error || $t('record.form.config_unavailable')}</p>
{/if}
