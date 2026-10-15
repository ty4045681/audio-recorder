<script lang="ts">
  import type { ConfigResponse } from '$lib/api/client';
  import { t } from '$lib/i18n';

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

  let {
    config,
    name = $bindable(''),
    gender = $bindable('male'),
    age = $bindable('26~35'),
    env = $bindable(''),
    micDist = $bindable(''),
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
    <p class="section-label mb-3">{$t('record.form.step')}</p>
    <h1 class="font-serif text-[2rem] font-medium leading-tight tracking-tight text-studio-ink sm:text-[2.35rem]">
      {$t('record.form.title')}
    </h1>
    <p class="mx-auto mt-3 max-w-md text-sm leading-relaxed text-studio-muted">
      {$t('record.form.subtitle')}
    </p>
  </div>

  <form class="card space-y-6" onsubmit={handleSubmit}>
    {#if error}
      <div class="rounded-xl border border-red-200/80 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>
    {/if}

    <div>
      <label class="label" for="name">{$t('record.form.name')}</label>
      <input
        id="name"
        class="input"
        bind:value={name}
        placeholder={$t('record.form.name_placeholder')}
        dir="auto"
        required
      />
    </div>

    <div class="grid gap-5 sm:grid-cols-2">
      <div>
        <span class="label">{$t('record.form.gender')}</span>
        <div class="flex gap-3 pt-0.5">
          {#each config.gender_choices as choice}
            <label
              class="flex flex-1 cursor-pointer items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm transition"
              class:border-studio-accent={gender === choice.value}
              class:bg-studio-accent-soft={gender === choice.value}
              class:text-studio-accent={gender === choice.value}
              class:border-studio-border={gender !== choice.value}
              class:bg-white={gender !== choice.value}
            >
              <input
                type="radio"
                name="gender"
                value={choice.value}
                bind:group={gender}
                class="sr-only"
              />
              {$t(choice.key)}
            </label>
          {/each}
        </div>
      </div>
      <div>
        <label class="label" for="age">{$t('record.form.age')}</label>
        <select id="age" class="input" bind:value={age}>
          {#each config.age_choices as choice}
            <option value={choice.value}>{$t(choice.key)}</option>
          {/each}
        </select>
      </div>
    </div>

    <div class="grid gap-5 sm:grid-cols-2">
      <div>
        <label class="label" for="env">{$t('record.form.env')}</label>
        <select id="env" class="input" bind:value={env}>
          {#each config.env_choices as choice}
            <option value={choice.value}>{$t(choice.key)}</option>
          {/each}
        </select>
      </div>
      <div>
        <label class="label" for="mic">{$t('record.form.mic')}</label>
        <select id="mic" class="input" bind:value={micDist}>
          {#each config.mic_dist_choices as choice}
            <option value={choice.value}>{$t(choice.key)}</option>
          {/each}
        </select>
      </div>
    </div>

    <button type="submit" class="btn-primary w-full" disabled={loading || !name.trim()}>
      {loading ? $t('record.form.submitting') : $t('record.form.enter')}
    </button>
  </form>
</div>
