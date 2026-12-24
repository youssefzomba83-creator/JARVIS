from __future__ import annotations

import os
import shutil
import subprocess
import webbrowser
from pathlib import Path
from typing import Any


APPLICATION_ALIASES = {
    "chrome": "chrome",
    "google chrome": "chrome",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "firefox": "firefox",
    "vs code": "code",
    "visual studio code": "code",
    "terminal": "wt",
    "windows terminal": "wt",
    "command prompt": "cmd",
    "cmd": "cmd",
    "powershell": "powershell",
    "spotify": "spotify",
    "calculator": "calc",
    "notepad": "notepad",
    "file explorer": "explorer",
    "explorer": "explorer",
    "word": "winword",
    "microsoft word": "winword",
    "excel": "excel",
    "microsoft excel": "excel",
    "discord": "discord",
    "steam": "steam",
}

MEDIA_SCRIPTS = {
    "play_pause": "[void][Windows.Forms.SendKeys]::SendWait('{MEDIA_PLAY_PAUSE}')",
    "play": "[void][Windows.Forms.SendKeys]::SendWait('{MEDIA_PLAY}')",
    "pause": "[void][Windows.Forms.SendKeys]::SendWait('{MEDIA_PAUSE}')",
    "next": "[void][Windows.Forms.SendKeys]::SendWait('{MEDIA_NEXT_TRACK}')",
    "previous": "[void][Windows.Forms.SendKeys]::SendWait('{MEDIA_PREV_TRACK}')",
    "volume_up": "[void][Windows.Forms.SendKeys]::SendWait('{VOLUME_UP}')",
    "volume_down": "[void][Windows.Forms.SendKeys]::SendWait('{VOLUME_DOWN}')",
    "mute": "[void][Windows.Forms.SendKeys]::SendWait('{VOLUME_MUTE}')",
}


class DesktopAutomation:
    def list_applications(self) -> list[dict[str, str]]:
        return [{"name": name, "identifier": identifier} for name, identifier in APPLICATION_ALIASES.items()]

    def open_application(self, name: str) -> dict[str, Any]:
        key = name.strip().lower()
        if key not in APPLICATION_ALIASES:
            return {"success": False, "error": f"Application '{name}' is not in the allowlist"}
        if os.name != "nt":
            return {"success": False, "error": "Desktop application launching is supported on Windows"}
        try:
            os.startfile(APPLICATION_ALIASES[key])  # type: ignore[attr-defined]
            return {"success": True, "application": name}
        except (OSError, AttributeError) as error:
            return {"success": False, "error": str(error)}

    def close_application(self, name: str, confirmed: bool = False) -> dict[str, Any]:
        if not confirmed:
            return {"approval_required": True, "message": f"Confirm closing {name}; unsaved work may be lost"}
        if os.name != "nt":
            return {"success": False, "error": "Application closing is supported on Windows"}
        key = name.strip().lower()
        if key not in APPLICATION_ALIASES:
            return {"success": False, "error": "Application is not in the allowlist"}
        script = f"Get-Process -Name '{APPLICATION_ALIASES[key]}' -ErrorAction SilentlyContinue | Close-MainWindow"
        completed = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        return {"success": completed.returncode == 0, "error": completed.stderr.strip() or None}

    def open_website(self, url: str) -> dict[str, Any]:
        if not url.startswith(("https://", "http://")) or "@" in url:
            return {"success": False, "error": "Only plain HTTP and HTTPS URLs are allowed"}
        try:
            opened = webbrowser.open(url)
            return {"success": bool(opened), "url": url}
        except OSError as error:
            return {"success": False, "error": str(error)}

    def search_web(self, query: str) -> dict[str, Any]:
        from urllib.parse import quote_plus

        return self.open_website(f"https://duckduckgo.com/?q={quote_plus(query)}")

    def media_control(self, action: str) -> dict[str, Any]:
        if action not in MEDIA_SCRIPTS:
            return {"success": False, "error": f"Unknown media action '{action}'"}
        if os.name != "nt":
            return {"success": False, "error": "Media keys require Windows"}
        command = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            + MEDIA_SCRIPTS[action]
        )
        try:
            completed = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            return {"success": completed.returncode == 0, "action": action, "error": completed.stderr.strip() or None}
        except (OSError, subprocess.TimeoutExpired) as error:
            return {"success": False, "error": str(error)}

    def set_volume(self, volume: int) -> dict[str, Any]:
        if not 0 <= volume <= 100:
            return {"success": False, "error": "Volume must be between 0 and 100"}
        if os.name != "nt":
            return {"success": False, "error": "Volume control requires Windows"}
        try:
            from .windows_audio import set_master_volume

            set_master_volume(volume / 100)
            return {"success": True, "volume": volume}
        except (OSError, RuntimeError, ValueError) as error:
            return {"success": False, "error": str(error)}

    def power_action(self, action: str, confirmed: bool = False) -> dict[str, Any]:
        if not confirmed:
            return {"approval_required": True, "message": f"Confirm {action} computer"}
        if os.name != "nt":
            return {"success": False, "error": "Power actions require Windows"}
        flags = {"lock": "/l", "sleep": "/h", "restart": "/r /t 0", "shutdown": "/s /t 0"}
        if action not in flags:
            return {"success": False, "error": "Unknown power action"}
        completed = subprocess.run(["shutdown", *flags[action].split()], capture_output=True, text=True, check=False)
        return {"success": completed.returncode == 0, "error": completed.stderr.strip() or None}
