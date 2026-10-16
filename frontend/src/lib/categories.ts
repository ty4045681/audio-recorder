import type { MessageKey } from '$lib/i18n';

/**
 * The categories the recorder and the admin screens know, in display order. The backend keeps the
 * same list in `app/schemas/config.py` and rejects any task item outside it.
 */
export const CATEGORY_IDS = [
  'positive',
  'near_negative',
  'incomplete',
  'free_speech',
  'explicit',
  'vague',
  'dialect'
] as const;

export type CategoryId = (typeof CATEGORY_IDS)[number];

export function isCategoryId(id: string): id is CategoryId {
  return (CATEGORY_IDS as readonly string[]).includes(id);
}

/** The message key that names a category, or null for an id no locale knows. */
export function categoryKey(id: string): MessageKey | null {
  return isCategoryId(id) ? (`category.${id}` as MessageKey) : null;
}
