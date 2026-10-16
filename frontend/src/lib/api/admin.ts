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

/** A failed call carries the backend's stable code, which the caller translates. */
export class AdminApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string
  ) {
    super(detail);
    this.name = 'AdminApiError';
  }
}

async function failure(res: Response): Promise<AdminApiError> {
  const text = await res.text();
  let detail = text || res.statusText;
  try {
    const body = JSON.parse(text) as { detail?: unknown };
    if (typeof body.detail === 'string') detail = body.detail;
  } catch {
  }
  return new AdminApiError(res.status, detail);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { ...authHeaders(), ...(init?.headers as Record<string, string> | undefined) }
  });
  if (!res.ok) {
    await handleAuthError(res);
    throw await failure(res);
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
    throw await failure(res);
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
  task_id?: number;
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

export interface ExportTicketResponse {
  ticket: string;
  expires_in: number;
}

export type TaskStatus = 'draft' | 'published' | 'archived';

export interface TaskSummary {
  id: number;
  title: string;
  status: TaskStatus;
  created_at: string;
  published_at: string | null;
  item_count: number;
  total_repeats: number;
  completed_repeats: number;
}

export interface TaskItem {
  id: number;
  position: number;
  category: string;
  text: string;
  repeats: number;
  sample_audio: string | null;
}

export type LibrosaDimension = 'volume' | 'pitch' | 'speed';

export type AudioAugMethod =
  | 'volume_gain'
  | 'speed_change'
  | 'noise_mix'
  | 'subband_eq'
  | 'band_limit'
  | 'narrowband'
  | 'spectral_mask'
  | 'amp_distortion'
  | 'signal_mimic';

/** A parameter value is authored as a number or an identifier the transform switches on. */
export type AudioAugParamValue = number | string;

/** One method reads one of these; a method may carry several, one per generated variant. */
export type AudioAugParamSet = Record<string, AudioAugParamValue>;

export interface CategoryConfig {
  duration_min: number;
  duration_max: number;
  augment: boolean;
  librosa: LibrosaDimension[];
  audio_aug: Partial<Record<AudioAugMethod, AudioAugParamSet[]>>;
}

export interface QualityConfig {
  min_peak_dbfs: number;
  max_peak_dbfs: number;
  min_rms_dbfs: number;
  min_nonsilent_ratio: number;
}

/** The frozen configuration a task carries, snapshotted at publish time. */
export interface TaskConfig {
  volume_db: number[];
  pitch_semitones: number[];
  speed: number[];
  clip_after_volume: boolean;
  quality: QualityConfig;
  categories: Record<string, CategoryConfig>;
}

/** Site wide, one row, not per task. */
export interface SiteSettings {
  sample_rate: number;
  channels: number;
  bit_depth: number;
  history_limit: number;
}

export interface TaskDetail extends TaskSummary {
  items: TaskItem[];
  config: TaskConfig;
}

export interface TaskWriteBody {
  title: string;
  items: { category: string; text: string; repeats: number }[];
  config: TaskConfig;
}

export interface ImportedRow {
  row: number;
  category: string;
  text: string;
  repeats: number | null;
  problems: string[];
}

/** The page shows either what landed or why nothing did, never both. */
export type ImportOutcome =
  | { kind: 'ok'; sheet: string; headerSkipped: boolean; rows: ImportedRow[] }
  | { kind: 'error'; code: string };

interface ImportResponse {
  sheet: string;
  header_skipped: boolean;
  total: number;
  rows: ImportedRow[];
}

export interface TaskTemplateRequest {
  headers: string[];
  categories: string[];
}

/** Stable in every locale, so a downloaded file keeps one name. */
export const TASK_TEMPLATE_FILENAME = 'task-import-template.xlsx';

function sharedFilterQuery(filters: ExportFilters) {
  return {
    category: filters.category,
    speaker_id: filters.speaker_id,
    task_id: filters.task_id,
    originals_only: filters.originals_only,
    date_from: filters.date_from,
    date_to: filters.date_to
  };
}

/** The browser fetches this URL itself, so a large archive streams to disk instead of buffering. */
export function exportZipUrl(filters: ExportFilters = {}, ticket: string): string {
  return `${API_BASE}/export/recordings.zip${toQuery({
    ...sharedFilterQuery(filters),
    include_csv: filters.include_csv,
    ticket
  })}`;
}

export function triggerUrlDownload(url: string) {
  // An anchor click is a same-origin navigation, so the SvelteKit router fetches the route and logs
  // a 404 before the download begins. Navigating for real keeps the router out of it.
  window.location.assign(url);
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
    if (!res.ok) throw await failure(res);
    return res.json();
  },

  getStats: (params: { task_id?: number } = {}) =>
    request<AdminStatsResponse>(`/stats${toQuery(params)}`),

  getSpeakers: (
    params: { offset?: number; limit?: number; search?: string; task_id?: number } = {}
  ) => request<Paginated<AdminSpeakerItem>>(`/speakers${toQuery(params)}`),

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
      task_id?: number;
    } = {}
  ) => request<Paginated<AdminRecordingItem>>(`/recordings${toQuery(params)}`),

  getSettings: () => request<SiteSettings>('/settings'),

  putSettings: (body: SiteSettings) =>
    request<SiteSettings>('/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }),

  getTasks: () => request<{ items: TaskSummary[] }>('/tasks'),

  getTask: (id: number) => request<TaskDetail>(`/tasks/${id}`),

  createTask: (body: TaskWriteBody) =>
    request<TaskDetail>('/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }),

  updateTask: (id: number, body: TaskWriteBody) =>
    request<TaskDetail>(`/tasks/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }),

  publishTask: (id: number) =>
    request<TaskDetail>(`/tasks/${id}/publish`, { method: 'POST' }),

  importTask: async (file: File): Promise<ImportOutcome> => {
    const form = new FormData();
    form.append('file', file);
    try {
      const res = await request<ImportResponse>('/tasks/import', { method: 'POST', body: form });
      return { kind: 'ok', sheet: res.sheet, headerSkipped: res.header_skipped, rows: res.rows };
    } catch (e) {
      if (e instanceof AdminApiError) return { kind: 'error', code: e.detail };
      throw e;
    }
  },

  downloadTaskTemplate: (body: TaskTemplateRequest) =>
    requestBlob('/tasks/import/template', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }),

  getExportCount: (filters: ExportFilters = {}) =>
    request<ExportCountResponse>(`/export/count${toQuery(sharedFilterQuery(filters))}`),

  createExportTicket: () =>
    request<ExportTicketResponse>('/export/ticket', { method: 'POST' }),

  downloadCsv: (filters: ExportFilters = {}) =>
    requestBlob(
      `/export/recording-info.csv${toQuery({
        ...sharedFilterQuery(filters),
        is_original: filters.is_original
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
