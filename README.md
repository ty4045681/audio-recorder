# KWS Audio Recorder (Svelte + FastAPI)

Modern web stack for keyword-spotting test-set collection, replacing the legacy Gradio app in `legacy/main.py`.

## Stack

- **Backend**: FastAPI, SQLAlchemy, SQLite (WAL), librosa + [audio_aug](https://github.com/ty4045681/audio_aug) dual-track augmentation
- **Frontend**: SvelteKit, TypeScript, Tailwind CSS, LinguaRecorder
- **Storage**: `data/app.db` (metadata) + `data/record_data/` (WAV files)
- **Config**: `config/wake_words.yaml` (librosa + audio_aug per-category settings)

## Quick start (local dev)

```bash
# Install dependencies
make install

# Terminal 1 — API on :8000
make dev-backend

# Terminal 2 — UI on :5173 (proxies /api → backend)
make dev-frontend
```

Open http://localhost:5173/record

### HTTPS (microphone on mobile)

Microphone access requires a secure context. For local dev use `localhost` or mkcert:

```bash
mkcert -install
mkcert localhost 127.0.0.1
# Terminate TLS at nginx/caddy, or use Vite HTTPS plugin
```

## Augmentation

On each recording submit, the backend runs **two augmentation tracks** in parallel:

| Track | Methods | Config |
|-------|---------|--------|
| **Librosa** | volume, pitch, speed (Cartesian product) | `augmentations.volume_db` / `pitch_semitones` / `speed` + `per_category` |
| **audio_aug** | 9 transforms (volume_gain, speed_change, noise_mix, subband_eq, band_limit, narrowband, spectral_mask, amp_distortion, signal_mimic) | `augmentations.audio_aug.per_category.<cat>.<method>` with multiple param sets |

Recipe YAML files live in `config/aug_recipes/` (ported from [audio_aug/recipes](https://github.com/ty4045681/audio_aug/tree/main/recipes)). Reference them inline:

```yaml
augmentations:
  audio_aug:
    per_category:
      positive:
        subband_eq:
          - recipe: subband_eq_v1.yaml
            overrides: { seed: 42 }   # optional
        noise_mix:
          - { snr_db: 15, seed: 0 }
          - { snr_db: 10, seed: 1 }
```

Output naming: librosa `aug__{tag}__…`, audio_aug `aug__aa_{method}__{params_id}__…`.

Positive samples (default config): 48 librosa + 10 audio_aug variants per submit.

## Augmentation

On each recording submit, two augmentation tracks run in parallel:

| Track | Methods | Config |
|-------|---------|--------|
| **librosa** | volume, pitch, speed (Cartesian product) | `augmentations.volume_db` / `pitch_semitones` / `speed` + `per_category` |
| **audio_aug** | 9 transforms from [ty4045681/audio_aug](https://github.com/ty4045681/audio_aug) | `augmentations.audio_aug.per_category.<cat>.<method>` with multiple param sets or `recipe:` refs |

Recipe YAML files live in `config/aug_recipes/`. Positive samples default to **48 librosa + 10 audio_aug** variants per submit (configurable in `config/wake_words.yaml`).

Output filenames:
- librosa: `aug__{tag}__{base}.wav`
- audio_aug: `aug__aa_{method}__{params_id}__{base}.wav`

## Tests

```bash
make test
```

## Docker Compose

Production (nginx + static build, no Vite HMR):

```bash
cp .env.example .env   # set JWT_SECRET and ADMIN_PASSWORD
docker compose up --build -d
```

- Frontend: http://localhost (port 80, override with `FRONTEND_PORT=8080`)
- Health: http://localhost/health
- Backend is internal-only; API is proxied at `/api` on the frontend

Dev overrides (Vite on :5173 with hot reload):

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000

## Admin dashboard

JWT-protected management UI at `/admin` (separate from the public recording flow).

### Login

1. Copy `.env.example` to `.env` and set secrets:

```bash
JWT_SECRET=change-me-in-production
ADMIN_PASSWORD=admin
# ADMIN_ORIGIN=https://admin.example.com   # optional CORS for production
```

2. Start backend + frontend (`make dev-backend`, `make dev-frontend`).
3. Open http://localhost:5173/admin/login — default dev password is `admin` (see `ADMIN_PASSWORD`).

### Admin pages

| Path | Description |
|------|-------------|
| `/admin` | Dashboard — KPI cards + LayerChart stats |
| `/admin/speakers` | Speaker list with per-category progress |
| `/admin/recordings` | Filterable recordings + in-browser preview |
| `/admin/export` | Filtered CSV metadata + streaming ZIP export (live match count) |
| `/admin/config` | Edit `config/wake_words.yaml` (validated + auto-backup) |
| `/admin/qc` | Duration/peak/RMS histograms + boundary samples |

### Admin API (JWT required except login)

| Method | Path |
|--------|------|
| POST | `/api/v1/admin/login` |
| GET | `/api/v1/admin/stats` |
| GET | `/api/v1/admin/speakers` |
| GET | `/api/v1/admin/recordings` |
| GET | `/api/v1/admin/recordings/{id}/audio` |
| GET | `/api/v1/admin/export/count` |
| GET | `/api/v1/admin/export/recording-info.csv` |
| GET | `/api/v1/admin/export/recordings.zip` |
| GET/PUT | `/api/v1/admin/config/raw` |

The legacy public CSV endpoint `GET /api/v1/export/recording-info.csv` returns **410 Gone** — use the admin path instead.

### Export limits

| Type | Limit | Notes |
|------|-------|-------|
| CSV metadata | 100,000 rows per request | Index only (paths, duration, QC metrics); narrow filters to export more in batches |
| ZIP audio | No file-count limit | Streaming archive (`zipstream-ng`), built in batches to keep memory flat; large exports take time, keep the page open |

`GET /api/v1/admin/export/count` returns the match count for the current filters plus the CSV cap, which the export page uses to preview the number of matching recordings before download.

### Production notes

- Use HTTPS (required for microphone on collection side; also protects JWT in transit).
- Set strong `JWT_SECRET` and `ADMIN_PASSWORD` in production.
- Docker Compose mounts `./config` read-write so admin config edits persist.
- Set `ADMIN_ORIGIN` for production admin UI CORS.

## API (Phase 1 — collection)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/config` | Categories, QC thresholds, UI choices |
| POST | `/api/v1/sessions` | Create speaker + session |
| GET | `/api/v1/sessions/{id}/progress` | Per-category progress |
| GET | `/api/v1/sessions/{id}/next` | Next recording task |
| GET | `/api/v1/sessions/{id}/history` | Recent recordings |
| POST | `/api/v1/sessions/{id}/recordings` | Submit WAV (multipart) |
| GET | `/api/v1/export/recording-info.csv` | Export CSV (legacy-compatible columns) |
| GET | `/api/v1/samples/{path}` | Sample audio files |

## Legacy migration

Import old `recording_info.csv` into SQLite:

```bash
make migrate-csv
# or: PYTHONPATH=backend backend/.venv/bin/python scripts/migrate_legacy_csv.py path/to/recording_info.csv
```

## Legacy Gradio app

The original app lives at `legacy/main.py` (deprecated). Use the new stack for all new collection.
