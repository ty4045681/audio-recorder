<script lang="ts">
  import { goto } from '$app/navigation';
  import { onMount } from 'svelte';
  import { api, saveSession, type ConfigResponse } from '$lib/api/client';
  import SpeakerForm from '$lib/components/SpeakerForm.svelte';

  let config = $state<ConfigResponse | null>(null);
  let loading = $state(true);
  let submitting = $state(false);
  let error = $state('');

  let name = $state('');
  let gender = $state('male');
  let age = $state('26~35');
  let env = $state('办公室');
  let micDist = $state('中 (15-25cm)');

  onMount(async () => {
    try {
      config = await api.getConfig();
    } catch (e) {
      error = e instanceof Error ? e.message : '加载配置失败';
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
      error = '姓名不能为空';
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
      error = e instanceof Error ? e.message : '创建会话失败';
    } finally {
      submitting = false;
    }
  }
</script>

{#if loading}
  <p class="py-16 text-center text-sm text-studio-muted">加载中…</p>
{:else if config}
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
  <p class="py-16 text-center text-sm text-red-700">{error || '无法加载配置'}</p>
{/if}
