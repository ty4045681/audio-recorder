import type { MessageKey } from '$lib/i18n';

const API_BASE = '/api/v1';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  if (res.status === 204) {
    return null as T;
  }
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    return res.json();
  }
  return res.text() as unknown as T;
}

/** A stored choice: the value is persisted, the key is read through t(). */
export interface Choice {
  value: string;
  key: MessageKey;
}

export interface ConfigResponse {
  category_ids: string[];
  quality_check: Record<string, number>;
  sample_rate: number;
  history_limit: number;
  gender_choices: Choice[];
  age_choices: Choice[];
  env_choices: Choice[];
  mic_dist_choices: Choice[];
}

export interface CategoryProgress {
  done: number;
  total: number;
}

export interface ProgressResponse {
  categories: Record<string, CategoryProgress>;
}

export type CompleteReason = 'task_complete' | 'no_task';

export interface TaskResponse {
  task_item_id: number | null;
  task_title: string;
  category: string | null;
  text: string;
  repeats: number;
  done: number;
  sample_audio_url: string | null;
  completed: boolean;
  complete_reason: CompleteReason | null;
}

export interface ActiveTaskItem {
  id: number;
  position: number;
  category: string;
  text: string;
  repeats: number;
}

export interface ActiveTask {
  id: number;
  title: string;
  items: ActiveTaskItem[];
}

export interface HistoryItem {
  time: string;
  category: string;
  wake_word: string;
  audio_path: string;
}

export interface SessionCreate {
  name: string;
  gender: string;
  age: string;
  env: string;
  mic_dist: string;
}

export interface SessionResponse {
  session_id: number;
  speaker_id: number;
  name: string;
  gender: string;
  age: string;
  env: string;
  mic_dist: string;
  progress: ProgressResponse;
}

export type RecordParams = Record<string, number | string>;

/** Every code the submit endpoint may return. A code outside this list never reaches t(). */
const RECORD_CODES = [
  'record.success.saved',
  'record.error.no_audio',
  'record.error.missing_info',
  'record.error.busy',
  'record.error.read_failed',
  'record.error.qc_failed',
  'record.error.save_failed',
  'qc.too_short',
  'qc.too_long',
  'qc.clipping',
  'qc.peak_too_low',
  'qc.rms_too_low',
  'qc.too_much_silence'
] as const satisfies readonly MessageKey[];

export type RecordCode = (typeof RECORD_CODES)[number];

export interface QcIssue {
  code: RecordCode;
  params: Record<string, number>;
}

export interface RecordingSubmitResponse {
  success: boolean;
  code: RecordCode | null;
  params: RecordParams;
  errors: QcIssue[];
  group_id: string | null;
  aug_count: number;
}

interface RawQcIssue {
  code: string;
  params: Record<string, number>;
}

interface RawRecordingSubmitResponse {
  success: boolean;
  code: string;
  params: RecordParams;
  errors: RawQcIssue[];
  group_id: string | null;
  aug_count: number;
}

function isRecordCode(value: string): value is RecordCode {
  return (RECORD_CODES as readonly string[]).includes(value);
}

function parseSubmit(raw: RawRecordingSubmitResponse): RecordingSubmitResponse {
  return {
    success: raw.success,
    code: isRecordCode(raw.code) ? raw.code : null,
    params: raw.params,
    errors: raw.errors.filter((issue): issue is QcIssue => isRecordCode(issue.code)),
    group_id: raw.group_id,
    aug_count: raw.aug_count
  };
}

export const api = {
  getConfig: () => request<ConfigResponse>('/config'),

  getActiveTask: () => request<ActiveTask | null>('/task/active'),

  createSession: (body: SessionCreate) =>
    request<SessionResponse>('/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }),

  getProgress: (sessionId: number) =>
    request<ProgressResponse>(`/sessions/${sessionId}/progress`),

  getNextTask: (sessionId: number, after?: number | null) =>
    request<TaskResponse>(
      `/sessions/${sessionId}/next${after == null ? '' : `?after=${after}`}`
    ),

  getHistory: (sessionId: number) =>
    request<{ items: HistoryItem[] }>(`/sessions/${sessionId}/history`),

  submitRecording: async (
    sessionId: number,
    category: string,
    text: string,
    taskItemId: number | null,
    wavBlob: Blob
  ): Promise<RecordingSubmitResponse> => {
    const form = new FormData();
    form.append('category', category);
    form.append('wake_word', text);
    if (taskItemId != null) {
      form.append('task_item_id', String(taskItemId));
    }
    form.append('audio', wavBlob, 'recording.wav');
    const raw = await request<RawRecordingSubmitResponse>(
      `/sessions/${sessionId}/recordings`,
      { method: 'POST', body: form }
    );
    return parseSubmit(raw);
  }
};

export const SESSION_STORAGE_KEY = 'kws_session';

export interface StoredSession {
  sessionId: number;
  name: string;
  gender: string;
  age: string;
  env: string;
  micDist: string;
}

function getSessionStorage(): Storage | null {
  if (typeof sessionStorage === 'undefined') return null;
  return sessionStorage;
}

export function saveSession(s: StoredSession) {
  getSessionStorage()?.setItem(SESSION_STORAGE_KEY, JSON.stringify(s));
}

export function loadSession(): StoredSession | null {
  const raw = getSessionStorage()?.getItem(SESSION_STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as StoredSession;
  } catch {
    return null;
  }
}

export function clearSession() {
  getSessionStorage()?.removeItem(SESSION_STORAGE_KEY);
}
