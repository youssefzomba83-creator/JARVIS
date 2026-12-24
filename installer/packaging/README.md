# Windows packaging

`Build-JARVIS.cmd` creates an isolated Python 3.12 environment, installs the pinned core, voice, vision, and build dependencies, builds the React renderer, compiles the FastAPI service with PyInstaller, and runs electron-builder with NSIS.

The expected primary artifact is `release/JARVIS-Setup.exe`. The build also writes `SHA256SUMS.txt`. A missing artifact or failed packaging step is a failed build; the script does not substitute a development launcher.

The NSIS configuration is in `package.json` under `build`. It provides a per-user installation, selectable installation directory, desktop and Start Menu shortcuts, and an uninstaller. User data is stored separately under `%LOCALAPPDATA%\JARVIS`, so upgrades do not intentionally delete memories or settings.

The Windows CI workflow is `.github/workflows/build-windows.yml`. The root `build-windows.yml` is a standalone copy for release documentation and manual workflow use.
