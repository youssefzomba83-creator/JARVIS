from __future__ import annotations

import os
import re
import shlex
import subprocess
from pathlib import Path
from typing import Any


SENSITIVE_NAMES = {
    ".env",
    ".env.local",
    ".env.production",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    "credentials.json",
    "secrets.json",
}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".keystore"}
IGNORED_DIRECTORIES = {
    ".git",
    ".svn",
    ".hg",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    "release",
    "bin",
    "obj",
}
ALLOWED_COMMANDS = {
    ("python", "-m", "pytest"),
    ("python", "-m", "compileall"),
    ("python3", "-m", "pytest"),
    ("python3", "-m", "compileall"),
    ("npm", "test"),
    ("npm", "run", "build"),
    ("npm", "run", "lint"),
    ("npm", "run", "test"),
    ("git", "status"),
    ("git", "diff"),
    ("git", "log"),
    ("git", "branch", "--show-current"),
    ("ls",),
    ("dir",),
}


class WorkspaceError(ValueError):
    pass


class WorkspaceGuard:
    def __init__(self, root: str | Path, build_mode: bool = False) -> None:
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.build_mode = build_mode

    def resolve(self, relative_path: str) -> Path:
        if not relative_path or "\x00" in relative_path:
            raise WorkspaceError("A valid relative path is required")
        candidate = Path(relative_path).expanduser()
        if candidate.is_absolute():
            raise WorkspaceError("Absolute paths are not accepted; use a workspace-relative path")
        resolved = (self.root / candidate).resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError as error:
            raise WorkspaceError("Path escapes the configured workspace") from error
        if self._is_sensitive(resolved):
            raise WorkspaceError("Sensitive files are excluded from assistant tools")
        return resolved

    @staticmethod
    def _is_sensitive(path: Path) -> bool:
        if any(part in IGNORED_DIRECTORIES or part.startswith(".") for part in path.parts):
            return True
        return path.name in SENSITIVE_NAMES or path.suffix.lower() in SENSITIVE_SUFFIXES

    def list_files(self, directory: str = ".", max_results: int = 200) -> dict[str, Any]:
        base = self.resolve(directory)
        if not base.exists() or not base.is_dir():
            raise WorkspaceError("Directory does not exist")
        files: list[str] = []
        for path in base.rglob("*"):
            if len(files) >= max_results:
                break
            if not path.is_file() or self._is_sensitive(path):
                continue
            try:
                files.append(path.relative_to(self.root).as_posix())
            except ValueError:
                continue
        return {"root": str(self.root), "files": sorted(files), "truncated": len(files) >= max_results}

    def read_file(self, path: str, max_bytes: int = 1_000_000) -> dict[str, Any]:
        target = self.resolve(path)
        if not target.exists() or not target.is_file():
            raise WorkspaceError("File does not exist")
        if target.stat().st_size > max_bytes:
            raise WorkspaceError("File is too large for the assistant reader")
        try:
            content = target.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError) as error:
            raise WorkspaceError("File is not readable UTF-8 text") from error
        return {"path": path, "content": content}

    def write_file(self, path: str, content: str, overwrite: bool = False) -> dict[str, Any]:
        if not self.build_mode:
            raise WorkspaceError("Build mode must be enabled in Settings before writing files")
        target = self.resolve(path)
        if target.exists() and not overwrite:
            raise WorkspaceError("File already exists; explicit overwrite=true is required")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return {"path": path, "bytes_written": len(content.encode("utf-8"))}

    def search_code(self, query: str, directory: str = ".", max_results: int = 100) -> dict[str, Any]:
        if not query or len(query) > 200:
            raise WorkspaceError("Search query must contain between 1 and 200 characters")
        base = self.resolve(directory)
        if not base.exists() or not base.is_dir():
            raise WorkspaceError("Directory does not exist")
        pattern = re.compile(re.escape(query), re.IGNORECASE)
        matches: list[dict[str, Any]] = []
        for path in base.rglob("*"):
            if len(matches) >= max_results:
                break
            if not path.is_file() or self._is_sensitive(path) or path.stat().st_size > 1_000_000:
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (UnicodeDecodeError, OSError):
                continue
            for number, line in enumerate(lines, start=1):
                if pattern.search(line):
                    matches.append({"path": path.relative_to(self.root).as_posix(), "line": number, "text": line.strip()})
                    if len(matches) >= max_results:
                        break
        return {"query": query, "matches": matches, "truncated": len(matches) >= max_results}

    def run_command(self, command: str, timeout_seconds: int = 120) -> dict[str, Any]:
        if not self.build_mode:
            raise WorkspaceError("Build mode must be enabled in Settings before running commands")
        if not command or len(command) > 500 or timeout_seconds > 300:
            raise WorkspaceError("Invalid command or timeout")
        try:
            parts = shlex.split(command, posix=os.name != "nt")
        except ValueError as error:
            raise WorkspaceError("Could not parse command") from error
        if not parts:
            raise WorkspaceError("Command is empty")
        prefix = tuple(parts[:3])
        short_prefix = tuple(parts[:2])
        first = tuple(parts[:1])
        allowed = prefix in ALLOWED_COMMANDS or short_prefix in ALLOWED_COMMANDS or first in ALLOWED_COMMANDS
        if parts[0] == "git" and any(argument.lower().startswith(("--output", "--ext-diff", "--no-index")) for argument in parts[1:]):
            allowed = False
        if not allowed:
            raise WorkspaceError("Command is not in the safe allowlist")
        if any(character in command for character in ("&", "|", ";", "`", "$", ">", "<")):
            raise WorkspaceError("Shell operators are not allowed")
        try:
            completed = subprocess.run(
                parts,
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            return {"command": command, "success": False, "error": str(error)}
        return {
            "command": command,
            "success": completed.returncode == 0,
            "exit_code": completed.returncode,
            "stdout": completed.stdout[-20_000:],
            "stderr": completed.stderr[-20_000:],
        }
