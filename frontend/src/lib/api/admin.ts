import { goto } from '$app/navigation';
import { clearAdminToken, getAdminToken } from '$lib/stores/auth';

const API_BASE = '/api/v1/admin';

function authHeaders(): HeadersInit {
  const token = getAdminToken();
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

async function handleAuthError(res: Response): Promise<void> {
  if (res.status === 401) {
    clearAdminToken();
    await goto('/admin/login');
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { ...authHeaders(), ...(init?.headers as Record<string, string> | undefined) }
  });
  if (!res.ok) {
    await handleAuthError(res);
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) return res.json();
  return res.text() as unknown as T;
}

export async function requestBlob(path: string, init?: RequestInit): Promise<Blob> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { ...authHeaders(), ...(init?.headers as Record<string, string> | undefined) }
  });
  if (!res.ok) {
    await handleAuthError(res);
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  return res.blob();
}

export interface AdminTokenResponse {
  access_token: string;
  token_type: string;
}

export interface SpeakerProgressItem {
  done: number;
  total: number;
}

export interface AdminSpeakerItem {
  id: number;
  name: string;
  gender: string;
  age: string;
  env: string;
  mic_dist: string;
  created_at: string;
  last_recorded_at: string | null;
  progress: Record<string, SpeakerProgressItem>;
}

export interface AdminRecordingItem {
  id: number;
  speaker_id: number;
  speaker_name: string;
  category: string;
  wake_word: string;
  is_original: boolean;
  aug_type: string;
  duration: number;
  peak_dbfs: number;
  rms_dbfs: number;
  recorded_at: string;
  group_id: string;
  file_path: string;
}

export interface HistogramBin {
  bin_start: number;
  bin_end: number;
  count: number;
}

export interface StatsOverview {
  speaker_count: number;
  original_count: number;
  augmented_count: number;
  today_count: number;
  category_counts: Record<string, number>;
  completion: Record<string, { done: number; target: number; rate: number }>;
  original_vs_augmented: { original: number; augmented: number };
  daily_submissions: { date: string; count: number }[];
  top_speakers: { name: string; count: number }[];
  duration_histogram: HistogramBin[];
}

export interface QcSummary {
  duration_histogram: HistogramBin[];
  peak_histogram: HistogramBin[];
  rms_histogram: HistogramBin[];
  quality_check: Record<string, number>;
  category_duration_ranges: Record<string, number[]>;
  boundary_samples: Array<{
    id: number;
    category: string;
    wake_word: string;
    duration: number;
    peak_dbfs: number;
    rms_dbfs: number;
    recorded_at: string;
    speaker_id: number;
  }>;
  total_originals: number;
}

export interface AdminStatsResponse extends StatsOverview {
  qc: QcSummary;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  offset: number;
  limit: number;
}

export interface ExportFilters {
  category?: string;
  speaker_id?: number;
  is_original?: boolean;
  originals_only?: boolean;
  date_from?: string;
  date_to?: string;
  include_csv?: boolean;
}

export interface ExportCountResponse {
  total: number;
  csv_limit: number;
  csv_export_rows: number;
  csv_truncated: boolean;
}

function exportCountQuery(filters: ExportFilters = {}) {
  return toQuery({
    category: filters.category,
    speaker_id: filters.speaker_id,
    originals_only: filters.originals_only,
    date_from: filters.date_from,
    date_to: filters.date_to
  });
}

function toQuery(params: Record<string, string | number | boolean | undefined>): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== '') q.set(k, String(v));
  }
  const s = q.toString();
  return s ? `?${s}` : '';
}

export const adminApi = {
  login: async (password: string): Promise<AdminTokenResponse> => {
    const res = await fetch(`${API_BASE}/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ password })
    });
    if (!res.ok) {
      const text = await res.text();
      throw new Error(text || res.statusText);
    }
    return res.json();
  },

  getStats: () => request<AdminStatsResponse>('/stats'),

  getSpeakers: (params: { offset?: number; limit?: number; search?: string } = {}) =>
    request<Paginated<AdminSpeakerItem>>(`/speakers${toQuery(params)}`),

  getRecordings: (
    params: {
      offset?: number;
      limit?: number;
      category?: string;
      speaker_id?: number;
      wake_word?: string;
      is_original?: boolean;
      date_from?: string;
      date_to?: string;
      search?: string;
    } = {}
  ) => request<Paginated<AdminRecordingItem>>(`/recordings${toQuery(params)}`),

  getConfigRaw: () => request<{ content: string; path: string }>('/config/raw'),

  putConfigRaw: (content: string) =>
    request<{ content: string; path: string }>('/config/raw', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content })
    }),

  getExportCount: (filters: ExportFilters = {}) =>
    request<ExportCountResponse>(`/export/count${exportCountQuery(filters)}`),

  downloadCsv: (filters: ExportFilters = {}) =>
    requestBlob(
      `/export/recording-info.csv${toQuery({
        category: filters.category,
        speaker_id: filters.speaker_id,
        is_original: filters.is_original,
        date_from: filters.date_from,
        date_to: filters.date_to
      })}`
    ),

  downloadZip: (filters: ExportFilters = {}) =>
    requestBlob(
      `/export/recordings.zip${toQuery({
        category: filters.category,
        speaker_id: filters.speaker_id,
        originals_only: filters.originals_only,
        date_from: filters.date_from,
        date_to: filters.date_to,
        include_csv: filters.include_csv
      })}`
    )
};

export async function fetchAudioBlobUrl(recordingId: number): Promise<string> {
  const blob = await requestBlob(`/recordings/${recordingId}/audio`);
  return URL.createObjectURL(blob);
}

export function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
