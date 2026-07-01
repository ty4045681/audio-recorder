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

## API (Phase 1)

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
