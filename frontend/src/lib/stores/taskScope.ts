import { get, writable } from 'svelte/store';

const PARAM = 'task_id';

function idFrom(value: string | null): number | null {
	if (value === null) return null;
	const id = Number(value);
	return Number.isInteger(id) && id > 0 ? id : null;
}

function fromUrl(): number | null {
	if (typeof window === 'undefined') return null;
	return idFrom(new URLSearchParams(window.location.search).get(PARAM));
}

function writeUrl(id: number | null): void {
	if (typeof window === 'undefined') return;
	const url = new URL(window.location.href);
	if (id === null) url.searchParams.delete(PARAM);
	else url.searchParams.set(PARAM, String(id));
	history.replaceState(history.state, '', `${url.pathname}${url.search}${url.hash}`);
}

/** The task every admin page reports on; null means every task. The URL mirrors it. */
export const taskScope = writable<number | null>(fromUrl());

/** Rewriting the query instead of navigating keeps the picker from reloading the page. */
export function setTaskScope(id: number | null): void {
	writeUrl(id);
	taskScope.set(id);
}

/** A shared link carries the filter; otherwise the in-session pick survives navigation. */
export function initTaskScope(): void {
	if (typeof window === 'undefined') return;
	const raw = new URLSearchParams(window.location.search).get(PARAM);
	if (raw !== null) {
		taskScope.set(idFrom(raw));
		return;
	}
	writeUrl(get(taskScope));
}

/** Take the id from the caller's own read so a template re-renders when the pick changes. */
export function taskHref(href: string, id: number | null): string {
	if (id === null) return href;
	return `${href}${href.includes('?') ? '&' : '?'}${PARAM}=${id}`;
}
