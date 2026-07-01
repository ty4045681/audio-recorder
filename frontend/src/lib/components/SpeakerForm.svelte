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

<div class="mx-auto max-w-xl">
  <div class="mb-8 text-center">
    <p class="section-label mb-3">Step 01</p>
    <h1 class="font-serif text-[2rem] font-medium leading-tight tracking-tight text-studio-ink sm:text-[2.35rem]">
      开始一次语音采集
    </h1>
    <p class="mx-auto mt-3 max-w-md text-sm leading-relaxed text-studio-muted">
      填写基本信息后进入录音界面。
    </p>
  </div>

  <form class="card space-y-6" onsubmit={handleSubmit}>
    {#if error}
      <div class="rounded-xl border border-red-200/80 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>
    {/if}

    <div>
      <label class="label" for="name">姓名</label>
      <input id="name" class="input" bind:value={name} placeholder="请输入姓名" required />
    </div>

    <div class="grid gap-5 sm:grid-cols-2">
      <div>
        <span class="label">性别</span>
        <div class="flex gap-3 pt-0.5">
          {#each config.gender_choices as g}
            <label
              class="flex flex-1 cursor-pointer items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm transition"
              class:border-studio-accent={gender === g}
              class:bg-studio-accent-soft={gender === g}
              class:text-studio-accent={gender === g}
              class:border-studio-border={gender !== g}
              class:bg-white={gender !== g}
            >
              <input type="radio" name="gender" value={g} bind:group={gender} class="sr-only" />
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

    <div class="grid gap-5 sm:grid-cols-2">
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
</div>
