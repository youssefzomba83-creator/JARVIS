# J.A.R.V.I.S. AI Desktop Assistant

J.A.R.V.I.S. (Just A Rather Very Intelligent System) is a local-first Windows desktop assistant and coding companion published by ClickLytics. This repository contains the Electron renderer, React/TypeScript holographic interface, FastAPI backend, SQLite personal memory, Ollama integration, guarded desktop tools, optional voice and hand-tracking services, and the Windows installer build.

## Included

- Frameless holographic dashboard with a real Three.js geographical point-cloud globe, technical rings, connection arcs, and mouse/wheel controls.
- Live CPU, memory, disk, battery, network, and uptime telemetry from `psutil`.
- Local Open-Meteo weather search, current conditions, hourly data, and seven-day forecasts with caching and offline errors.
- Persistent SQLite memories, notes, reminders, conversation history, activity events, import, and export.
- Deterministic commands for greetings, time, system status, memory recall, application launching, media keys, and weather.
- Ollama chat with structured tool calling and a concise J.A.R.V.I.S. personality.
- A coding workspace with file listing, UTF-8 reading, code search, file writing, and allowlisted test/inspection commands. Writes and commands require **Settings → Privacy & Coding → Enable build mode**.
- Workspace confinement, sensitive-file exclusion, path traversal protection, shell-operator rejection, and no arbitrary LLM-generated shell execution.
- Microphone push-to-talk recording, Faster-Whisper transcription support, Piper TTS support, browser speech fallback, and live Web Audio FFT visualization.
- Optional OpenCV/MediaPipe hand landmarks and gesture actions with camera permission, preview, throttling, and debounce.
- Electron single-instance protection, hidden backend process, loopback-only server, health checks, authenticated local API, context isolation, and clean shutdown.
- electron-builder/NSIS Windows packaging, a standalone PyInstaller backend entry point, original application icons, and a Windows GitHub Actions build.

## Requirements for development

- Windows 10/11 x64 for the desktop application and installer.
- Node.js 22 and npm for the renderer and Electron build.
- Python 3.12 for the backend and PyInstaller build.
- [Ollama](https://ollama.com/) running locally for conversational AI. The default model name is `qwen3.5:4b`; install or select a model available on your machine in Settings.

The backend binds only to `127.0.0.1`. It does not require Python, Node.js, Git, or a terminal on a computer running the packaged application, provided the Windows build completed successfully.

## Run locally

```bash
npm ci
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
npm run dev
```

On Windows, activate the virtual environment with `.venv\Scripts\activate` instead of the POSIX command above. The development backend listens on `127.0.0.1:8765`; the renderer listens on `127.0.0.1:5173`.

For optional voice and vision development dependencies:

```bash
pip install -r requirements-vision.txt -r requirements-voice.txt
```

Piper also needs a local voice model such as `en_GB-alan-medium.onnx` and its JSON configuration in the JARVIS user data `voices` directory. Faster-Whisper downloads its selected model on first use. If these components or devices are unavailable, the UI reports the actual error; browser speech is identified as a fallback rather than presented as local Piper speech.

## Build the Windows installer

Run on Windows with Node.js 22, Python 3.12, and the Python `py` launcher available:

```bat
Build-JARVIS.cmd
```

The script creates `.build-venv`, installs pinned dependencies, builds the frontend, compiles `backend/jarvis/api/server.py` into `backend/runtime/jarvis-backend.exe`, runs electron-builder, and writes:

- `release/JARVIS-Setup.exe`
- `SHA256SUMS.txt`

The GitHub Actions equivalent is `.github/workflows/build-windows.yml`. A Windows runner is required to produce and test a Windows executable; this repository does not claim that a Linux development machine produced one.

## Coding assistant safety model

The coding tools are intended to help write, debug, refactor, and test programs in a workspace you explicitly select. They are not a blanket authorization to control your computer:

1. Select a workspace and enable build mode in Settings.
2. The assistant can list, read, search, and create or replace text files only inside that workspace.
3. Absolute paths, symlink escapes, `.env` files, private keys, credentials files, and hidden/dependency directories are rejected.
4. Only inspection commands and test/build commands in the allowlist can run. Shell operators and Git output-writing options are rejected.
5. Closing applications and power actions require explicit confirmation. Destructive actions should always be reviewed before approval.

No assistant response is treated as proof that an action succeeded. Tool results are returned to the interface and conversation history.

## Current platform boundaries

- Continuous wake-word audio streaming, automatic first-run Ollama/model provisioning, automatic Windows startup registration, and a signed public release still require completion before calling the project a finished consumer release.
- Camera, microphone, speakers, media keys, exact Windows volume, power actions, clean Windows installation, upgrades, and repeated Windows launches must be tested on Windows hardware.
- The browser speech fallback is not a substitute for a packaged local Piper voice.
- The installer is unsigned by default. Public distribution should use Authenticode signing and documented SmartScreen guidance.

See `documentation/JARVIS-Test-Report.md` for the checks actually executed in the development sandbox and `documentation/JARVIS-Developer-Guide.md` for architecture and API details.
