const API_BASE = '/api/v1';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) {
    return res.json();
  }
  return res.text() as unknown as T;
}

export interface ConfigResponse {
  categories: Record<string, unknown>;
  category_labels: Record<string, string>;
  category_legend: string;
  quality_check: Record<string, number>;
  sample_rate: number;
  history_limit: number;
  gender_choices: string[];
  age_choices: string[];
  env_choices: string[];
  mic_dist_choices: string[];
}

export interface CategoryProgress {
  done: number;
  total: number;
  label: string;
}

export interface ProgressResponse {
  categories: Record<string, CategoryProgress>;
  progress_text: string;
}

export interface TaskResponse {
  category: string | null;
  category_label: string;
  wake_word: string;
  sample_audio_url: string | null;
  completed: boolean;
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
  first_task: TaskResponse;
}

export interface RecordingSubmitResponse {
  success: boolean;
  message: string;
  errors: string[];
  group_id: string | null;
  aug_count: number;
}

export const api = {
  getConfig: () => request<ConfigResponse>('/config'),

  createSession: (body: SessionCreate) =>
    request<SessionResponse>('/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }),

  getProgress: (sessionId: number) =>
    request<ProgressResponse>(`/sessions/${sessionId}/progress`),

  getNextTask: (sessionId: number) =>
    request<TaskResponse>(`/sessions/${sessionId}/next`),

  getHistory: (sessionId: number) =>
    request<{ items: HistoryItem[] }>(`/sessions/${sessionId}/history`),

  submitRecording: async (
    sessionId: number,
    category: string,
    wakeWord: string,
    wavBlob: Blob
  ): Promise<RecordingSubmitResponse> => {
    const form = new FormData();
    form.append('category', category);
    form.append('wake_word', wakeWord);
    form.append('audio', wavBlob, 'recording.wav');
    return request<RecordingSubmitResponse>(`/sessions/${sessionId}/recordings`, {
      method: 'POST',
      body: form
    });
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
