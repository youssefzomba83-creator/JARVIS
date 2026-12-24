# J.A.R.V.I.S. User Guide

## Install

1. Download `JARVIS-Setup.exe` from the official ClickLytics release location.
2. Review the Windows publisher/signature warning. Do not bypass security warnings from an untrusted source.
3. Double-click the installer and choose **Install**.
4. Choose the installation folder and shortcut options.
5. Open J.A.R.V.I.S. from the desktop or Start Menu.

The packaged application is designed not to require Python, Node.js, Git, or terminal setup.

## First connection

1. Install and start [Ollama](https://ollama.com/) separately if it is not already available.
2. Open **Settings → Local AI Engine**.
3. Confirm the Ollama address is `http://127.0.0.1:11434`.
4. Install or enter an available model name. The default is `qwen3.5:4b`.
5. Save settings and ask “Jarvis, are you there?”

If Ollama is unavailable, the interface reports that condition instead of pretending an AI response was generated.

## Ask for programming help

1. Open **Settings → Privacy & Coding**.
2. Select the folder containing your project as the coding workspace.
3. Enable **build mode** only when you want the assistant to modify files or run allowlisted tests.
4. Ask for a feature, bug fix, refactor, explanation, or test run.

The assistant can read and search workspace text, create or replace text files, and run selected test/inspection commands. It cannot access absolute paths outside the workspace, read your `.env` or private keys, or run arbitrary shell commands. Review proposed changes and test results before committing or publishing them.

## Voice and camera

- Use the microphone button for push-to-talk. Windows must grant microphone access.
- Local transcription requires Faster-Whisper and its model. Local speech requires Piper and a voice model. If unavailable, the interface identifies the browser fallback.
- Use **Hand Tracking → Enable** to permit camera access. Disable it when not needed; camera tracks are released on disable and application close.
- Pinch rotates the globe, two hands zoom, thumbs up requests listening, a fist sleeps the assistant state, and a victory sign toggles media.

Continuous wake-word listening is not enabled by the current build.

## Memory and privacy

Open **Memory** to save, search, pin, or delete personal facts and project information. Data is stored locally in SQLite. Use the developer documentation for import/export and data-location details. Do not ask the assistant to store passwords or private credentials.

## Troubleshooting

- **AI offline:** start Ollama and verify the connection/model in Settings.
- **Camera unavailable:** grant Windows camera permission and check that another application is not exclusive-locking the device.
- **Microphone unavailable:** grant Windows microphone permission and select a working input device.
- **Voice unavailable:** install the optional voice dependencies and a Piper model, or use the identified browser fallback.
- **Build command blocked:** enable build mode, use a workspace-relative path, and choose an allowlisted test/inspection command.
- **Installer warning:** verify the official ClickLytics source and use a properly signed release when available.

Run **Settings → Diagnostics → Run diagnostics** for component-level status. Personal data is preserved by diagnostics and repair operations.
