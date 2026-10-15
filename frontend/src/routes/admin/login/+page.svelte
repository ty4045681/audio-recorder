<script lang="ts">
	import { goto } from '$app/navigation';
	import { toast } from 'svelte-sonner';
	import { setAdminToken } from '$lib/stores/auth';
	import { adminApi } from '$lib/api/admin';
	import { t } from '$lib/i18n';
	import { Button } from '$lib/components/ui/button/index.js';
	import { Input } from '$lib/components/ui/input/index.js';
	import * as Card from '$lib/components/ui/card/index.js';

	let password = $state('');
	let loading = $state(false);

	async function submit(e: Event) {
		e.preventDefault();
		loading = true;
		try {
			const data = await adminApi.login(password);
			setAdminToken(data.access_token);
			toast.success($t('admin.login.success'));
			await goto('/admin');
		} catch {
			toast.error($t('admin.login.invalid'));
		} finally {
			loading = false;
		}
	}
</script>

<svelte:head><title>{$t('admin.login.title')}</title></svelte:head>

<div class="flex min-h-screen items-center justify-center bg-muted/40 p-4">
	<Card.Card class="w-full max-w-sm">
		<Card.CardHeader>
			<Card.CardTitle>{$t('admin.login.title')}</Card.CardTitle>
			<Card.CardDescription>{$t('admin.login.description')}</Card.CardDescription>
		</Card.CardHeader>
		<Card.CardContent>
			<form class="space-y-4" onsubmit={submit}>
				<Input type="password" bind:value={password} placeholder={$t('admin.login.password')} />
				<Button type="submit" class="w-full" disabled={loading || !password}>
					{loading ? $t('admin.login.submitting') : $t('admin.login.submit')}
				</Button>
			</form>
		</Card.CardContent>
	</Card.Card>
</div>
