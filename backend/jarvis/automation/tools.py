from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..configuration.config import ConfigManager
from ..memory.store import MemoryStore
from ..security.validation import WorkspaceGuard, WorkspaceError
from ..telemetry.system import SystemTelemetry
from ..weather.service import WeatherService
from .desktop import DesktopAutomation


def _tool(name: str, description: str, properties: dict[str, Any] | None = None, required: list[str] | None = None) -> dict[str, Any]:
    parameters: dict[str, Any] = {"type": "object", "properties": properties or {}}
    if required:
        parameters["required"] = required
    return {"type": "function", "function": {"name": name, "description": description, "parameters": parameters}}


TOOL_SCHEMAS: list[dict[str, Any]] = [
    _tool("get_system_status", "Get real CPU, memory, disk, battery, network, and uptime telemetry"),
    _tool("get_battery_status", "Get battery percentage and charging state"),
    _tool("get_current_time", "Get the current local time"),
    _tool("get_current_date", "Get the current local date"),
    _tool("open_application", "Open an allowlisted installed application", {"name": {"type": "string"}}, ["name"]),
    _tool("list_applications", "List allowlisted desktop applications"),
    _tool("close_application", "Close an application after explicit confirmation", {"name": {"type": "string"}, "confirmed": {"type": "boolean"}}, ["name"]),
    _tool("open_website", "Open an HTTP or HTTPS website", {"url": {"type": "string"}}, ["url"]),
    _tool("search_web", "Search the web with a query", {"query": {"type": "string"}}, ["query"]),
    _tool("media_control", "Control media playback or volume keys", {"action": {"type": "string", "enum": ["play", "pause", "play_pause", "next", "previous", "volume_up", "volume_down", "mute"]}}, ["action"]),
    _tool("set_volume", "Set the Windows master volume from 0 to 100", {"volume": {"type": "integer", "minimum": 0, "maximum": 100}}, ["volume"]),
    _tool("get_weather", "Get current weather and forecast for a location", {"location": {"type": "string"}, "unit": {"type": "string"}}, ["location"]),
    _tool("save_memory", "Save a personal fact, preference, note, or project memory", {"content": {"type": "string"}, "category": {"type": "string"}}, ["content"]),
    _tool("recall_memory", "Search saved personal memories", {"query": {"type": "string"}}, ["query"]),
    _tool("delete_memory", "Delete a memory by id", {"id": {"type": "integer"}}, ["id"]),
    _tool("create_note", "Create a persistent note", {"title": {"type": "string"}, "content": {"type": "string"}}, ["title", "content"]),
    _tool("create_reminder", "Create a persistent reminder with an ISO timestamp", {"content": {"type": "string"}, "remind_at": {"type": "string"}}, ["content", "remind_at"]),
    _tool("list_reminders", "List persistent reminders"),
    _tool("list_files", "List files in the authorized coding workspace", {"directory": {"type": "string"}}),
    _tool("read_file", "Read a UTF-8 text file in the authorized coding workspace", {"path": {"type": "string"}}, ["path"]),
    _tool("write_file", "Create or replace a text file in build mode", {"path": {"type": "string"}, "content": {"type": "string"}, "overwrite": {"type": "boolean"}}, ["path", "content"]),
    _tool("search_code", "Search text in the authorized coding workspace", {"query": {"type": "string"}, "directory": {"type": "string"}}, ["query"]),
    _tool("run_command", "Run an allowlisted test or inspection command in build mode", {"command": {"type": "string"}, "timeout_seconds": {"type": "integer"}}, ["command"]),
]

class ToolExecutor:
    def __init__(self, config: ConfigManager, store: MemoryStore, telemetry: SystemTelemetry, weather: WeatherService) -> None:
        self.config = config
        self.store = store
        self.telemetry = telemetry
        self.weather = weather
        self.desktop = DesktopAutomation()

    def guard(self) -> WorkspaceGuard:
        return WorkspaceGuard(self.config.workspace_path(), bool(self.config.get().get("build_mode")))

    async def execute(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            if name == "get_system_status":
                return {"success": True, "status": self.telemetry.snapshot()}
            if name == "get_battery_status":
                status = self.telemetry.snapshot()
                return {"success": True, "battery_percent": status["battery_percent"], "charging": status["charging"]}
            if name == "get_current_time":
                return {"success": True, "time": datetime.now().astimezone().isoformat()}
            if name == "get_current_date":
                return {"success": True, "date": datetime.now().astimezone().date().isoformat()}
            if name == "open_application":
                return self.desktop.open_application(str(arguments.get("name", "")))
            if name == "list_applications":
                return {"success": True, "applications": self.desktop.list_applications()}
            if name == "close_application":
                return self.desktop.close_application(str(arguments.get("name", "")), bool(arguments.get("confirmed", False)))
            if name == "open_website":
                return self.desktop.open_website(str(arguments.get("url", "")))
            if name == "search_web":
                return self.desktop.search_web(str(arguments.get("query", "")))
            if name == "media_control":
                return self.desktop.media_control(str(arguments.get("action", "")))
            if name == "set_volume":
                return self.desktop.set_volume(int(arguments.get("volume", -1)))
            if name == "get_weather":
                result = await self.weather.current(str(arguments.get("location", self.config.get()["weather_location"])), str(arguments.get("unit", self.config.get()["temperature_unit"])))
                return {"success": True, "weather": result}
            if name == "save_memory":
                return {"success": True, "memory": self.store.add_memory(str(arguments.get("content", "")), str(arguments.get("category", "general")))}
            if name == "recall_memory":
                return {"success": True, "memories": self.store.list_memories(str(arguments.get("query", "")))}
            if name == "delete_memory":
                return {"success": self.store.delete_memory(int(arguments.get("id", 0)))}
            if name == "create_note":
                return {"success": True, "note": self.store.add_note(str(arguments.get("title", "Note")), str(arguments.get("content", "")))}
            if name == "create_reminder":
                return {"success": True, "reminder": self.store.add_reminder(str(arguments.get("content", "")), str(arguments.get("remind_at", "")))}
            if name == "list_reminders":
                return {"success": True, "reminders": self.store.list_reminders()}
            if name == "list_files":
                return {"success": True, **self.guard().list_files(str(arguments.get("directory", ".")))}
            if name == "read_file":
                return {"success": True, **self.guard().read_file(str(arguments.get("path", "")))}
            if name == "write_file":
                return {"success": True, **self.guard().write_file(str(arguments.get("path", "")), str(arguments.get("content", "")), bool(arguments.get("overwrite", False)))}
            if name == "search_code":
                return {"success": True, **self.guard().search_code(str(arguments.get("query", "")), str(arguments.get("directory", ".")))}
            if name == "run_command":
                return {"success": True, **self.guard().run_command(str(arguments.get("command", "")), int(arguments.get("timeout_seconds", 120)))}
            return {"success": False, "error": f"Unknown tool '{name}'"}
        except (WorkspaceError, ValueError, TypeError) as error:
            return {"success": False, "error": str(error)}
        except Exception as error:  # pragma: no cover - defensive boundary around desktop integrations
            return {"success": False, "error": f"{type(error).__name__}: {error}"}
