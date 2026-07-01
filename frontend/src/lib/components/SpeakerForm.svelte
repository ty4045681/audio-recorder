<script lang="ts">
  import type { ConfigResponse } from '$lib/api/client';

  interface Props {
    config: ConfigResponse;
    name?: string;
    gender?: string;
    age?: string;
    env?: string;
    micDist?: string;
    error?: string;
    loading?: boolean;
    onsubmit: (data: {
      name: string;
      gender: string;
      age: string;
      env: string;
      micDist: string;
    }) => void;
  }

  const genderLabels: Record<string, string> = { male: '男', female: '女' };

  let {
    config,
    name = $bindable(''),
    gender = $bindable('male'),
    age = $bindable('26~35'),
    env = $bindable('办公室'),
    micDist = $bindable('中 (15-25cm)'),
    error = '',
    loading = false,
    onsubmit
  }: Props = $props();

  function handleSubmit(e: Event) {
    e.preventDefault();
    onsubmit({ name: name.trim(), gender, age, env, micDist });
  }
</script>

<form class="card mx-auto max-w-lg space-y-5" onsubmit={handleSubmit}>
  <div>
    <h1 class="text-2xl font-semibold text-slate-900">KWS 测试集采集</h1>
    <p class="mt-1 text-sm text-slate-600">第一步：填写个人信息</p>
  </div>

  {#if error}
    <div class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>
  {/if}

  <div>
    <label class="label" for="name">姓名</label>
    <input id="name" class="input" bind:value={name} placeholder="请输入姓名" required />
  </div>

  <div class="grid gap-4 sm:grid-cols-2">
    <div>
      <span class="label">性别</span>
      <div class="flex gap-4 pt-1">
        {#each config.gender_choices as g}
          <label class="flex items-center gap-2 text-sm">
            <input type="radio" name="gender" value={g} bind:group={gender} />
            {genderLabels[g] ?? g}
          </label>
        {/each}
      </div>
    </div>
    <div>
      <label class="label" for="age">年龄段</label>
      <select id="age" class="input" bind:value={age}>
        {#each config.age_choices as a}
          <option value={a}>{a}</option>
        {/each}
      </select>
    </div>
  </div>

  <div class="grid gap-4 sm:grid-cols-2">
    <div>
      <label class="label" for="env">录音环境</label>
      <select id="env" class="input" bind:value={env}>
        {#each config.env_choices as e}
          <option value={e}>{e}</option>
        {/each}
      </select>
    </div>
    <div>
      <label class="label" for="mic">麦克风距离</label>
      <select id="mic" class="input" bind:value={micDist}>
        {#each config.mic_dist_choices as m}
          <option value={m}>{m}</option>
        {/each}
      </select>
    </div>
  </div>

  <button type="submit" class="btn-primary w-full" disabled={loading || !name.trim()}>
    {loading ? '创建会话…' : '进入录制'}
  </button>
</form>
