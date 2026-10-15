import { derived, get, writable } from 'svelte/store';
import { commonEn, commonZh } from './messages/common';
import { recorderEn, recorderZh } from './messages/recorder';
import { adminEn, adminZh } from './messages/admin';

export type Locale = 'zh' | 'en';

export const zh = { ...commonZh, ...recorderZh, ...adminZh };
export const en = { ...commonEn, ...recorderEn, ...adminEn };

export type MessageKey = keyof typeof zh;

const DIRECTION: Record<Locale, 'ltr' | 'rtl'> = { zh: 'ltr', en: 'ltr' };

const STORAGE_KEY = 'kws_locale';
const LOCALES: Locale[] = ['zh', 'en'];

function isLocale(value: string | null): value is Locale {
  return value !== null && (LOCALES as string[]).includes(value);
}

function initialLocale(): Locale {
  if (typeof localStorage === 'undefined') return 'zh';
  const stored = localStorage.getItem(STORAGE_KEY);
  if (isLocale(stored)) return stored;
  const navigatorLocale = typeof navigator === 'undefined' ? '' : navigator.language;
  return navigatorLocale.toLowerCase().startsWith('zh') ? 'zh' : 'en';
}

export const locale = writable<Locale>('zh');

export function directionFor(value: Locale): 'ltr' | 'rtl' {
  return DIRECTION[value];
}

export function applyLocale(value: Locale): void {
  if (typeof document === 'undefined') return;
  document.documentElement.lang = value === 'zh' ? 'zh-CN' : 'en';
  document.documentElement.dir = directionFor(value);
}

export function setLocale(value: Locale): void {
  locale.set(value);
  if (typeof localStorage !== 'undefined') localStorage.setItem(STORAGE_KEY, value);
  applyLocale(value);
}

export function initLocale(): Locale {
  const value = initialLocale();
  locale.set(value);
  applyLocale(value);
  return value;
}

export function translate(
  value: Locale,
  key: MessageKey,
  params?: Record<string, string | number>
): string {
  const raw = (value === 'en' ? en : zh)[key] ?? key;
  if (!params) return raw;
  return raw.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in params ? String(params[name]) : match
  );
}

export const t = derived(locale, (value) => {
  return (key: MessageKey, params?: Record<string, string | number>) =>
    translate(value, key, params);
});

export function currentLocale(): Locale {
  return get(locale);
}
