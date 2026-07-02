# Design References

Phase 1 UX decisions for the KWS collection wizard.

## References

| Product | What we borrowed | Link |
|---------|------------------|------|
| Mozilla Common Voice | Single-task wizard; collapsible guidelines on mobile; duration QC before save | https://commonvoice.mozilla.org/ |
| LinguaLibre Record Wizard | Read-aloud + sample audio + record/re-record flow | https://lingualibre.org/ |
| LinguaRecorder | Cross-browser 16 kHz WAV capture, volume meter, trim | https://github.com/lingua-libre/LinguaRecorder |

## Layout

- **Desktop (≥1024px)**: 320px sidebar (progress + guidelines + history) + main task/recorder column
- **Mobile (<768px)**: Single column; guidelines in accordion; sticky bottom recorder FAB + submit/skip

## Recording

- Primary: [lingua-recorder](https://www.npmjs.com/package/lingua-recorder) npm package → 16 kHz mono WAV Blob
- Server resamples with `librosa.load(..., sr=16000, mono=True)` as fallback safety

## Storage (Phase 1)

- SQLite `data/app.db` — speakers, sessions, recordings (original + augmented rows)
- WAV files — `data/record_data/<category>/...` (unchanged from Gradio layout)
- CSV — export-only via `GET /api/v1/export/recording-info.csv` (no concurrent append)

## Augmentation (Phase 3)

Dual-track augmentation at submit time:

- **Librosa** — volume / pitch / speed Cartesian product (`backend/app/augmentation/librosa.py`)
- **audio_aug** — nine scipy-based transforms (`backend/app/augmentation/audio_aug/`), configured per category in `wake_words.yaml`

Recipe files: `config/aug_recipes/` (from [audio_aug](https://github.com/ty4045681/audio_aug)).

## Not in Phase 1

- Admin dashboard (`/admin/*`) — Phase 2 ✓ implemented
- audio_aug nine augmentations — Phase 3 ✓ integrated at submit time
- JWT auth — Phase 2 ✓ implemented
- Admin batch re-run for historical recordings — optional Phase 3b (not implemented)
