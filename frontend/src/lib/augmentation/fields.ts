import type { AudioAugMethod, AudioAugParamSet, AudioAugParamValue } from '$lib/api/admin';

export type AudioAugFieldKind = 'number' | 'int' | 'select';

/**
 * One parameter a transform reads. `rare` marks a parameter only a branch of a mode switch
 * reads, which the form folds away.
 */
export interface AudioAugField {
  key: string;
  kind: AudioAugFieldKind;
  default: AudioAugParamValue;
  options?: string[];
  min?: number;
  max?: number;
  rare?: boolean;
  onlyFor?: { key: string; value: string };
}

export interface AudioAugMethodSchema {
  method: AudioAugMethod;
  fields: AudioAugField[];
}

/** The three dimensions the librosa planner expands into a cartesian product. */
export const LIBROSA_DIMENSIONS = ['volume', 'pitch', 'speed'] as const;

/**
 * Fresh parameter sets start from the v1 recipe values rather than the bare code defaults: the
 * code default for gain_db is 0, which the transform rejects, and the rest are the mild settings
 * the site has been shipping.
 */
export const AUDIO_AUG_METHODS: AudioAugMethodSchema[] = [
  {
    method: 'volume_gain',
    fields: [{ key: 'gain_db', kind: 'number', default: 3, min: -30, max: 30 }]
  },
  {
    method: 'speed_change',
    fields: [{ key: 'speed_factor', kind: 'number', default: 1.05, min: 0.5, max: 2 }]
  },
  {
    method: 'noise_mix',
    fields: [
      { key: 'snr_db', kind: 'number', default: 30, min: -5, max: 40 },
      { key: 'seed', kind: 'int', default: 0, min: 0 }
    ]
  },
  {
    method: 'subband_eq',
    fields: [
      { key: 'low_min_gain_db', kind: 'number', default: -3, max: 0 },
      { key: 'high_min_gain_db', kind: 'number', default: -5, max: 0 },
      { key: 'seed', kind: 'int', default: 0, min: 0 }
    ]
  },
  {
    method: 'band_limit',
    fields: [
      {
        key: 'mode',
        kind: 'select',
        default: 'iir',
        options: ['freq', 'iir', 'resample']
      },
      { key: 'cutoff_hz', kind: 'number', default: 6500, min: 20 },
      {
        key: 'filter_order',
        kind: 'int',
        default: 4,
        min: 1,
        max: 12,
        rare: true,
        onlyFor: { key: 'mode', value: 'iir' }
      },
      {
        key: 'target_sample_rate',
        kind: 'int',
        default: 8000,
        min: 1000,
        rare: true,
        onlyFor: { key: 'mode', value: 'resample' }
      }
    ]
  },
  {
    method: 'narrowband',
    fields: [{ key: 'target_sample_rate', kind: 'int', default: 12000, min: 1000 }]
  },
  {
    method: 'spectral_mask',
    fields: [
      { key: 'frequency_masks', kind: 'int', default: 1, min: 1, max: 8 },
      { key: 'time_masks', kind: 'int', default: 0, min: 0, max: 8 },
      { key: 'min_gain', kind: 'number', default: 0.6, min: 0, max: 1 },
      { key: 'max_gain', kind: 'number', default: 0.9, min: 0, max: 1 },
      { key: 'seed', kind: 'int', default: 0, min: 0 }
    ]
  },
  {
    method: 'amp_distortion',
    fields: [
      {
        key: 'distortion_type',
        kind: 'select',
        default: 'gain_db',
        options: [
          'gain_db',
          'max_distortion',
          'fence_distortion',
          'jag_distortion',
          'poly_distortion',
          'quad_distortion'
        ]
      },
      { key: 'rate', kind: 'number', default: 0.25, min: 0, max: 1 },
      { key: 'seed', kind: 'int', default: 0, min: 0 },
      {
        key: 'gain_db',
        kind: 'number',
        default: 3,
        min: -30,
        max: 30,
        rare: true,
        onlyFor: { key: 'distortion_type', value: 'gain_db' }
      },
      { key: 'max_db', kind: 'number', default: -0.03, max: 0, rare: true },
      { key: 'mask_number', kind: 'int', default: 4, min: 0, max: 12, rare: true },
      { key: 'a', kind: 'number', default: 1, rare: true },
      { key: 'm', kind: 'int', default: 1, min: 1, max: 8, rare: true },
      { key: 'n', kind: 'int', default: 1, min: 1, max: 8, rare: true }
    ]
  },
  {
    method: 'signal_mimic',
    fields: [
      { key: 'subband_probability', kind: 'number', default: 0.6, min: 0, max: 1 },
      { key: 'mute_probability', kind: 'number', default: 0, min: 0, max: 1 },
      { key: 'band_limit_probability', kind: 'number', default: 0, min: 0, max: 1 },
      { key: 'spectral_mask_probability', kind: 'number', default: 0, min: 0, max: 1 },
      { key: 'narrowband_probability', kind: 'number', default: 0, min: 0, max: 1 },
      { key: 'seed', kind: 'int', default: 1, min: 0 }
    ]
  }
];

const BY_METHOD = new Map(AUDIO_AUG_METHODS.map((schema) => [schema.method, schema]));

function methodSchema(method: AudioAugMethod): AudioAugMethodSchema | undefined {
  return BY_METHOD.get(method);
}

export function methodLabelKey(method: AudioAugMethod): string {
  return 'admin.tasks.method.' + method;
}

export function fieldLabelKey(field: AudioAugField): string {
  return 'admin.tasks.field.' + field.key;
}

export function visibleFields(method: AudioAugMethod): AudioAugField[] {
  return methodSchema(method)?.fields.filter((field) => !field.rare) ?? [];
}

export function foldedFields(method: AudioAugMethod): AudioAugField[] {
  return methodSchema(method)?.fields.filter((field) => field.rare) ?? [];
}

/** A fresh set carries the common fields plus the rare ones the default mode already reaches. */
export function defaultParamSet(method: AudioAugMethod): AudioAugParamSet {
  const set: AudioAugParamSet = {};
  for (const field of methodSchema(method)?.fields ?? []) {
    if (field.rare && field.onlyFor && set[field.onlyFor.key] !== field.onlyFor.value) continue;
    if (field.rare && !field.onlyFor) continue;
    set[field.key] = field.default;
  }
  return set;
}

/** An empty box removes the key, which leaves the transform on its own default. */
export function writeField(set: AudioAugParamSet, field: AudioAugField, raw: string) {
  const text = raw.trim();
  if (text === '') {
    delete set[field.key];
    return;
  }
  if (field.kind === 'select') {
    set[field.key] = text;
    return;
  }
  const value = Number(text);
  if (Number.isFinite(value)) set[field.key] = field.kind === 'int' ? Math.trunc(value) : value;
}
