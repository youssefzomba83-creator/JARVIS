# J.A.R.V.I.S. Test Report

This report records checks executed in the Linux development sandbox. It does not claim Windows installation or hardware validation.

## Executed checks

| Check | Result | Evidence |
|---|---|---|
| Python source compilation | PASS | `python3 -m compileall -q backend` completed successfully. |
| Backend test suite | PASS | 10 tests passed with `PYTHONPATH=backend /tmp/jarvis-venv/bin/pytest -q`. |
| Frontend TypeScript check | PASS | `npx tsc --noEmit -p frontend/tsconfig.json` completed with no errors. |
| Frontend unit tests | PASS | 2 Vitest tests passed. |
| Production renderer build | PASS | `npm run build:frontend` completed and emitted `frontend/dist`. |
| Optional dependency resolution | PASS | pip dry-run resolved `requirements-vision.txt` and `requirements-voice.txt` after pinning NumPy 1.26.4 for MediaPipe compatibility. |
| Electron backend launcher smoke test | PASS | BackendService started Uvicorn, returned HTTP 200 from authenticated `/api/status`, and stopped cleanly. |
| Electron JavaScript syntax | PASS | `node --check` passed for main, preload, and backend service files. |
| Original icon generation | PASS | `installer/scripts/generate_icon.py` produced a valid 256×256 PNG and Windows ICO. |
| Live Open-Meteo weather request | PASS | London geocoding and a seven-day forecast were returned successfully. |
| User-guide PDF generation | PASS | `installer/scripts/generate_user_guide.py` produced a valid two-page PDF 1.4 file. |

The backend tests cover health/status, settings persistence and validation, memory/reminders/notes, deterministic chat, workspace boundaries, command allowlisting, diagnostics, SQLite export/import, a mocked Ollama tool loop, and streaming events.

## Not tested in this environment

| Area | Status | Required validation |
|---|---|---|
| `JARVIS-Setup.exe` compilation and installation | NOT TESTED | Run `Build-JARVIS.cmd` on Windows 10/11 x64. |
| Clean computer without Python, Node.js, Git, or Ollama | NOT TESTED | Install the produced installer on a clean Windows machine. |
| PyInstaller native DLL and cryptography imports | NOT TESTED | Run the packaged backend diagnostics and import smoke tests on Windows. |
| Ollama live inference and model download | NOT TESTED | Start Ollama, install the selected model, and test streaming/tool calls. |
| Microphone, speakers, Faster-Whisper, and Piper | NOT TESTED | Connect audio devices and install a Piper voice model. |
| Camera and MediaPipe gestures | NOT TESTED | Connect a camera and validate each gesture with confidence/debounce testing. |
| Windows application, media, volume, and power tools | NOT TESTED | Test on Windows with confirmation and unsaved-work safeguards. |
| Repeated launches, port conflicts, crash recovery, upgrades, uninstall, Unicode paths | NOT TESTED | Execute the Windows reliability matrix. |
| Public code signing and SmartScreen behavior | NOT TESTED | Apply an Authenticode certificate and test the signed installer. |

## Release rule

A Windows executable must not be described as built or verified until the Windows build and packaged smoke tests have actually run. No imaginary download link or fabricated test result is included in this project.
