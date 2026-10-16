import type { TaskConfig } from '$lib/api/admin';

/**
 * A new task augments nothing. The value lists start empty and no audio_aug method is switched on,
 * so a take is stored as recorded until an admin names the variants they want. The duration ranges
 * and the thresholds still carry sensible values, because the quality check runs on every take
 * whether or not anything is augmented.
 */
export function defaultTaskConfig(): TaskConfig {
  return {
    volume_db: [],
    pitch_semitones: [],
    speed: [],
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
        audio_aug: {}
      },
      near_negative: {
        duration_min: 0.5,
        duration_max: 3.5,
        augment: true,
        librosa: ['volume'],
        audio_aug: {}
      },
      incomplete: {
        duration_min: 0.3,
        duration_max: 1.8,
        augment: true,
        librosa: ['volume'],
        audio_aug: {}
      },
      free_speech: {
        duration_min: 3,
        duration_max: 8,
        augment: false,
        librosa: [],
        audio_aug: {}
      },
      explicit: {
        duration_min: 0.5,
        duration_max: 3.5,
        augment: true,
        librosa: ['volume'],
        audio_aug: {}
      },
      vague: {
        duration_min: 0.5,
        duration_max: 3.5,
        augment: true,
        librosa: ['volume'],
        audio_aug: {}
      },
      dialect: {
        duration_min: 0.5,
        duration_max: 3.5,
        augment: true,
        librosa: ['volume'],
        audio_aug: {}
      }
    }
  };
}
/**
 * A saved task only carries the categories its rows name, so a row that switches category needs a
 * block to land in. The known ids always have one; anything the config adds is kept.
 */
export function adoptTaskConfig(loaded: TaskConfig): TaskConfig {
  const base = defaultTaskConfig();
  return { ...loaded, categories: { ...base.categories, ...loaded.categories } };
}
