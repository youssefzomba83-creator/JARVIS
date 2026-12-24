@echo off
setlocal EnableExtensions
cd /d "%~dp0"

where node >nul 2>nul
if errorlevel 1 goto :node_missing
where npm >nul 2>nul
if errorlevel 1 goto :npm_missing
where py >nul 2>nul
if errorlevel 1 goto :python_missing

if not exist ".build-venv\Scripts\python.exe" (
  py -3.12 -m venv .build-venv
  if errorlevel 1 goto :build_failed
)
call ".build-venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto :build_failed
python -m pip install -r requirements.txt -r requirements-build.txt -r requirements-vision.txt -r requirements-voice.txt
if errorlevel 1 goto :dependency_failed

npm ci --no-audit --no-fund
if errorlevel 1 goto :build_failed
npm run build:frontend
if errorlevel 1 goto :build_failed
python installer/scripts/generate_icon.py
if errorlevel 1 goto :build_failed
python installer/scripts/generate_user_guide.py
if errorlevel 1 goto :build_failed

if not exist "build" mkdir build
if not exist "backend\runtime" mkdir backend\runtime
python -m PyInstaller --noconfirm --clean --onefile --name jarvis-backend --distpath backend/runtime --workpath build/pyinstaller --specpath build --collect-all=jarvis --hidden-import=uvicorn --hidden-import=fastapi --hidden-import=httpx --hidden-import=psutil backend/jarvis/api/server.py
if errorlevel 1 goto :build_failed

npm run build:electron
if errorlevel 1 goto :build_failed
if not exist "release\JARVIS-Setup.exe" goto :artifact_missing

powershell -NoProfile -Command "Compress-Archive -Path 'backend/jarvis','backend/tests','electron','frontend/src','frontend/index.html','frontend/vite.config.ts','frontend/tsconfig.json','installer','resources','documentation','package.json','package-lock.json','requirements.txt','requirements-vision.txt','requirements-voice.txt','requirements-build.txt','pytest.ini','Build-JARVIS.cmd','README.md','THIRD-PARTY-NOTICES.txt' -DestinationPath 'release/JARVIS-Source-Code.zip' -Force"
if errorlevel 1 goto :build_failed
powershell -NoProfile -Command "Compress-Archive -Path 'installer','resources','Build-JARVIS.cmd','package.json' -DestinationPath 'release/JARVIS-Installer-Source.zip' -Force"
if errorlevel 1 goto :build_failed

powershell -NoProfile -Command "Get-ChildItem 'release\*' -File | ForEach-Object { '{0}  {1}' -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.Name } | Set-Content 'SHA256SUMS.txt'"
if errorlevel 1 goto :build_failed

echo.
echo J.A.R.V.I.S. build completed.
echo Installer: %CD%\release\JARVIS-Setup.exe
echo Checksums: %CD%\SHA256SUMS.txt
exit /b 0

:node_missing
echo Node.js 22 or newer is required to build JARVIS.
exit /b 1
:npm_missing
echo npm is required to build JARVIS.
exit /b 1
:python_missing
echo Python 3.12 and the Windows py launcher are required to build JARVIS.
exit /b 1
:dependency_failed
echo Dependency installation failed. Review the pip output above.
exit /b 1
:artifact_missing
echo electron-builder did not produce release\JARVIS-Setup.exe.
exit /b 1
:build_failed
echo J.A.R.V.I.S. build failed. No successful artifact is being claimed.
exit /b 1
