import type { TaskConfig } from '$lib/api/admin';
import { defaultParamSet } from './fields';

/**
 * What the site ships with today, transcribed from the configuration the recorder has been reading.
 * A new task opens on these values so an admin who changes nothing keeps the current behaviour.
 */
export function defaultTaskConfig(): TaskConfig {
  return {
    volume_db: [6, -6, -12, 12],
    pitch_semitones: [-2, 0, 2],
    speed: [0.85, 1, 1.15, 1.25],
    clip_after_volume: true,
    quality: {
      min_peak_dbfs: -20,
      max_peak_dbfs: -0.1,
      min_rms_dbfs: -45,
      min_nonsilent_ratio: 0.2
    },
    categories: {
      positive: {
        duration_min: 0.5,
        duration_max: 3.5,
        augment: true,
        librosa: ['volume', 'pitch', 'speed'],
        audio_aug: {
          volume_gain: [{ gain_db: 6 }],
          speed_change: [{ speed_factor: 1.1 }],
          noise_mix: [
            { snr_db: 15, seed: 0 },
            { snr_db: 10, seed: 1 }
          ],
          subband_eq: [defaultParamSet('subband_eq')],
          band_limit: [{ mode: 'freq', cutoff_hz: 4000, filter_order: 6 }],
          narrowband: [{ target_sample_rate: 8000 }],
          spectral_mask: [{ seed: 0 }],
          amp_distortion: [defaultParamSet('amp_distortion')],
          signal_mimic: [defaultParamSet('signal_mimic')]
        }
      },
      near_negative: {
        duration_min: 0.5,
        duration_max: 3.5,
        augment: true,
        librosa: ['volume'],
        audio_aug: { noise_mix: [{ snr_db: 20, seed: 0 }] }
      },
      incomplete: {
        duration_min: 0.3,
        duration_max: 1.8,
        augment: true,
        librosa: ['volume'],
        audio_aug: { narrowband: [{ target_sample_rate: 8000 }] }
      },
      free_speech: {
        duration_min: 3,
        duration_max: 8,
        augment: false,
        librosa: [],
        audio_aug: {}
      }
    }
  };
}

/**
 * A saved task only carries the categories its rows name, so a row that switches category needs a
 * block to land in. The four known ids always have one; anything the config adds is kept.
 */
export function adoptTaskConfig(loaded: TaskConfig): TaskConfig {
  const base = defaultTaskConfig();
  return { ...loaded, categories: { ...base.categories, ...loaded.categories } };
}
