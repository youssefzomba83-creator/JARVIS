# J.A.R.V.I.S. Developer Guide

## Architecture

```text
Electron main process
  ├── single-instance lock and frameless BrowserWindow
  ├── hidden BackendService process
  ├── loopback health check and per-start authentication token
  └── context-isolated preload API

React + TypeScript renderer
  ├── Zustand application state
  ├── Three.js globe and Web Audio visualizer
  ├── dashboard panels and settings
  └── HTTP API client

FastAPI backend (127.0.0.1 only)
  ├── Ollama client and deterministic command router
  ├── SQLite memory store
  ├── psutil telemetry
  ├── Open-Meteo weather service
  ├── guarded workspace and desktop tools
  └── optional voice and MediaPipe services
```

The production backend entry point is `backend/jarvis/api/server.py`. PyInstaller compiles it to `backend/runtime/jarvis-backend.exe`; Electron detects that executable and starts it without a Python installation. During development, Electron starts `python -m uvicorn` instead.

## Configuration and data

Settings are stored as JSON in the JARVIS user data `config/settings.json`. SQLite data is stored in `database/jarvis.db`. On Windows the default root is `%LOCALAPPDATA%\JARVIS`; on Linux it is `${XDG_DATA_HOME:-~/.local/share}/JARVIS`. `JARVIS_DATA_DIR` can override the root for tests or a portable installation.

The default coding workspace is `~/JARVIS-Workspace` or `%USERPROFILE%\JARVIS-Workspace`. It can be changed graphically in Settings. The workspace is created if necessary.

## API overview

- `GET /api/health` — backend health.
- `GET /api/status` — configuration, telemetry, Ollama, voice, and vision status.
- `GET/PATCH /api/config` — persistent settings.
- `GET/POST/PUT/DELETE /api/memory` — personal memory CRUD.
- `GET/POST /api/reminders` and reminder completion/deletion — persistent reminders.
- `GET/POST/DELETE /api/notes` — notes.
- `GET /api/activity` — actual application events.
- `GET /api/weather` and `/api/weather/search` — Open-Meteo data.
- `POST /api/chat` — deterministic routing or Ollama response.
- `POST /api/chat/stream` — NDJSON delta and result events.
- `POST /api/tools/{name}` — validated structured tool execution.
- `POST /api/voice/transcribe` and `/api/voice/speak` — optional local speech services.
- `POST /api/vision/gesture` — optional MediaPipe hand landmarks.
- `GET /api/diagnostics` — genuine component checks.
- `WS /ws` — telemetry updates.

When `JARVIS_AUTH_TOKEN` is set, API requests require `Authorization: Bearer <token>` or `X-JARVIS-Token: <token>`. Electron generates a fresh token for each backend process and supplies it through its isolated preload bridge.

## Coding tools

The Ollama tool schemas are defined in `backend/jarvis/automation/tools.py`. The implementation is in `ToolExecutor`; filesystem and command restrictions are in `backend/jarvis/security/validation.py`.

Read-only tools work without build mode. `write_file` and `run_command` require build mode. File tools accept workspace-relative paths only. Commands run with `shell=False`, a workspace working directory, a timeout, and captured output. The allowlist includes Python pytest/compileall, selected npm test/build/lint commands, read-only Git inspection, `ls`, and `dir`.

The model can request a tool, but the backend—not the model—performs validation and returns a structured result. A tool-step limit prevents unbounded loops.

## Voice and vision

`VoiceService` lazily imports Faster-Whisper and Piper. Missing libraries or voice files produce explicit errors. `HandTrackingService` lazily imports OpenCV and MediaPipe, decodes camera frames, returns normalized landmarks, and classifies a small gesture set. Camera capture remains permission-gated in the renderer and is sent at a throttled rate.

Continuous wake-word detection requires a separate continuous audio capture/streaming design and is not represented as active in the current status response. Push-to-talk is implemented.

## Build and test

```bash
python -m pytest
npm test
npx tsc --noEmit -p frontend/tsconfig.json
npm run build:frontend
```

On Windows, `Build-JARVIS.cmd` performs the complete standalone backend and NSIS build. The workflow in `.github/workflows/build-windows.yml` runs the same path on `windows-2022`.

## Release security

Keep the backend on loopback, preserve context isolation, do not log authentication tokens or private file contents, and do not bypass Windows SmartScreen or antivirus protections. Public releases should be Authenticode-signed, dependency licenses should be reviewed, and model/voice downloads should have a verified provenance and checksum manifest before automated provisioning is enabled.
