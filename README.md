# KWS Audio Recorder (Svelte + FastAPI)

Modern web stack for keyword-spotting test-set collection, replacing the legacy Gradio app in `legacy/main.py`.

## Stack

- **Backend**: FastAPI, SQLAlchemy, SQLite (WAL), librosa augmentation
- **Frontend**: SvelteKit, TypeScript, Tailwind CSS, LinguaRecorder
- **Storage**: `data/app.db` (metadata) + `data/record_data/` (WAV files)
- **Config**: `config/wake_words.yaml`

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

## Tests

```bash
make test
```

## Docker Compose

```bash
docker compose up --build
```

- Backend: http://localhost:8000
- Frontend: http://localhost:5173
- Health: http://localhost:8000/health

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
