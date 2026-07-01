<script lang="ts">
	import { goto } from '$app/navigation';
	import { toast } from 'svelte-sonner';
	import { setAdminToken } from '$lib/stores/auth';
	import { adminApi } from '$lib/api/admin';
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
			toast.success('登录成功');
			await goto('/admin');
		} catch {
			toast.error('密码错误');
		} finally {
			loading = false;
		}
	}
</script>

<div class="flex min-h-screen items-center justify-center bg-muted/40 p-4">
	<Card.Card class="w-full max-w-sm">
		<Card.CardHeader>
			<Card.CardTitle>管理端登录</Card.CardTitle>
			<Card.CardDescription>输入管理员密码以访问 Dashboard</Card.CardDescription>
		</Card.CardHeader>
		<Card.CardContent>
			<form class="space-y-4" onsubmit={submit}>
        <Input type="password" bind:value={password} placeholder="密码" />
				<Button type="submit" class="w-full" disabled={loading || !password}>
					{loading ? '登录中…' : '登录'}
				</Button>
			</form>
		</Card.CardContent>
	</Card.Card>
</div>
