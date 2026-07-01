import { redirect } from '@sveltejs/kit';
import { browser } from '$app/environment';
import { getAdminToken } from '$lib/stores/auth';

export const ssr = false;

export function load({ url }) {
	if (!browser) return {};

	const isLogin = url.pathname === '/admin/login';
	const token = getAdminToken();

	if (!isLogin && !token) {
		throw redirect(302, '/admin/login');
	}
	if (isLogin && token) {
		throw redirect(302, '/admin');
	}
	return {};
}
